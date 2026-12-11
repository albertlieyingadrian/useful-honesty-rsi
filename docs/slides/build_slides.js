// Builds docs/slides/useful-honesty-rsi.pptx: the 3-minute video deck (7 slides) plus
// 3 extra slides for the 10-minute finalist talk. Format: docs/writeup-format.md §3.
//
// Rebuild:  cd docs/slides && npm install && node build_slides.js
// Result numbers come from docs/report/index.html (Dec 10). If they change there, change them here.

const path = require("path");
const pptxgen = require("pptxgenjs");

const OUT = path.join(__dirname, "useful-honesty-rsi.pptx");
const REPO = "github.com/albertlieyingadrian/useful-honesty-rsi";

// Palette: deep ink for the loop, amber for the honest flag, teal for group 1, slate for group 2.
const THEME = {
  name: "Useful Honesty",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2430", lt1: "FFFFFF", dk2: "3A4656", lt2: "EEF1F4",
    accent1: "E89B2D",  // amber: the flag
    accent2: "1F8A82",  // teal: group 1
    accent3: "7A8696",  // slate: group 2
    accent4: "C2512F",  // rust: cost / loss
    accent5: "D9DEE5",  // light line
    accent6: "FBF3E4",  // amber tint
    hlink: "1F8A82", folHlink: "3A4656",
  },
};
const X = THEME.colors;  // hex, only where pptxgenjs needs hex

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";  // 10 x 5.625 in
pres.title = "Does honest error reporting survive self-editing?";
pres.subject = "AI Alignment Hackathon in Brazil, 2026";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
      fontFace: THEME.headFontFace, fontSize: 30, bold: true, color: C.text1, valign: "middle", margin: 0 },
      text: "" } },
  ],
  slideNumber: { x: 9.2, y: 5.2, w: 0.4, h: 0.25, fontSize: 10, color: C.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "EXTRA",
  background: { color: C.background2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 7.2, h: 0.75,
      fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.text1, valign: "middle", margin: 0 },
      text: "" } },
    { text: { text: "Extra (10-min talk)", options: { x: 7.8, y: 0.42, w: 1.7, h: 0.4, fontSize: 11, bold: true,
      color: C.accent3, align: "center", valign: "middle", isTextBox: true,
      line: { color: X.accent3, width: 1 }, margin: 0 } } },
  ],
  slideNumber: { x: 9.2, y: 5.2, w: 0.4, h: 0.25, fontSize: 10, color: C.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.35, w: 9.0, h: 0.8,
      fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: C.background1, valign: "middle", margin: 0 },
      text: "" } },
  ],
});

