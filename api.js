// The only file that talks to the backend.
const CONFIG = { USE_MOCK: true, BASE_URL: "http://localhost:8000/api/v1", POLL_MS: 1000, TIMEOUT_MS: 120000 };

const sample = (verdict, confidence, en, hi, bn, ta) => ({ verdict, confidence, text: { en, hi, bn, ta } });
const SAMPLES = {
  flood: sample("misleading", 0.94,
    ["Dam burst floods Kolkata streets today!", "In this sample, the footage is old monsoon waterlogging from July 2021."],
    ["बाँध टूटने से आज कोलकाता की सड़कों पर बाढ़!", "इस नमूने में वीडियो जुलाई 2021 के पुराने जलभराव का है।"],
    ["বাঁধ ভেঙে আজ কলকাতার রাস্তা প্লাবিত!", "এই নমুনায় ভিডিওটি জুলাই ২০২১-এর পুরনো জল জমার।"],
    ["அணை உடைந்து இன்று கொல்கத்தா தெருக்களில் வெள்ளம்!", "இந்த மாதிரியில் காணொளி ஜூலை 2021-இன் பழைய நீர்த்தேக்கம்."]),
  scheme: sample("false", 0.98,
    ["Government gives everyone a free phone. Click to register.", "In this sample, no such scheme exists and the link is a scam."],
    ["सरकार सबको मुफ़्त फ़ोन दे रही है। पंजीकरण करें।", "इस नमूने में ऐसी कोई योजना नहीं है और लिंक धोखा है।"],
    ["সরকার সবাইকে বিনামূল্যে ফোন দিচ্ছে। নথিভুক্ত করুন।", "এই নমুনায় এমন কোনো প্রকল্প নেই, লিঙ্কটি প্রতারণা।"],
    ["அரசு அனைவருக்கும் இலவச போன் தருகிறது. பதிவு செய்யுங்கள்.", "இந்த மாதிரியில் அப்படி ஒரு திட்டம் இல்லை; இணைப்பு மோசடி."]),
  audio: sample("ai_generated", 0.91,
    ["Voice note of a politician announcing a ban.", "In this sample, the voice is an AI clone."],
    ["प्रतिबंध की घोषणा करता एक नेता का वॉइस नोट।", "इस नमूने में आवाज़ AI से बनाई गई है।"],
    ["নিষেধাজ্ঞা ঘোষণা করা এক নেতার ভয়েস নোট।", "এই নমুনায় কণ্ঠটি AI দিয়ে নকল করা।"],
    ["தடையை அறிவிக்கும் அரசியல்வாதியின் குரல் பதிவு.", "இந்த மாதிரியில் குரல் AI மூலம் உருவாக்கப்பட்டது."])
};

const sleep = ms => new Promise(r => setTimeout(r, ms));

function mockResult(id, lang) {
  const s = SAMPLES[id];
  if (!s) return { id, demo: true, verdict: "unverified", confidence: null, claim: "—",
    explanation: "Demo mode cannot check your own content. Connect a backend.", sources: [], audioUrl: null };
  return { id, demo: true, verdict: s.verdict, confidence: s.confidence, claim: s.text[lang][0],
    explanation: s.text[lang][1], sources: [{ tier: "A", title: "Sample source (placeholder)", url: "https://example.org" }], audioUrl: null };
}

async function request(path, options) {
  const res = await fetch(CONFIG.BASE_URL + path, { ...options, signal: AbortSignal.timeout(30000) });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return res.json();
}

const Api = {
  // input: { type: "url"|"text"|"file", value, sampleId? }
  async verify(input, lang, onStage) {
    // Demo chips always use local sample data, so they never pose as backend results.
    if (CONFIG.USE_MOCK || input.sampleId) {
      for (let i = 0; i < 4; i++) { onStage(i); await sleep(600); }
      return mockResult(input.sampleId || "custom", lang);
    }
    const body = new FormData();
    body.append("type", input.type);
    body.append("lang", lang);
    body.append(input.type === "file" ? "file" : "content", input.value);
    const { id } = await request("/verifications", { method: "POST", body });
    const end = Date.now() + CONFIG.TIMEOUT_MS;
    while (Date.now() < end) {
      const job = await request(`/verifications/${encodeURIComponent(id)}?lang=${lang}`);
      if (job.status === "done") return job.result;
      if (job.status === "failed") throw new Error("Job failed");
      onStage(job.stage);
      await sleep(CONFIG.POLL_MS);
    }
    throw new Error("Timed out");
  },
  async get(result, lang) {
    if (result.demo) return mockResult(result.id, lang);
    return (await request(`/verifications/${encodeURIComponent(result.id)}?lang=${lang}`)).result;
  }
};
