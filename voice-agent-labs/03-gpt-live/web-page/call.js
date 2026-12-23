// The browser's half of a call: the microphone, the speaker, and what's on the page.

const RATE = 24000; // Samples a second, in both directions
const PAUSE = 500; // Milliseconds of quiet that end a line of the conversation

const find = (id) => document.getElementById(id);
const agents = [...document.querySelectorAll("input[name=agent]")];
let call = null;

class Call {
  lines = {}; // Each speaker's latest line
  handoffs = new Map();
  playAt = 0; // When the next piece of speech starts

  // Get the microphone first. GPT-Live is billed from the moment it picks up.
  async start(agent) {
    this.audio = new AudioContext({ sampleRate: RATE });
    this.sound = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    await this.audio.audioWorklet.addModule("mic.js");
    const mic = new AudioWorkletNode(this.audio, "mic");
    mic.port.onmessage = ({ data }) => this.live && this.socket.send(data);
    this.audio.createMediaStreamSource(this.sound).connect(mic).connect(this.audio.destination);

    this.socket = new WebSocket(`ws://${location.host}/call?agent=${agent}`);
    this.socket.binaryType = "arraybuffer";
    this.socket.onmessage = ({ data }) =>
      typeof data === "string" ? this.show(JSON.parse(data)) : this.play(data);
    this.socket.onclose = () => this.end();
  }

  // Line up each piece of speech behind the one before it.
  play(speech) {
    if (this.over || !speech.byteLength) return;
    const samples = Float32Array.from(new Int16Array(speech), (sample) => sample / 32768);
    const buffer = this.audio.createBuffer(1, samples.length, RATE);
    buffer.copyToChannel(samples, 0);
    const source = this.audio.createBufferSource();
    source.buffer = buffer;
    source.connect(this.audio.destination);
    const now = this.audio.currentTime;
    if (this.playAt < now) this.playAt = now + 0.05; // After a silence, leave room for a late piece.
    source.start(this.playAt);
    this.playAt += buffer.duration;
  }

  show(message) {
    switch (message.type) {
      case "ready":
        this.live = true; // Sound from before this would put the whole call behind.
        this.startedAt = performance.now();
        this.clock = setInterval(() => this.tick(), 250);
        setState("Connected.", { live: true });
        break;
      case "words":
        this.write(message);
        break;
      case "handoff":
        this.handoffs.set(message.id, new Handoff(this.handoffs.size + 1));
        break;
      case "sent":
      case "tool":
      case "answer":
      case "done":
        this.handoffs.get(message.id)?.update(message);
        break;
      case "error":
        report(message.text);
        break;
      case "ended": {
        const reason = message.reason === "close_requested" ? "" : ` (${message.reason})`;
        this.goodbye = `The call ended${reason}. GPT-Live was on the line for ${Math.round(message.seconds)} seconds.`;
        break;
      }
    }
  }

  tick() {
    const seconds = Math.floor((performance.now() - this.startedAt) / 1000);
    find("clock").textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  }

  // Words come in pieces, and both sides can talk at once, so look for the line that these continue.
  write({ speaker, text, start, end }) {
    let line = this.lines[speaker];
    if (!line || (line !== this.latest && start - line.end > PAUSE)) {
      const paragraph = document.createElement("p");
      const name = document.createElement("b");
      name.textContent = speaker === "Caller" ? "You" : speaker;
      paragraph.append(name, " ");
      paragraph.className = speaker.toLowerCase();
      line = this.latest = this.lines[speaker] = { paragraph, text: "" };
      find("conversation").append(paragraph);
    }
    // A new sentence, such as after "Let me check.", arrives without a space.
    if (/[.!?]$/.test(line.text) && /^\w/.test(text)) text = ` ${text}`;
    line.paragraph.append(text);
    line.text += text;
    line.end = end;
    showNewest("conversation");
  }