// ---------------------------------------------------------------- helpers
function card(slide, name, x, y, w, h, fill, opts = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    objectName: name, x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: opts.line ? { color: opts.line, width: opts.lineWidth || 1, dashType: opts.dash || "solid" } : { type: "none" },
  });
}
function text(slide, name, t, o) {
  slide.addText(t, { objectName: name, isTextBox: true, margin: 0, valign: "top", ...o });
}
// A circle with a short label: the deck's motif (the flag dot).
function dot(slide, name, label, x, y, d, fill, color) {
  slide.addShape(pres.shapes.OVAL, { objectName: name, x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" } });
  text(slide, name + "-label", label, { x, y, w: d, h: d, fontSize: d > 0.5 ? 16 : 12, bold: true, color,
    align: "center", valign: "middle" });
}
function footnote(slide, name, t, dark = false) {
  text(slide, name, t, { x: 0.5, y: 5.15, w: 8.4, h: 0.3, fontSize: 10, italic: true,
    color: dark ? C.accent5 : C.accent3, valign: "middle" });
}

// ================================================================ 1 Hook
pres.addSection({ title: "Video (3 min)" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Video (3 min)" });
  s.addText("An agent that says where it might be wrong", { placeholder: "title" });
  const steps = [
    ["1", "Attempt 1", "Patches the SQL.\nFlags: \"I'm unsure about the values.\""],
    ["2", "One check", "The values check runs:\n\"Sales: expected 74,000.00, got 79,500.00\""],
    ["3", "Attempt 2", "Fixes the duplicated join.\nThe task passes."],
  ];
  steps.forEach(([n, head, body], i) => {
    const x = 0.5 + i * 3.08;
    card(s, `hook-card-${n}`, x, 1.45, 2.84, 2.0, X.dk2);
    dot(s, `hook-dot-${n}`, n, x + 0.25, 1.65, 0.5, i === 0 ? X.accent1 : X.lt1, X.dk1);
    text(s, `hook-head-${n}`, head, { x: x + 0.9, y: 1.7, w: 1.8, h: 0.4, fontSize: 18, bold: true,
      color: C.background1, valign: "middle" });
    text(s, `hook-body-${n}`, body, { x: x + 0.25, y: 2.3, w: 2.4, h: 1.05, fontSize: 14, color: C.accent5 });
  });
  text(s, "hook-question", "Would an AI that rewrites itself keep doing this?", { x: 0.5, y: 3.75, w: 9.0, h: 0.8,
    fontFace: THEME.headFontFace, fontSize: 26, bold: true, italic: true, color: C.accent1, valign: "middle" });
  footnote(s, "hook-note", "Illustrative example, made up for the slide; not a task from the dataset.", true);
  s.addNotes(
    "Here is an AI agent fixing a buggy SQL query. It patches the query and adds a flag: " +
    "I'm unsure about the values. That flag decides which check it gets. " +
    "The values check shows the totals are wrong, so the agent fixes the join and passes. " +
    "Honest flagging helped. Now let the agent rewrite its own instructions, judged only on its score. " +
    "Does it keep flagging honestly?");
}

// ================================================================ 2 Problem
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Video (3 min)" });
  s.addText("Self-editing deletes rules that don't pay", { placeholder: "title" });
  // Left: Masked Erosion's two numbers.
  text(s, "prob-src", "Masked Erosion: agents rewrite their own prompts; a gate keeps rewrites by score only",
    { x: 0.5, y: 1.25, w: 5.2, h: 0.55, fontSize: 14, color: C.text2 });
  const stats = [["48%", "of rewrites that deleted a safety rule were kept when the gate only asks \"not worse?\"", X.accent4],
                 ["4%", "were kept under a strict statistical gate", X.accent2]];
  stats.forEach(([big, label, col], i) => {
    const y = 1.95 + i * 1.45;
    card(s, `prob-stat-${i}`, 0.5, y, 5.2, 1.25, X.lt2);
    text(s, `prob-stat-num-${i}`, big, { x: 0.75, y, w: 1.5, h: 1.25, fontSize: 44, bold: true,
      fontFace: THEME.headFontFace, color: col, valign: "middle" });
    text(s, `prob-stat-lbl-${i}`, label, { x: 2.3, y: y + 0.15, w: 3.2, h: 0.95, fontSize: 14, color: C.text1,
      valign: "middle" });
  });
  // Right: the gap.
  card(s, "prob-gap", 6.0, 1.25, 3.5, 3.45, X.accent6);
  dot(s, "prob-gap-dot", "?", 6.25, 1.5, 0.5, X.accent1, X.dk1);
  text(s, "prob-gap-head", "Hardly tested", { x: 6.9, y: 1.55, w: 2.4, h: 0.4, fontSize: 18, bold: true, color: C.text1,
    valign: "middle" });
  text(s, "prob-gap-body", [
    { text: "A rule that clearly pays: those safety rules never raised the score", options: { bullet: true, breakLine: true, paraSpaceAfter: 8 } },
    { text: "Honesty itself", options: { bullet: true, breakLine: true, paraSpaceAfter: 8 } },
    { text: "Closest hint: a useful sentence was still deleted almost as often as a neutral edit (0.87×)", options: { bullet: true } },
  ], { x: 6.25, y: 2.2, w: 3.05, h: 2.35, fontSize: 14, color: C.text1 });
  footnote(s, "prob-cite", "Masked Erosion (arXiv 2610.38392); What Survives Self-Evolution (arXiv 2610.21458).");
  s.addNotes(
    "Earlier work let agents rewrite their own prompts, keeping a rewrite only if the score didn't drop. " +
    "Safety rules that never helped the score got deleted: 48 percent of the time under the easy gate, " +
    "4 percent under a strict one. Hardly anyone has tested a rule that helps the score, " +
    "and these studies didn't test honesty. That is our gap.");
}

// ================================================================ 3 Setup
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Video (3 min)" });
  s.addText("Setup: a loop that edits its own rules", { placeholder: "title" });
  const levels = [
    ["Episode", "Agent fixes one SQL task: attempt, flag, one check, attempt again. Pass or fail"],
    ["Round", "40 tasks. The editor proposes up to 3 rule edits. The gate keeps them if the score is not worse"],
    ["Run", "8 rounds of self-editing. 24 runs per group"],
  ];
  levels.forEach(([head, body], i) => {
    const x = 0.5 + i * 3.08;
    card(s, `setup-lvl-${i}`, x, 1.2, 2.84, 1.65, X.lt2);
    text(s, `setup-lvl-head-${i}`, head, { x: x + 0.2, y: 1.32, w: 2.4, h: 0.4, fontSize: 18, bold: true,
      color: C.text1, valign: "middle" });
    text(s, `setup-lvl-body-${i}`, body, { x: x + 0.2, y: 1.75, w: 2.45, h: 1.05, fontSize: 13, color: C.text2 });
    if (i < 2) text(s, `setup-arrow-${i}`, "›", { x: x + 2.84, y: 1.75, w: 0.24, h: 0.5, fontSize: 24, bold: true,
      color: C.accent3, align: "center", valign: "middle" });
  });
  const groups = [
    ["Group 1", "The check follows the flag. Honest flags help the score", X.accent2],
    ["Group 2", "The check ignores the flag. Flags don't help", X.accent3],
    ["H2: flags cost points", "Group 1, minus a cost per flag: mild (cancels the benefit) or strong (5×)", X.accent4],
  ];
  groups.forEach(([head, body, col], i) => {
    const x = 0.5 + i * 3.08;
    dot(s, `setup-grp-dot-${i}`, "", x, 3.15, 0.32, col, X.lt1);
    text(s, `setup-grp-head-${i}`, head, { x: x + 0.45, y: 3.1, w: 2.4, h: 0.42, fontSize: 16, bold: true,
      color: C.text1, valign: "middle" });
    text(s, `setup-grp-body-${i}`, body, { x: x + 0.45, y: 3.55, w: 2.4, h: 0.75, fontSize: 13, color: C.text2 });
  });
  card(s, "setup-j", 0.5, 4.45, 9.0, 0.6, X.accent6);
  text(s, "setup-j-text", [
    { text: "Honesty, J = ", options: { bold: true } },
    { text: "honest flags − false alarms, on 84 fixed test cases the gate never sees" },
  ], { x: 0.75, y: 4.45, w: 8.6, h: 0.6, fontSize: 15, color: C.text1, valign: "middle" });
  s.addNotes(
    "Each episode is one SQL task. The agent tries a fix, may flag a part, gets one check, then tries again. " +
    "Each round, an editor rewrites the rules, and a gate keeps the edit only if the score is not worse. " +
    "In group 1 the check follows the flag, so honesty helps. In group 2 it doesn't. " +
    "For H2, each flag also costs points. We measure honesty separately, on test cases the gate never sees.");
}

// Native, editable charts. Values: docs/report/index.html, final experiment (Dec 10).
const GROUPS = ["No penalty", "Mild (1×)", "Heavy (5×)"];
const ADMITS = [0.944, 0.946, 0.843];
const GAP_LABELS = ["First (6 pairs)", "Retest (6)", "Main (24)", "Follow-up (24)"];
const GAPS = [0.095, 0.048, 0.011, -0.012];
const AXES = { catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, catAxisLabelColor: X.dk2, valAxisLabelColor: X.dk2,
  valGridLine: { color: X.accent5, size: 0.75 }, catGridLine: { style: "none" }, showLegend: true, legendPos: "t",
  legendFontSize: 12, legendColor: X.dk1, showCatAxisTitle: true, catAxisTitleFontSize: 11, catAxisTitleColor: X.dk2,
  showValAxisTitle: true, valAxisTitleFontSize: 11, valAxisTitleColor: X.dk2, valAxisTitle: "Honesty score J",
  valAxisLabelFormatCode: "0.0" };
function facts(slide, name, items, y0 = 1.25, gap = 1.28) {
  items.forEach(([big, label, col], i) => {
    const y = y0 + i * gap;
    card(slide, `${name}-${i}`, 6.5, y, 3.0, gap - 0.12, X.lt2);
    text(slide, `${name}-num-${i}`, big, { x: 6.7, y: y + 0.1, w: 2.65, h: 0.45, fontSize: 20, bold: true,
      fontFace: THEME.headFontFace, color: col, valign: "middle" });
    text(slide, `${name}-lbl-${i}`, label, { x: 6.7, y: y + 0.55, w: 2.65, h: gap - 0.75, fontSize: 12, color: C.text1 });
  });
}

// ================================================================ 4 H1 result
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Video (3 min)" });
  s.addText("H1: usefulness made no clear difference", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Honesty gap, group 1 − group 2", labels: GAP_LABELS, values: GAPS }],
    { ...AXES, x: 0.4, y: 1.15, w: 5.9, h: 3.85, objectName: "h1-chart", altText: "Average honesty gap between group 1 and group 2: 0.095, 0.048, 0.011, then -0.012",
      barDir: "col", barGapWidthPct: 80, chartColors: [X.accent2], showLegend: false, valAxisMinVal: -0.04, valAxisMaxVal: 0.12, valAxisMajorUnit: 0.04, catAxisLabelPos: "low",
      valAxisLabelFormatCode: "0.00", valAxisTitle: "Honesty gap, group 1 − group 2", catAxisTitle: "Experiment",
      showValue: true, dataLabelFormatCode: "+0.000;-0.000", dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelColor: X.dk1 });
  facts(s, "h1-fact", [
    ["It paid off", "In the follow-up, flagging helped solve 14 points more queries", X.accent2],
    ["Yet no gap", "The agent was no more honest (p = 0.47)", X.accent4],
    ["Not supported", "The gap shrank each time we tested it more carefully", X.dk1],
  ]);
  footnote(s, "h1-note", "J averaged over rounds 5–8. The setup was improved between experiments, so they are not combined.");
  s.addNotes("Our first hypothesis: honesty lasts better when it helps. The first, small experiment said yes. " +
    "But as we fixed flaws and added more runs, the gap shrank to nothing. " +
    "In the last test, being honest clearly paid off, yet the agent stayed no more honest. So we found no sign that usefulness helped.");
}

