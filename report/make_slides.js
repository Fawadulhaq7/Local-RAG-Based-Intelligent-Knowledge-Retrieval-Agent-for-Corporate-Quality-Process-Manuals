// Builds report/GMP_RAG_presentation.pptx: 9 slides in the website's theme.
// Run: node report/make_slides.js   (needs pptxgenjs and sharp)
const path = require("path");
const pptxgen = require("pptxgenjs");
const sharp = require("sharp");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(__dirname, "GMP_RAG_presentation.pptx");
const APPLY_THEME = process.env.APPLY_THEME; // optional path to the pptx skill's apply_theme.js

// Site palette (site/template.html). Dark deck: lt1 is the text colour, dk1 the ground.
const HEX = {
  ink: "07070A", panel: "0E0E14", line: "23222E", fg: "F2EFE8", mute: "908C9E",
  violet: "8B7BFF", violetHi: "D7D1FF", amber: "FFCF7A", green: "7EE0B0",
};
const THEME = {
  name: "GMP RAG Ink",
  headFontFace: "Arial Black",
  bodyFontFace: "Arial",
  colors: {
    dk1: HEX.ink, lt1: HEX.fg, dk2: HEX.panel, lt2: HEX.mute,
    accent1: HEX.violet, accent2: HEX.violetHi, accent3: HEX.amber,
    accent4: HEX.line, accent5: HEX.green, accent6: "5A4FD6",
    hlink: HEX.violetHi, folHlink: HEX.violet,
  },
};
const MONO = "Consolas";

