---
title: Voice experiences
template: home.html
icon: mic
pillars: voice
eyebrow: Voice experience labs
heading: Let customers talk<br><span>to the Shopping Assistant</span>
intro: "Give the same assistant a voice. Pick one of three ways to build it, then call it, interrupt it, and measure how quickly it answers."
primary_label: Choose an option
primary_icon: mic
primary_href: "#choose-voice-option"
secondary_label: See what you'll build
secondary_href: "#what-youll-build"
---

<section class="landing-section agent-types" id="choose-voice-option" markdown="1">

## Choose how your agent speaks

Each option is a complete lab, so start with the one closest to what you want to
build. All three use the same retail example and synthetic data.

<ul class="agent-type-grid">
<li data-state="available" data-tone="accent"><a href="01-native-speech/"><div class="agent-type-top"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#mic"/></svg></span><h3>Native speech</h3><span class="content-badge">Option 1</span></div><p class="agent-type-product">One model: gpt-realtime-2.1</p><p>A single model hears, thinks, and talks. It checks stock, return rules, and orders through MCP servers.</p><p class="agent-type-fit">Choose it when you're building a new agent and want quick, natural replies.</p><span class="agent-type-link">Start option 1</span></a></li>
<li data-state="available" data-tone="info"><a href="02-cascading/"><div class="agent-type-top"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#layers"/></svg></span><h3>Cascading</h3><span class="content-badge">Option 2</span></div><p class="agent-type-product">Azure Speech plus your prompt or hosted agent</p><p>Speech becomes text, your own agent or its model answers, and the answer becomes speech.</p><p class="agent-type-fit">Choose it when you already have an agent, a text model, or a voice that you want to keep.</p><span class="agent-type-link">Start option 2</span></a></li>
<li data-state="available" data-tone="positive"><a href="03-gpt-live/"><div class="agent-type-top"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#chat"/></svg></span><h3>GPT-Live</h3><span class="content-badge" data-state="preview">Option 3 · Preview</span></div><p class="agent-type-product">gpt-live-1.2 plus your prompt or hosted agent</p><p>GPT-Live keeps the conversation going while your own agent does the work.</p><p class="agent-type-fit">Choose it when answers take a while, and callers shouldn't wait in silence.</p><span class="agent-type-link">Start option 3</span></a></li>
</ul>

Option 1 needs only [Getting ready](../labs/00-getting-ready/index.md). Options 2 and 3
start from an agent that you already have: [your first prompt agent](../prompt-agents/01-prompt-agent/index.md)
or [your deployed hosted agent](../labs/01-hosted-agent/02-deploy-to-foundry-agents/index.md).

</section>

<section class="landing-section production-gap" id="production-gap" markdown="1">

## What changes when customers speak

**In Microsoft Foundry, this path uses voice agents.** A voice agent listens, works out
when it's its turn to talk, and stops when someone interrupts. What it knows comes from
a speech model that you deploy, or from the prompt agent or hosted agent behind it.

An answer that reads well can still sound wrong. These are the habits you'll practice.

<ul class="challenge-grid">
<li data-tone="info"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#activity"/></svg></span><h3>Response time</h3><p>Silence feels longer on a call than on a screen, and an average hides the slow answers.</p><p class="challenge-answer">Measure the time to the first sound, then find the slow step in the trace. <a href="01-native-speech/01-first-call/">Lab 01</a></p></li>
<li data-tone="accent"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#tune"/></svg></span><h3>Taking turns</h3><p>The agent must know when you've finished, and stop when you interrupt.</p><p class="challenge-answer">Change one setting, then listen again. <a href="01-native-speech/01-first-call/">Lab 01</a></p></li>
<li data-tone="positive"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#tools"/></svg></span><h3>Tools on a call</h3><p>A caller can't select Approve, or see that a lookup is still running.</p><p class="challenge-answer">Use tools that only read, and say a few words once, before the first lookup. <a href="01-native-speech/02-connect-the-store/">Lab 01</a></p></li>
<li data-tone="caution"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#chat"/></svg></span><h3>Spoken answers</h3><p>Nobody can hear a heading, a list, or a link.</p><p class="challenge-answer">Rewrite the instructions so that the answer comes first, in one or two sentences. <a href="02-cascading/01-prompt-agent/">Lab 02</a></p></li>
<li data-tone="info"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#check"/></svg></span><h3>Order numbers</h3><p>Numbers are easy to mishear, but asking about each one makes a call drag.</p><p class="challenge-answer">Say the number back with the answer. Wait for a yes only before an action. <a href="02-cascading/02-hosted-agent/">Lab 02</a></p></li>
<li data-tone="accent"><span class="challenge-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#mic"/></svg></span><h3>Longer work</h3><p>Some answers take several lookups, and callers change their minds in the meantime.</p><p class="challenge-answer">Keep talking while your own agent works, and hand it the correction. <a href="03-gpt-live/">Lab 03</a></p></li>
</ul>