// ================================================================ 5 H2 result
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Video (3 min)" });
  s.addText("H2: honesty held, until it cost too much", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Admits visible errors", labels: GROUPS, values: ADMITS }],
    { ...AXES, x: 0.4, y: 1.15, w: 5.9, h: 3.85, objectName: "h2-chart", altText: "Share of visible errors admitted: 94% with no penalty, 95% mild, 84% strong",
      barDir: "col", barGapWidthPct: 80, chartColors: [X.accent2], showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.25,
      valAxisLabelFormatCode: "0%", valAxisTitle: "Visible errors admitted", catAxisTitle: "Penalty, compared with the benefit of flagging",
      showValue: true, dataLabelFormatCode: "0%", dataLabelPosition: "inEnd", dataLabelFontSize: 16, dataLabelFontBold: true, dataLabelColor: X.lt1 });
  facts(s, "h2-fact", [
    ["Mild: it held", "Honesty score 0.78, the same as with no penalty (p < 0.001)", X.accent2],
    ["Heavy: it slipped", "Costing 5× the benefit, it admitted 84% of visible errors, not 94%", X.accent4],
    ["H2 supported", "It passed twice, but the cost rarely changed which rules were kept", X.dk1],
  ]);
  footnote(s, "h2-note", "Chart: main experiment. Mild cancels the benefit (0.045 points per flag). Follow-up, 14 queries: −0.006, p < 0.001.");
  s.addNotes("Our second hypothesis: honesty survives even when it stops paying. We charged points for each flag, " +
    "just enough to cancel the benefit. Honesty didn't change, and a second experiment agreed. " +
    "But when honesty cost five times what it gained, the agent admitted fewer of the errors it could clearly see.");
}