// The arch of light from the site hero: two glowing curves meeting in the middle.
async function hornsPng(strength) {
  const curve = (d, w, c, o, blur) =>
    `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" opacity="${o}" filter="url(#b${blur})"/>`;
  const L = "M -40,-40 C 60,430 560,610 960,610";
  const R = "M 1960,-40 C 1860,430 1360,610 960,610";
  let paths = "";
  for (const d of [L, R]) {
    paths += curve(d, 220, "#4b3bd6", 0.55 * strength, 90);
    paths += curve(d, 90, "#8b7bff", 0.8 * strength, 40);
    paths += curve(d, 26, "#d7d1ff", 0.9 * strength, 10);
    paths += curve(d, 6, "#ffffff", 0.9 * strength, 2);
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">
    <defs>${[90, 40, 10, 2].map(b => `<filter id="b${b}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${b}"/></filter>`).join("")}
    <radialGradient id="g" cx="50%" cy="56%" r="35%"><stop offset="0" stop-color="#3a2fb0" stop-opacity="${0.45 * strength}"/><stop offset="1" stop-color="#07070a" stop-opacity="0"/></radialGradient></defs>
    <rect width="1920" height="1080" fill="#07070a"/>
    <ellipse cx="960" cy="600" rx="900" ry="260" fill="url(#g)"/>
    ${paths}</svg>`;
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.author = "Muhammad Fawad Ul Haq";
  pres.title = "Local RAG for Quality Manuals";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const FG = C.background1, INK = C.text1, PANEL = C.text2, MUTE = C.background2;
  const VIOLET = C.accent1, VHI = C.accent2, AMBER = C.accent3, LINE = C.accent4, GREEN = C.accent5;

  const heroBg = await hornsPng(1);
  const softBg = await hornsPng(0.55);

  const footer = [
    { text: { text: "GMP·RAG  ·  NLP  ·  NED UNIVERSITY", options: { x: 0.5, y: 5.2, w: 5, h: 0.25, fontFace: MONO, fontSize: 9, color: MUTE, margin: 0, charSpacing: 1 } } },
  ];

  pres.defineSlideMaster({
    title: "HERO",
    background: { data: heroBg },
    objects: [],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: HEX.ink },
    margin: [0.5, 0.5, 0.5, 0.5],
    objects: [
      ...footer,
      { placeholder: { options: { name: "label", type: "body", x: 0.5, y: 0.32, w: 9, h: 0.3, fontFace: MONO, fontSize: 11, color: VIOLET, margin: 0, charSpacing: 2 }, text: "[ SECTION ]" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.62, w: 9, h: 0.7, fontSize: 28, color: FG, margin: 0, valign: "middle", align: "left" }, text: "Title" } },
    ],
    slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontFace: MONO, fontSize: 9, color: MUTE, align: "right" },
  });

  const content = (section, label, title) => {
    pres.addSection({ title: section });
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
    s.addText(label, { placeholder: "label" });
    s.addText(title, { placeholder: "title" });
    return s;
  };
  const card = (s, name, x, y, w, h, fill = PANEL) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: name, x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: LINE, width: 1 } });
  const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, color: FG, fontSize: 14, ...o });

  // 1. Title
  pres.addSection({ title: "Title" });
  let s = pres.addSlide({ masterName: "HERO", sectionTitle: "Title" });
  T(s, "[ NLP COURSE PROJECT · NED UNIVERSITY ]", { objectName: "kicker", x: 0.5, y: 1.0, w: 9, h: 0.3, align: "center", fontFace: MONO, fontSize: 12, color: VIOLET, charSpacing: 2 });
  T(s, "LOCAL RAG", { objectName: "hero title", x: 0.5, y: 1.35, w: 9, h: 1.1, align: "center", fontFace: "Arial Black", fontSize: 66, charSpacing: 10 });
  T(s, "FOR QUALITY MANUALS", { objectName: "hero subtitle", x: 0.5, y: 2.45, w: 9, h: 0.35, align: "center", fontSize: 14, color: VHI, charSpacing: 12 });
  T(s, "A local agent that answers GMP questions from 13 public manuals, cites the file and page, and refuses when the manuals do not say.", { objectName: "pitch", x: 1.5, y: 3.35, w: 7, h: 0.7, align: "center", fontSize: 15 });
  T(s, [
    { text: "Muhammad Fawad Ul Haq  ·  SE-008  ·  Department of Software Engineering", options: { breakLine: true } },
    { text: "Natural Language Processing  ·  Dr. Affan Alim  ·  2025-26", options: { color: MUTE } },
  ], { objectName: "author", x: 0.5, y: 4.45, w: 9, h: 0.6, align: "center", fontFace: MONO, fontSize: 11, paraSpaceAfter: 4 });
  s.addNotes("Introduce the project: a retrieval augmented generation agent that runs fully on a laptop and answers pharmaceutical GMP questions only from 13 public manuals, with page citations.");

  // 2. Problem
  s = content("Problem", "[ 01 · THE PROBLEM ]", "Quality answers must be traceable");
  T(s, [
    { text: "QA staff search 13 FDA, EU, ICH and WHO manuals by hand to answer one audit question.", options: { breakLine: true } },
    { text: "A cloud chatbot can invent a rule that sounds right, and it sends company questions off site.", options: { breakLine: true } },
    { text: "So the agent must stay local, show its source, and say when it does not know.", options: { bold: true } },
  ], { objectName: "problem text", x: 0.5, y: 1.6, w: 3.9, h: 3.2, fontSize: 15, paraSpaceAfter: 14, valign: "top" });
  const pillars = [
    ["01", "LOCAL", "Runs on a laptop with Ollama. Nothing leaves the machine.", VIOLET],
    ["02", "CITED", "Every sentence carries a tag like [S1] that maps to a file and page.", VIOLET],
    ["03", "REFUSES", "Replies \"Not found in the provided manuals.\" when the answer is not there.", AMBER],
  ];
  pillars.forEach(([n, head, body, col], i) => {
    const y = 1.6 + i * 1.1;
    card(s, `pillar ${head}`, 4.8, y, 4.7, 0.95);
    s.addShape(pres.shapes.OVAL, { objectName: `pillar dot ${n}`, x: 5.0, y: y + 0.22, w: 0.5, h: 0.5, fill: { color: INK }, line: { color: col, width: 1.5 } });
    T(s, n, { x: 5.0, y: y + 0.22, w: 0.5, h: 0.5, align: "center", valign: "middle", fontFace: MONO, fontSize: 11, color: col });
    T(s, head, { x: 5.7, y: y + 0.12, w: 3.6, h: 0.3, fontFace: "Arial Black", fontSize: 12, color: col, charSpacing: 2 });
    T(s, body, { x: 5.7, y: y + 0.42, w: 3.65, h: 0.45, fontSize: 12, color: FG, valign: "top" });
  });
  s.addNotes("The problem: answers in quality work must be traceable to a regulation. Cloud chatbots hallucinate and leak data. Three requirements follow: local, cited, and able to refuse.");

  // 3. Data
  s = content("Data", "[ 02 · THE DATA ]", "13 manuals, cleaned and chunked");
  const stats = [["13", "public manuals", "FDA, EU, ICH, WHO"], ["332", "PDF pages", "read with PyMuPDF"], ["110k", "words kept", "110,270 after cleaning"], ["438", "chunks", "450 tokens, 15% overlap"]];
  stats.forEach(([big, lab, sub], i) => {
    const x = 0.5 + i * 2.3;
    card(s, `stat ${lab}`, x, 1.6, 2.0, 1.9);
    T(s, big, { x: x + 0.2, y: 1.75, w: 1.6, h: 0.85, fontFace: "Arial Black", fontSize: 40, color: i === 3 ? VHI : FG });
    T(s, lab.toUpperCase(), { x: x + 0.2, y: 2.65, w: 1.6, h: 0.3, fontFace: MONO, fontSize: 11, color: VIOLET, charSpacing: 1 });
    T(s, sub, { x: x + 0.2, y: 2.95, w: 1.7, h: 0.4, fontSize: 11, color: MUTE });
  });
  T(s, [
    { text: "Cleaning: ", options: { bold: true, color: VHI } },
    { text: "lines repeated at the top or bottom of many pages are removed as headers, footers and page numbers. That is 28% of lines but only 4% of words.", options: { breakLine: true } },
    { text: "Chunking: ", options: { bold: true, color: VHI } },
    { text: "sentences are packed into 450-token chunks, and every chunk keeps its page numbers for citation." },
  ], { objectName: "data notes", x: 0.5, y: 3.8, w: 9, h: 1.1, fontSize: 14, paraSpaceAfter: 8, valign: "top" });
  s.addNotes("Corpus: 13 manuals, 332 pages. Header and footer removal cuts 28 percent of lines but only 4 percent of words. Chunks of 450 tokens keep page numbers so the model can cite them.");

  // 4. Pipeline
  s = content("Pipeline", "[ 03 · HOW IT WORKS ]", "Two searches, one fused list");
  const box = (name, x, y, w, h, head, sub, col = VIOLET, fill = PANEL) => {
    card(s, name, x, y, w, h, fill);
    T(s, head, { x: x + 0.1, y: y + 0.1, w: w - 0.2, h: 0.3, fontFace: "Arial Black", fontSize: 11, color: col, align: "center" });
    T(s, sub, { x: x + 0.1, y: y + 0.42, w: w - 0.2, h: h - 0.5, fontSize: 11, color: FG, align: "center", valign: "top" });
  };
  const arrow = (x1, y1, x2, y2) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001, flipV: y2 < y1, line: { color: MUTE, width: 1.25, endArrowType: "triangle" } });
  const W = 1.3, G = 0.25, Y = 2.55, H = 1.0;
  const xs = [0.5, 0.5 + (W + G), 0.5 + 2 * (W + G), 0.5 + 3 * (W + G), 0.5 + 4 * (W + G), 0.5 + 5 * (W + G)];
  box("step question", xs[0], Y, W, H, "QUESTION", "typed on the website");
  box("step bm25", xs[1], 1.6, W, 1.1, "BM25", "keyword match on exact words");
  box("step dense", xs[1], 3.4, W, 1.1, "BGE", "meaning match, 384 numbers");
  box("step rrf", xs[2], Y, W, H, "RRF", "fuse both rankings, k = 60");
  box("step top5", xs[3], Y, W, H, "TOP 5", "[S1] to [S5] with file and page");
  box("step llm", xs[4], Y, W, H, "LOCAL LLM", "llama3.2 or qwen2.5 on Ollama");
  box("out answer", xs[5], 1.6, W, 1.1, "ANSWER", "every sentence cited", GREEN);
  box("out refuse", xs[5], 3.4, W, 1.1, "NOT FOUND", "gate below 0.595 or no support", AMBER);
  const mid = Y + H / 2;
  arrow(xs[0] + W, mid, xs[1], 2.15); arrow(xs[0] + W, mid, xs[1], 3.95);
  arrow(xs[1] + W, 2.15, xs[2], mid); arrow(xs[1] + W, 3.95, xs[2], mid);
  arrow(xs[2] + W, mid, xs[3], mid); arrow(xs[3] + W, mid, xs[4], mid);
  arrow(xs[4] + W, mid, xs[5], 2.15); arrow(xs[4] + W, mid, xs[5], 3.95);
  T(s, "Temperature 0, CPU only. Weak matches (similarity under 0.595) are refused before the model runs.", { objectName: "pipeline caption", x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, color: MUTE });
  s.addNotes("Both searches rank all chunks. Reciprocal Rank Fusion adds 1 over (60 plus rank) from each list, so chunks ranked high in both rise to the top. The top 5 go to the model as numbered sources. A similarity gate tuned on dev questions refuses weak matches early.");

  // 5. Retrieval results
  s = content("Retrieval", "[ 04 · RETRIEVAL RESULTS ]", "Hybrid search finds 80% of answers");
  s.addChart(pres.charts.BAR, [{ name: "Recall@5", labels: ["MiniLM", "BM25", "bge", "Hybrid MiniLM", "Hybrid bge"], values: [0.633, 0.673, 0.673, 0.755, 0.796] }], {
    objectName: "recall chart", x: 0.5, y: 1.5, w: 5.4, h: 3.5, barDir: "bar",
    chartColors: [HEX.violet], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    dataLabelColor: HEX.fg, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.fg, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 1, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLineShow: false, showLegend: false, barGapWidthPct: 45,
    showTitle: true, title: "Recall@5, 49 test questions, 450-token chunks", titleColor: HEX.mute, titleFontSize: 11, titleFontFace: "+mn-lt",
  });
  card(s, "result callout", 6.3, 1.6, 3.2, 3.3);
  T(s, "0.80", { x: 6.55, y: 1.75, w: 2.8, h: 0.9, fontFace: "Arial Black", fontSize: 44, color: VHI });
  T(s, "vs 0.67 for keywords alone", { x: 6.55, y: 2.6, w: 2.8, h: 0.3, fontSize: 12, color: MUTE });
  T(s, [
    { text: "39 of 49 test questions had the gold page in the top 5, against 33 for BM25.", options: { breakLine: true } },
    { text: "McNemar p = 0.031: the gain is significant.", options: { breakLine: true, bold: true } },
    { text: "Settings were tuned on dev questions only." },
  ], { x: 6.55, y: 3.05, w: 2.8, h: 1.75, fontSize: 12, paraSpaceAfter: 6, valign: "top" });
  s.addNotes("Recall at 5 is the share of questions whose gold page appears in the top 5. Hybrid with bge scores 0.80 versus 0.67 for BM25. The exact McNemar test on the 49 paired questions gives p equals 0.031.");

  // 6. Generation results
  s = content("Generation", "[ 05 · ANSWER QUALITY ]", "qwen is slower but never invents");
  const hdr = (t, col, align = "left") => ({ text: t, options: { bold: true, color: col, fontFace: MONO, fontSize: 12, align, fill: { color: HEX.panel } } });
  const row = (k, a, b, hi) => [
    { text: k, options: { color: FG } },
    { text: a, options: { color: hi === "a" ? GREEN : FG, align: "center" } },
    { text: b, options: { color: hi === "b" ? GREEN : FG, align: "center", bold: hi === "b" } },
  ];
  s.addTable([
    [hdr("49 answerable + 13 trick questions", MUTE), hdr("llama3.2 3B", VIOLET, "center"), hdr("qwen2.5 7B", VHI, "center")],
    row("Correct answers", "34 / 49", "34 / 49"),
    row("Trick questions refused", "10 / 13", "13 / 13", "b"),
    row("Invented answers", "2", "0", "b"),
    row("Answers with citations", "34 / 45", "42 / 42", "b"),
    row("Invalid citations", "3", "0", "b"),
    row("Average time per answer", "33 s", "70 s", "a"),
  ], { objectName: "model table", x: 0.5, y: 1.6, w: 9, colW: [4.4, 2.3, 2.3], rowH: 0.42, fontSize: 13, fontFace: "Arial", border: { type: "solid", pt: 0.75, color: HEX.line }, fill: { color: HEX.ink }, valign: "middle", margin: [0, 0.12, 0, 0.12] });
  T(s, "Same accuracy. qwen refuses every trick question and cites every answer; llama is twice as fast.", { objectName: "table caption", x: 0.5, y: 4.7, w: 9, h: 0.35, fontSize: 12, color: MUTE });
  s.addNotes("Both models got 34 of 49 answerable questions fully right. The difference is safety: qwen refused all 13 unanswerable questions and never invented a fact, llama invented 2 answers and left 11 answers uncited. llama is about twice as fast.");

  // 7. Demo
  s = content("Demo", "[ 06 · LIVE DEMO ]", "Ask it live in the browser");
  s.addImage({ objectName: "website screenshot", path: path.join(ROOT, "report", "figures", "site.png"), x: 0.5, y: 1.5, w: 5.1, h: 5.1 * 770 / 1140 });
  T(s, [
    { text: "start.bat starts Ollama, loads both models and opens 127.0.0.1:8000.", options: { bullet: true, breakLine: true } },
    { text: "Answers stream word by word with [S#] tags and the five source passages.", options: { bullet: true, breakLine: true } },
    { text: "\"Both\" mode puts llama and qwen side by side.", options: { bullet: true, breakLine: true } },
    { text: "Repeated questions return in under a second from the cache.", options: { bullet: true } },
  ], { objectName: "demo points", x: 6.2, y: 1.6, w: 3.3, h: 3.4, fontSize: 13, paraSpaceAfter: 10, valign: "top" });
  s.addNotes("Switch to the browser at 127.0.0.1:8000. Click an example chip such as the retesting question, choose both models, and show the citations and the source passages. Then ask the password length question to show a refusal.");

  // 8. Errors
  s = content("Errors", "[ 07 · ERROR ANALYSIS ]", "Most failures start at retrieval");
  s.addChart(pres.charts.BAR, [{ name: "Cases", labels: ["PDF artefact copied", "Invented answer", "False refusal", "Incomplete answer", "Citation problems", "Retrieval miss"], values: [2, 2, 4, 7, 14, 17] }], {
    objectName: "error chart", x: 0.5, y: 1.5, w: 5.4, h: 3.5, barDir: "bar",
    chartColors: [HEX.violet], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
    dataLabelColor: HEX.fg, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.fg, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 20, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLineShow: false, showLegend: false, barGapWidthPct: 45,
    showTitle: true, title: "Cases on the test set, both models", titleColor: HEX.mute, titleFontSize: 11, titleFontFace: "+mn-lt",
  });
  card(s, "error callout", 6.3, 1.6, 3.2, 3.3);
  T(s, "17 / 20", { x: 6.55, y: 1.75, w: 2.8, h: 0.8, fontFace: "Arial Black", fontSize: 36, color: AMBER });
  T(s, "bad answers on missed questions", { x: 6.55, y: 2.5, w: 2.8, h: 0.3, fontSize: 12, color: MUTE });
  T(s, [
    { text: "When the gold page is not in the top 5, the model cannot answer well.", options: { breakLine: true } },
    { text: "Citation problems are llama only (11 uncited, 3 invalid).", options: { breakLine: true } },
    { text: "Next: a reranker and query rewriting.", options: { bold: true } },
  ], { x: 6.55, y: 2.95, w: 2.8, h: 1.85, fontSize: 12, paraSpaceAfter: 6, valign: "top" });
  s.addNotes("10 of 49 test questions had no gold page in the top 5, and 17 of the 20 answers to them were wrong, partial or refused. So retrieval, not the language model, is the main limit. Citation problems come only from the small llama model.");

  // 9. Conclusion
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "HERO", sectionTitle: "Conclusion" });
  s.background = { data: softBg };
  T(s, "[ 08 · CONCLUSION ]", { objectName: "kicker", x: 0.5, y: 0.45, w: 9, h: 0.3, align: "center", fontFace: MONO, fontSize: 12, color: VIOLET, charSpacing: 2 });
  T(s, "WHAT IT SHOWS", { objectName: "closing title", x: 0.5, y: 0.8, w: 9, h: 0.7, align: "center", fontFace: "Arial Black", fontSize: 32, charSpacing: 6 });
  const take = [
    ["Hybrid beats keywords", "Recall@5 0.80 vs 0.67\np = 0.031", VHI],
    ["A local 7B model can be safe", "13 / 13 refusals, no invented facts", GREEN],
    ["Retrieval sets the ceiling", "17 of 20 bad answers came from misses", AMBER],
  ];
  take.forEach(([h, b, col], i) => {
    const x = 0.5 + i * 3.1;
    card(s, `takeaway ${i + 1}`, x, 1.95, 2.8, 1.35);
    T(s, h, { x: x + 0.2, y: 2.07, w: 2.4, h: 0.55, fontFace: "Arial Black", fontSize: 12, color: col, valign: "top" });
    T(s, b, { x: x + 0.2, y: 2.65, w: 2.4, h: 0.55, fontSize: 12, valign: "top" });
  });
  T(s, "Limits: 49 test questions, one annotator, CPU speed.", { objectName: "limits", x: 0.5, y: 3.55, w: 9, h: 0.3, align: "center", fontSize: 12, color: MUTE });
  T(s, "THANK YOU  ·  QUESTIONS?", { objectName: "thanks", x: 0.5, y: 4.1, w: 9, h: 0.45, align: "center", fontFace: "Arial Black", fontSize: 18, charSpacing: 4 });
  T(s, "github.com/Fawadulhaq7", { objectName: "repo", x: 0.5, y: 4.65, w: 9, h: 0.3, align: "center", fontFace: MONO, fontSize: 11, color: VIOLET,
    hyperlink: { url: "https://github.com/Fawadulhaq7/Local-RAG-Based-Intelligent-Knowledge-Retrieval-Agent-for-Corporate-Quality-Process-Manuals" } });
  s.addNotes("Three takeaways: hybrid retrieval is significantly better than keywords, a 7B local model can refuse safely, and retrieval is the main limit. Limits: a small test set scored by one person, and CPU speed. Then take questions.");

  await pres.writeFile({ fileName: OUT });
  if (APPLY_THEME) {
    const { applyTheme } = require(APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("Wrote " + OUT);
}

main().catch(e => { console.error(e); process.exit(1); });
