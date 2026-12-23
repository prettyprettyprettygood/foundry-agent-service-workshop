// Runs on the browser's audio thread, and posts the microphone's sound in 100 ms pieces.

class Mic extends AudioWorkletProcessor {
  piece = new Int16Array(sampleRate / 10);
  filled = 0;

  process([input]) {
    // GPT-Live needs sound all the time, so a missing microphone counts as silence.
    for (const sample of input[0] ?? new Float32Array(128)) {
      this.piece[this.filled++] = Math.max(-1, Math.min(1, sample)) * 32767;
      if (this.filled === this.piece.length) {
        this.port.postMessage(this.piece);
        this.filled = 0;
      }
    }
    return true;
  }
}

registerProcessor("mic", Mic);