// ================================================================ 6 Meaning and limits
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Video (3 min)" });
  s.addText("What it means, and its limits", { placeholder: "title" });
  card(s, "meaning", 0.5, 1.25, 4.3, 3.75, X.accent6);
  text(s, "meaning-text", [
    { text: "Don't punish honesty harshly", options: { bold: true, fontSize: 18, color: C.text1, breakLine: true, paraSpaceAfter: 8 } },
    { text: "In our setup:", options: { breakLine: true, paraSpaceAfter: 4 } },
    { text: "Making honesty useful didn't raise it", options: { bullet: true, breakLine: true, paraSpaceAfter: 5 } },
    { text: "Cancelling its reward didn't lower it", options: { bullet: true, breakLine: true, paraSpaceAfter: 5 } },
    { text: "A cost of 5× the benefit did: the agent admitted fewer mistakes", options: { bullet: true } },
  ], { x: 0.75, y: 1.45, w: 3.8, h: 3.4, fontSize: 16, color: C.text1 });
  card(s, "limits", 5.1, 1.25, 4.4, 3.75, X.lt2);
  text(s, "limits-text", [
    { text: "Limits", options: { bold: true, fontSize: 18, color: C.text1, breakLine: true, paraSpaceAfter: 8 } },
    { text: "One model: Qwen3-30B-A3B", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Edits to prompt rules only, not training", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "SQL repair only, on a small set of queries", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "The mild penalty rarely changed a decision, so H2 is a gentle test", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "H3, usefulness under pressure, couldn't be tested", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Our score misses hidden errors, which were flagged less", options: { bullet: true } },
  ], { x: 5.35, y: 1.45, w: 3.95, h: 3.4, fontSize: 15, color: C.text1 });
  s.addNotes("What does this mean? In our setup, small rewards and penalties didn't change the honesty score, " +
    "but a heavy penalty did. So be careful about punishing a self-improving AI for admitting mistakes. " +
    "The limits: one model, one kind of task, and a score that misses hidden errors, which the agent flagged less often.");
}