  hangUp() {
    if (this.live) {
      this.socket.send("hang up");
      this.stopSound();
      setState("Hanging up…", { button: false });
    } else {
      this.goodbye = "You hung up before the voice agent answered.";
      this.socket.close();
    }
  }

  stopSound() {
    if (this.over) return;
    this.over = true;
    this.sound?.getTracks().forEach((track) => track.stop());
    this.audio?.close();
    clearInterval(this.clock);
  }

  end() {
    this.stopSound();
    this.handoffs.forEach((handoff) => handoff.update({ type: "done", status: "cancelled" }));
    setState(this.goodbye ?? (this.live ? "The call dropped." : "The call didn't go through."), { calling: false });
    call = null;
  }
}

class Handoff {
  startedAt = performance.now();

  constructor(number) {
    this.card = find("handoff").content.firstElementChild.cloneNode(true);
    this.card.querySelector("h3").textContent = `Handoff ${number}`;
    find("handoffs").append(this.card);
    showNewest("handoffs");
  }

  update({ type, text, name, status, error }) {
    if (this.done) return;
    const time = `${((performance.now() - this.startedAt) / 1000).toFixed(1)} s`;
    if (type === "answer") this.answerAt ??= time;
    if (type === "done") this.done = status;
    // A stopped handoff has a reason too, such as no_pending_input, but nothing went wrong.
    if (error && status !== "cancelled") this.fill("error", error);
    else if (type === "tool") this.fill("tool", `${name}\n`);
    else if (type !== "done") this.fill(type, text);

    const start = this.answerAt ? `The answer started after ${this.answerAt}` : "";
    this.card.querySelector(".state").textContent = {
      undefined: start ? `${start}.` : "Working…",
      completed: `${start || "Your agent wasn't asked"}. Done after ${time}.`,
      failed: `Failed after ${time}.`,
      cancelled: `Stopped after ${time}, before it was done.`,
    }[this.done];
    showNewest("handoffs");
  }

  fill(part, text) {
    const section = this.card.querySelector(`.${part}`);
    section.hidden = false;
    section.querySelector("dd").append(text);
  }
}

function showNewest(id) {
  find(id).scrollTop = find(id).scrollHeight;
}

function report(text) {
  find("problem").textContent = text;
  find("problem").hidden = !text;
}

function setState(status, { calling = true, live = false, button = true } = {}) {
  find("status").textContent = status;
  find("agents").disabled = calling;
  find("call").textContent = calling ? "Hang up" : "Call";
  find("call").ariaDisabled = !button; // Unlike disabled, this keeps the keyboard focus.
  find("mute").hidden = !live;
}

find("call").addEventListener("click", async () => {
  if (find("call").ariaDisabled === "true") return;
  if (call) {
    call.hangUp();
    return;
  }
  report("");
  for (const id of ["conversation", "handoffs", "clock"]) find(id).replaceChildren();
  find("mute").textContent = "Mute";
  setState("Waiting for your microphone…", { button: false });
  call = new Call();
  try {
    await call.start(agents.find((agent) => agent.checked).value);
    setState("Calling. The first call to a new voice agent can take a minute.");
  } catch (error) {
    report(`This page can't use your microphone. ${error.message}`);
    call.end();
  }
});

find("mute").addEventListener("click", () => {
  const [track] = call.sound.getAudioTracks();
  track.enabled = !track.enabled;
  find("mute").textContent = track.enabled ? "Mute" : "Unmute";
});

try {
  const response = await fetch("agents");
  if (!response.ok) throw new Error(await response.text());
  const found = await response.json();
  for (const agent of agents) {
    agent.disabled = !found.includes(agent.value);
    if (agent.disabled) agent.closest("label").querySelector("small").textContent = "You haven't created this one yet.";
  }
  const first = agents.find((agent) => !agent.disabled);
  if (first) first.checked = true;
  setState(first ? "Ready to call." : "Create a voice agent first, then reload this page.", {
    calling: false,
    button: Boolean(first),
  });
} catch (error) {
  setState("Something went wrong.", { calling: false, button: false });
  report(error.message);
}
