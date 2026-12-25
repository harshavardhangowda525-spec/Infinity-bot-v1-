"use strict";
/* The microphone: records in the browser, sends the sound to our own server, and puts the words in the box to check before sending. */
const Mic = (() => {
  const RATE = 16000, LONGEST = 58;
  const ICON = "M9 2.5a2.2 2.2 0 0 1 2.2 2.2v4a2.2 2.2 0 0 1-4.4 0v-4A2.2 2.2 0 0 1 9 2.5ZM4.2 8.6a4.8 4.8 0 0 0 9.6 0M9 13.4v2.4";
  const draw = (path) => `<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  async function samples(blob) {
    const context = new AudioContext(), sound = await context.decodeAudioData(await blob.arrayBuffer()); context.close();
    const off = new OfflineAudioContext(1, Math.max(1, Math.ceil(Math.min(sound.duration, LONGEST + 1) * RATE)), RATE), from = off.createBufferSource();
    from.buffer = sound; from.connect(off.destination); from.start();
    const wave = (await off.startRendering()).getChannelData(0), out = new Uint8Array(wave.length * 2), view = new DataView(out.buffer);
    wave.forEach((v, i) => view.setInt16(i * 2, Math.max(-1, Math.min(1, v)) * 32767, true));
    let text = ""; for (let i = 0; i < out.length; i += 32768) text += String.fromCharCode(...out.subarray(i, i + 32768));
    return btoa(text);
  }
  /** Turns `button` into a microphone for the text box `box`. `say` shows a message. */
  function attach(button, box, say) {
    let recorder = null, busy = false, timer;
    const show = (state) => {
      button.dataset.mic = state; button.innerHTML = state === "on" ? draw("M5.5 5.5h7v7h-7z") : draw(ICON);
      button.setAttribute("aria-label", { on: "Stop and write it down", wait: "Writing it down", off: "Talk instead of typing" }[state]); button.title = button.getAttribute("aria-label");
      if (state !== "off") { box.dataset.hint ??= box.placeholder; box.placeholder = state === "on" ? "Listening… press the square when you're done" : "Writing down what you said…"; }
      else if (box.dataset.hint !== undefined) { box.placeholder = box.dataset.hint; delete box.dataset.hint; }
    };
    show("off"); button.type = "button";
    button.onclick = async () => {
      if (busy) return;
      if (recorder) return recorder.stop();
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return say("This browser can't record sound.");
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } }); }
      catch { return say("Your browser blocked the microphone. Allow it for this page, then press it again."); }
      const parts = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => parts.push(e.data);
      recorder.onstop = async () => {
        const kind = recorder.mimeType; clearTimeout(timer); recorder = null; busy = true; stream.getTracks().forEach((t) => t.stop()); show("wait");
        try {
          const answer = await fetch("/api/hear", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sound: await samples(new Blob(parts, { type: kind })) }) });
          const got = await answer.json(); if (!answer.ok) throw new Error(got.error);
          const text = (got.value || got).text; box.value = box.value.trim() ? box.value.trimEnd() + " " + text : text;
          box.dispatchEvent(new Event("input", { bubbles: true })); box.focus();
        } catch (e) { say(e instanceof TypeError || e instanceof DOMException ? "I couldn't write that down. Please try again." : e.message); }
        busy = false; show("off");
      };
      recorder.start(); show("on"); timer = setTimeout(() => recorder?.stop(), LONGEST * 1000);
    };
  }
  return { attach };
})();