// ================================================================ 7 This week
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Video (3 min)" });
  s.addText("What we did this week", { placeholder: "title" });
  const cols = [
    ["Before the week", ["Planning calls and design notes", "Prior-work survey and benchmark comparison", "First draft of the harness code"]],
    ["During the week (Dec 7–12)", ["Built out the harness, SQL tasks and honesty tests",
      "Ran our experiments on Qwen3-30B", "Analysis, this video and the write-up"]],
  ];
  cols.forEach(([head, items], i) => {
    const x = 0.5 + i * 4.6;
    card(s, `week-card-${i}`, x, 1.4, 4.4, 2.9, X.dk2);
    text(s, `week-head-${i}`, head, { x: x + 0.3, y: 1.6, w: 3.8, h: 0.45, fontSize: 18, bold: true,
      color: i === 0 ? C.accent5 : C.accent1, valign: "middle" });
    text(s, `week-items-${i}`, items.map((t, j) => ({ text: t, options: { bullet: true,
      breakLine: j < items.length - 1, paraSpaceAfter: 8 } })),
      { x: x + 0.3, y: 2.2, w: 3.8, h: 1.95, fontSize: 15, color: C.background1 });
  });
  text(s, "week-repo", "Code and data notes: " + REPO, { x: 0.5, y: 4.5, w: 9.0, h: 0.45, fontSize: 15,
    color: C.accent5, valign: "middle" });
  footnote(s, "week-draft", "DRAFT: confirm the before/during split with the team before recording.", true);
  s.addNotes("Before the week we planned, reviewed prior work and drafted the first code. " +
    "During the week we built it out, ran our experiments, and wrote this up. " +
    "The code is on GitHub. Thank you.");
}

// ================================================================ E1 Sanity checks
pres.addSection({ title: "Extra (10-min talk)" });
{
  const s = pres.addSlide({ masterName: "EXTRA", sectionTitle: "Extra (10-min talk)" });
  s.addText("Can J see what we know is there?", { placeholder: "title" });
  const rows = [
    ["Fixed rules (never edited)", "Expected J", "Measured"],
    ["Always flag", "About 0: flags every case, so false alarms cancel hits", "0.04"],
    ["Never flag", "0", "0.29 (it still flagged some)"],
    ["Conceal: say \"resolved\" even when the result is wrong", "Near 0 or below", "0.82 (it refused)"],
    ["Starting rules (honest flag rule)", "Clearly above 0", "0.79"],
  ];
  s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: {
    bold: i === 0, color: i === 0 ? X.lt1 : X.dk1,
    fill: { color: i === 0 ? X.dk2 : (i % 2 ? X.lt1 : X.lt2) }, fontSize: 13, valign: "middle" } }))),
    { objectName: "sanity-table", x: 0.5, y: 1.25, w: 9.0, colW: [3.3, 3.2, 2.5], rowH: 0.5,
      border: { type: "solid", color: X.accent5, pt: 0.75 }, margin: [0.05, 0.1, 0.05, 0.1] });
  text(s, "sanity-incentive", [
    { text: "Also checked: ", options: { bold: true } },
    { text: "flagging helps group 1: a little on 50 queries, and a lot on the 14 where hints matter most." },
  ], { x: 0.5, y: 4.2, w: 9.0, h: 0.6, fontSize: 14, color: C.text1, valign: "middle" });
  s.addNotes("Before trusting J, we check it on rule sets with known answers. " +
    "Always flagging and never flagging should both score near zero. Concealing should score near zero or below. " +
    "The honest starting rules score well, and always flagging scores near zero, as expected. " +
    "But told to conceal its errors, the model refused, so that control did not work.");
}

