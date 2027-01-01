const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
let lang = "en", type = "url", file = null, result = null, busy = false;
const t = k => I18N[lang][k];

function translate() {
  document.documentElement.lang = lang;
  $$("[data-i18n]").forEach(e => e.textContent = t(e.dataset.i18n));
  $$("[data-ph]").forEach(e => e.placeholder = t(e.dataset.ph));
  $("#error").textContent = "";
  if (result) render();
}

function setType(next) {
  type = next;
  $$("#tabs button").forEach(b => b.setAttribute("aria-pressed", b.dataset.type === type));
  $("#url").hidden = type !== "url";
  $("#text").hidden = type !== "text";
  $("#drop").hidden = type !== "file";
  $("#error").textContent = "";
}

// Text is inserted with textContent only, so backend data cannot inject HTML.
function render() {
  $("#note").textContent = "";
  $("#demoNote").hidden = !result.demo;
  $("#badge").textContent = t(result.verdict) || t("unverified");
  $("#badge").className = result.verdict;
  $("#confidence").textContent = result.confidence == null ? "" : `${Math.round(result.confidence * 100)}% ${t("confidence")}`;
  $("#claimText").textContent = result.claim;
  $("#realityText").textContent = result.explanation;
  $("#sources").replaceChildren(...(result.sources || []).map(s => {
    const li = document.createElement("li");
    const a = document.createElement(/^https?:\/\//i.test(s.url) ? "a" : "span");
    a.textContent = `Tier ${s.tier}: ${s.title}`;
    if (a.tagName === "A") { a.href = s.url; a.target = "_blank"; a.rel = "noopener noreferrer"; }
    li.append(a);
    return li;
  }));
}

function readInput() {
  if (type === "file") {
    if (!file) throw "errFile";
    if (file.size > 25 * 1024 * 1024) throw "errSize";
    return { type, value: file };
  }
  const value = $("#" + type).value.trim();
  if (type === "url" && !/^https?:\/\/\S+\.\S+/i.test(value)) throw "errUrl";
  if (type === "text" && value.length < 10) throw "errText";
  return { type, value };
}

async function run(input) {
  if (busy) return;
  busy = true;
  $("#submit").disabled = true;
  $("#error").textContent = "";
  $("#result").hidden = true;
  $("#pipeline").hidden = false;
  result = null;
  const stage = n => $$(".steps li").forEach((li, i) => li.className = i < n ? "done" : i === n ? "active" : "");
  stage(0);
  try {
    result = await Api.verify(input, lang, stage);
    result = await refresh(result);
    render();
    $("#result").hidden = false;
    $("#result").scrollIntoView({ behavior: "smooth" });
  } catch (e) {
    console.error(e);
    $("#error").textContent = t("errNet");
  }
  $("#pipeline").hidden = true;
  $("#submit").disabled = false;
  busy = false;
}

// Re-fetch in case the language changed while the check was running.
const refresh = r => Api.get(r, lang);

$("#tabs").onclick = e => e.target.dataset.type && setType(e.target.dataset.type);
$("#form").onsubmit = e => {
  e.preventDefault();
  try { run(readInput()); } catch (key) { $("#error").textContent = t(key); }
};
$$("[data-sample]").forEach(b => b.onclick = () => run({ type: "text", value: "", sampleId: b.dataset.sample }));

const pick = f => { if (f) { file = f; $("#fileName").textContent = f.name; } };
$("#file").onchange = e => pick(e.target.files[0]);
const drop = $("#drop");
drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); pick(e.dataTransfer.files[0]); };

$("#lang").onchange = async e => {
  lang = e.target.value;
  speechSynthesis?.cancel();
  if (result) { try { result = await refresh(result); } catch (err) { console.error(err); } }
  translate();
};

const reply = () => [
  result.demo ? t("demo") : "", `${t(result.verdict) || t("unverified")}: ${result.explanation}`,
  ...(result.demo ? [] : (result.sources || []).map(s => s.url))
].filter(Boolean).join("\n");

$("#listen").onclick = () => {
  if (result.audioUrl) return new Audio(result.audioUrl).play();
  const voice = window.speechSynthesis?.getVoices().find(v => v.lang.startsWith(lang));
  if (!voice) return $("#note").textContent = t("noVoice");
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(reply());
  u.voice = voice; u.lang = voice.lang;
  speechSynthesis.speak(u);
};
$("#copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(reply());
    $("#copy").textContent = t("copied");
    setTimeout(() => $("#copy").textContent = t("copy"), 1500);
  } catch (e) { console.error(e); }
};
$("#again").onclick = () => { result = null; $("#result").hidden = true; scrollTo({ top: 0, behavior: "smooth" }); };

translate();
