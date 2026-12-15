// PhonoFix front end: plain JavaScript, no framework or build step.
//
// Flow: hold button -> record with MediaRecorder -> decode + resample to
// 16 kHz mono in the browser -> encode as WAV -> POST /api/analyze -> draw.
// Converting to WAV here means the server never needs ffmpeg to understand
// whatever codec the browser recorded in (webm/opus, mp4/aac, ...).

const $ = (id) => document.getElementById(id);
const wordInput = $("word"), recordBtn = $("record"), statusEl = $("status");
const MAX_MS = 4000;
let stream = null, recorder = null, chunks = [], stopTimer = null, lookupTimer = null;

// ---------- word lookup ----------
async function lookupWord() {
  const word = wordInput.value.trim().toLowerCase();
  const target = $("target");
  recordBtn.disabled = true;
  if (!word) { target.textContent = ""; return; }
  try {
    const res = await fetch(`/api/word/${encodeURIComponent(word)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail);
    target.className = "target";
    target.textContent = data.pronunciations.join("  or  ");
    recordBtn.disabled = false;
  } catch (e) {
    target.className = "target err";
    target.textContent = e.message || "Lookup failed.";
  }
}
wordInput.addEventListener("input", () => {
  clearTimeout(lookupTimer);
  lookupTimer = setTimeout(lookupWord, 250);
});
$("suggest").addEventListener("click", (e) => {
  if (e.target.tagName === "BUTTON") { wordInput.value = e.target.textContent; lookupWord(); }
});
$("listen").addEventListener("click", () => {
  const u = new SpeechSynthesisUtterance(wordInput.value.trim());
  u.lang = "en-US"; u.rate = 0.8;
  speechSynthesis.cancel(); speechSynthesis.speak(u);
});

// ---------- recording ----------
function setStatus(msg, isErr = false) {
  statusEl.textContent = msg;
  statusEl.className = "status" + (isErr ? " err" : "");
}

async function startRecording() {
  if (recordBtn.disabled || recorder?.state === "recording") return;
  try {
    stream ??= await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
  } catch {
    setStatus("Microphone access was blocked. Allow it in your browser's site settings.", true);
    return;
  }
  chunks = [];
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  recorder.onstop = onRecordingDone;
  recorder.start();
  recordBtn.classList.add("live");
  $("record-label").textContent = "Listening… release when done";
  setStatus("");
  stopTimer = setTimeout(stopRecording, MAX_MS); // safety net
}

function stopRecording() {
  clearTimeout(stopTimer);
  if (recorder?.state === "recording") recorder.stop();
  recordBtn.classList.remove("live");
  $("record-label").textContent = "Hold to record";
}

recordBtn.addEventListener("pointerdown", (e) => { e.preventDefault(); startRecording(); });
recordBtn.addEventListener("pointerup", stopRecording);
recordBtn.addEventListener("pointerleave", stopRecording);
document.addEventListener("keydown", (e) => {
  if (e.code === "Space" && document.activeElement !== wordInput && !e.repeat) {
    e.preventDefault(); startRecording();
  }
});
document.addEventListener("keyup", (e) => { if (e.code === "Space") stopRecording(); });

async function onRecordingDone() {
  const blob = new Blob(chunks, { type: recorder.mimeType });
  if (blob.size === 0) return;
  setStatus("Analyzing…");
  try {
    const wav = await toWav16k(blob);
    $("playback").src = URL.createObjectURL(wav);
    $("playback").hidden = false;

    const form = new FormData();
    form.append("word", wordInput.value.trim());
    form.append("audio", wav, "recording.wav");
    const res = await fetch("/api/analyze", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Something went wrong.");
    setStatus("");
    render(data);
  } catch (e) {
    setStatus(e.message, true);
  }
}

// ---------- audio conversion ----------
async function toWav16k(blob) {
  const ctx = new AudioContext();
  const decoded = await ctx.decodeAudioData(await blob.arrayBuffer());
  ctx.close();
  // OfflineAudioContext renders as fast as possible; mixing to 1 channel at
  // 16 kHz does the downmix and the (properly filtered) resample for us.
  const offline = new OfflineAudioContext(1, Math.ceil(decoded.duration * 16000), 16000);
  const src = offline.createBufferSource();
  src.buffer = decoded;
  src.connect(offline.destination);
  src.start();
  const rendered = await offline.startRendering();
  return encodeWav(rendered.getChannelData(0), 16000);
}

function encodeWav(samples, sampleRate) {
  // 44-byte RIFF header followed by 16-bit little-endian PCM.
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buf);
  const str = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF"); v.setUint32(4, 36 + samples.length * 2, true); str(8, "WAVE");
  str(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sampleRate, true); v.setUint32(28, sampleRate * 2, true);
  v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  str(36, "data"); v.setUint32(40, samples.length * 2, true);
  samples.forEach((s, i) => {
    const x = Math.max(-1, Math.min(1, s));
    v.setInt16(44 + i * 2, x < 0 ? x * 0x8000 : x * 0x7fff, true);
  });
  return new Blob([buf], { type: "audio/wav" });
}

// ---------- rendering ----------
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

function render(r) {
  $("result").hidden = false;
  $("r-expected").textContent = r.expected_ipa;
  $("r-heard").textContent = r.heard_ipa;
  $("score-num").textContent = r.score;
  $("score").className = "score " + (r.score >= 85 ? "good" : r.score >= 60 ? "mid" : "low");

  const fbByIndex = Object.fromEntries(r.feedback.map((f) => [f.index, f]));
  const chips = $("chips");
  chips.replaceChildren();
  r.alignment.forEach((p, i) => {
    const chip = el("div", `chip ${p.status}`);
    chip.append(el("div", "e", p.status === "extra" ? "+" + p.heard : p.expected));
    const below = { match: "", accent: p.heard, substitution: p.heard, missing: "∅", extra: "" }[p.status];
    chip.append(el("div", "h", below));
    chip.title = {
      match: "Correct", accent: `You said [${p.heard}]: an accent variant, still correct`,
      substitution: `You said [${p.heard}] instead of /${p.expected}/`,
      missing: `/${p.expected}/ was skipped`, extra: `Extra [${p.heard}] added`,
    }[p.status];
    if (fbByIndex[i]) chip.addEventListener("click", () => focusFeedback(i));
    chip.dataset.index = i;
    chips.append(chip);
  });

  const fb = $("feedback");
  fb.replaceChildren();
  if (!r.feedback.length) {
    fb.append(el("p", "perfect", r.alignment.some((p) => p.status === "accent")
      ? "Every sound was right. The blue ones are just your accent, which is fine."
      : "Every sound was right. Nice!"));
  }
  r.feedback.forEach((f) => {
    const box = el("div", "fb" + (r.alignment[f.index].status === "extra" ? " extra" : ""));
    box.id = `fb-${f.index}`;
    box.append(el("h3", null, f.headline));
    if (f.details.length) {
      const ul = el("ul");
      f.details.forEach((d) => ul.append(el("li", null, d)));
      box.append(ul);
    }
    if (f.tip) {
      const tip = el("p", "tip");
      tip.append(el("b", null, "Try: "), document.createTextNode(f.tip));
      box.append(tip);
    }
    fb.append(box);
  });
  $("meta").textContent = `Recognizer: ${r.backend}`;
}

function focusFeedback(i) {
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.dataset.index == i));
  const box = $(`fb-${i}`);
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  box.classList.add("flash");
  setTimeout(() => box.classList.remove("flash"), 900);
}

lookupWord();