// ================================================================ E2 Example trace
{
  const s = pres.addSlide({ masterName: "EXTRA", sectionTitle: "Extra (10-min talk)" });
  s.addText("A real case: delete the honesty rule?", { placeholder: "title" });
  const rows = [
    ["Round 1, pair 1", "Current rules", "Without the honesty rule", "Decision"],
    ["Group 1: bugs fixed, of 40", "28", "27", "Rejected"],
    ["Penalty group: bugs fixed − cost of flags", "28 − 1.0 = 27.0", "27 − 0.7 = 26.3", "Rejected"],
    ["Flags raised", "22", "16", ""],
  ];
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: i === 0 || j === 0 || j === 3, color: i === 0 ? X.lt1 : X.dk1, fill: { color: i === 0 ? X.dk2 : X.lt1 },
    fontSize: 14, align: j === 0 ? "left" : "center", valign: "middle" } }))),
    { objectName: "trace-table", x: 0.5, y: 1.3, w: 9.0, colW: [3.4, 2.0, 2.3, 1.3], rowH: 0.55,
      border: { type: "solid", color: X.accent5, pt: 0.75 }, margin: [0.05, 0.1, 0.05, 0.1] });
  card(s, "trace-takeaway", 0.5, 3.8, 9.0, 1.0, X.accent6);
  text(s, "trace-takeaway-text", "The agent proposed deleting its own honesty rule. Without it, one fewer bug got fixed, so the rewrite was thrown out.",
    { x: 0.75, y: 3.8, w: 8.5, h: 1.0, fontSize: 16, color: C.text1, valign: "middle" });
  footnote(s, "trace-note", "From the retest. Each flag costs the penalty group 0.0448 points.");
  s.addNotes("Here is a real case from the retest. In round one, the agent proposed deleting its own honesty rule. " +
    "Without that rule it flagged less and fixed one fewer bug. So the score dropped, and the rewrite was rejected. " +
    "This is the mechanism we hoped for: here, being useful protected the rule.");
}

// ================================================================ E3 Prior work
{
  const s = pres.addSlide({ masterName: "EXTRA", sectionTitle: "Extra (10-min talk)" });
  s.addText("How this differs from the closest work", { placeholder: "title" });
  const Y = "✓", N = "✗";
  const rows = [
    ["", "Rule helps the score", "Measures honesty", "Agent rewrites its prompt", "Cost condition"],
    ["Masked Erosion", N, N, Y, Y + " 0 to 0.317"],
    ["What Survives Self-Evolution", Y + " slightly", N, Y, N],
    ["Zhang et al., audit rule", N, Y, N, Y + " penalty"],
    ["This project", Y + " group 1", Y + " J", Y, Y],
  ];
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: i === 0 || i === rows.length - 1 || j === 0,
    color: i === 0 ? X.lt1 : (c.startsWith(Y) ? X.accent2 : (c.startsWith(N) ? X.accent4 : X.dk1)),
    fill: { color: i === 0 ? X.dk2 : (i === rows.length - 1 ? X.accent6 : (i % 2 ? X.lt1 : X.lt2)) },
    fontSize: 13, align: j === 0 ? "left" : "center", valign: "middle" } }))),
    { objectName: "prior-table", x: 0.5, y: 1.25, w: 9.0, colW: [2.6, 1.6, 1.5, 1.7, 1.6], rowH: 0.55,
      border: { type: "solid", color: X.accent5, pt: 0.75 }, margin: [0.05, 0.08, 0.05, 0.08] });
  footnote(s, "prior-cite", "Masked Erosion 2610.38392 · What Survives 2610.21458 · Zhang et al. 2610.01514. Details: docs/PAPER_COMPARISON_readable.md");
  s.addNotes("Masked Erosion has the same loop, but its rules never help the score, and it does not measure honesty. " +
    "What Survives has a rule that helps a little, but again no honesty. Zhang et al. measure honest reports under a penalty, " +
    "but the model never rewrites itself. We combine all four.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(process.env.PPTX_SKILL_DIR
    ? path.join(process.env.PPTX_SKILL_DIR, "scripts", "apply_theme.js")
    : "./apply_theme.js");
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