</section>

<section class="landing-section workshop-context" id="about-workshop" markdown="1">

<div class="context-copy" markdown="1">

## What this workshop is for

Follow one Shopping Assistant from the chat window to a call. You'll hear where a good
written answer goes wrong out loud, change one thing at a time, and check each change
with another call and its trace.

The options differ in what stands between a question and its answer: one speech model,
your own agent between two speech steps, or an agent that works in the background.
Microsoft Learn compares the same
[three voice architectures](https://learn.microsoft.com/azure/foundry/openai/concepts/gpt-live#choose-a-voice-architecture).
If your customers would rather type, start with the
[configured-agent track](../prompt-agents/index.md) or the
[custom-code agent track](../hosted-agents/index.md).

</div>

<aside class="audience-note" id="who-its-for" markdown="1">

## For application and AI developers

You'll run short Python scripts, then call and tune the agent in the Foundry portal.
You don't need experience with audio. The hosted agent paths also change container code.
Ask someone who knows your customers to listen to a few calls: a transcript doesn't
show that an answer was slow or hard to follow.

</aside>

</section>

<section class="landing-section build-section" id="what-youll-build" markdown="1">

## What you'll build

A Shopping Assistant that customers can call. Depending on the option you pick, it
checks stock and return rules, looks up an order, or prepares a return for someone to
review. It uses synthetic data and never changes an order or issues a refund.

<!-- solution-architecture -->

A voice changes how customers reach the assistant, not what it's allowed to do. The same
policies, permissions, and human review apply as in a chat.

</section>

<section class="landing-section getting-ready" id="before-you-begin" markdown="1">

## Before you start

You'll need an Azure subscription, the shared workshop setup, and a microphone and
headphones. With speakers, the agent can hear itself and stop talking. Option 3 also
needs Chrome or Edge. The labs' packages don't install on an Intel Mac, so
[use a Linux or Windows environment](../labs/00-getting-ready/01-prerequisites/index.md#macos-on-intel)
there.

Options 1 and 3 need a region with voice models. In December 2026, these were Canada
Central, Central US, East US 2, France Central, South India, Sweden Central, UAE North,
and West US 3.
[Region availability](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability)
shows what has changed since then, but a new version can take a while to appear there.
In another region, choose Option 2, which uses the text model you already have. Voice
agents work in every region that setup offers, except Poland Central, Spain Central, and
UK West.

[Check the prerequisites →](../labs/00-getting-ready/01-prerequisites/index.md)

</section>

<section class="landing-section journey-section" id="core-journey" markdown="1">

<div class="journey-intro" markdown="1">

## The labs

Start with Getting ready, pick one option, and clean up when you're done. You can come
back for the other options in any order.

</div>

<div class="journey-flow" markdown="1">

<ol class="journey-rail">
<li data-tone="info"><a href="../labs/00-getting-ready/"><span class="journey-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#compass"/></svg></span><span class="journey-body"><h3>Getting ready</h3><p>Scenario, lab sequence, and prerequisites.</p></span><svg class="ui-icon journey-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#arrow-right"/></svg></a></li>
<li data-tone="accent"><a href="01-native-speech/"><span class="journey-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#mic"/></svg></span><span class="journey-body"><h3>Option 1: Native speech</h3><p>Deploy gpt-realtime-2.1, connect the store's tools, and build an orders server for a specialist.</p></span><svg class="ui-icon journey-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#arrow-right"/></svg></a></li>
<li data-tone="info"><a href="02-cascading/"><span class="journey-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#layers"/></svg></span><span class="journey-body"><h3>Option 2: Cascading</h3><p>Give your prompt agent or hosted agent a voice, then make it good to listen to.</p></span><svg class="ui-icon journey-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#arrow-right"/></svg></a></li>
<li data-tone="positive"><a href="03-gpt-live/"><span class="journey-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#chat"/></svg></span><span class="journey-body"><h3>Option 3: GPT-Live</h3><p>Keep the conversation going while your prompt agent or hosted agent works.</p></span><svg class="ui-icon journey-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#arrow-right"/></svg></a></li>
<li data-tone="positive"><a href="04-clean-up/"><span class="journey-icon"><svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#flag"/></svg></span><span class="journey-body"><h3>Clean up</h3><p>List what you created in these labs, and delete it without touching shared setup.</p></span><svg class="ui-icon journey-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="../assets/icons.svg#arrow-right"/></svg></a></li>
</ol>

</div>

</section>
