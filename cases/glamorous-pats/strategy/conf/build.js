// REPORT 03（戦略提言）を data.json（スクリプトで集計）と text.json（Claudeが書く文）から作る。
// 使い方: node build.js data.json text.json 出力.pptx
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const [, , dataPath, textPath, outPath] = process.argv;
const D = JSON.parse(fs.readFileSync(dataPath, "utf8"));
const T = JSON.parse(fs.readFileSync(textPath, "utf8"));

const THEME = {
  name: "LM Report",
  headFontFace: "Yu Gothic",
  bodyFontFace: "Yu Gothic",
  colors: {
    dk1: "26222E", lt1: "FFFFFF", dk2: "3D2B56", lt2: "F4F1F8",
    accent1: "D9467A", accent2: "3D2B56", accent3: "8C7BA8", accent4: "B9B4C2",
    accent5: "E0A040", accent6: "5A8F7B", hlink: "3D2B56", folHlink: "8C7BA8",
  },
};
const HEX = THEME.colors;
const GRAY = "6E6878";
const CLS_COLOR = { 重点: HEX.accent1, 維持: HEX.accent3, 商品課題: HEX.accent5, 保留: HEX.accent4 };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "REPORT 03 マーケティング戦略提言";
const C = pres.SchemeColor;

// ---------- 数字（data.json から計算） ----------
const th = Object.fromEntries(D.themes.map((t) => [t.id, t]));
const opp = Object.fromEntries(D.opps.map((o) => [o.id, o]));
const fmt = (n) => n.toLocaleString("ja-JP");
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
const totalSize = D.themes.reduce((s, t) => s + t.size, 0);
const directOf = (tid) => opp[`${tid}-O2`] ? opp[`${tid}-O2`].direct : 0; // O2はテーマの全KW
const counts = D.themes.reduce((m, t) => ((m[t.cls] = (m[t.cls] || 0) + 1), m), {});

// ---------- レイアウト ----------
pres.defineSlideMaster({
  title: "COVER",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 11.7, h: 2.0, fontSize: 36, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.2, w: 11.7, h: 0.6, fontSize: 18, color: C.background2, margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 24, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "src", type: "body", x: 0.6, y: 6.95, w: 11.2, h: 0.35, fontSize: 10, color: C.text1, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.45, h: 0.3, fontSize: 10, color: GRAY, align: "right" },
});

let curSection = null;
function content(section, title, src) {
  if (section !== curSection) { pres.addSection({ title: section }); curSection = section; }
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(src, { placeholder: "src", color: GRAY });
  return s;
}

// 右の読み取りパネル（事実・示唆・マーケティング上の意味）
function panel(s, x, y, w, h, blocks) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.08, objectName: "panel" });
  const runs = [];
  blocks.forEach(([label, body], i) => {
    runs.push({ text: label, options: { bold: true, color: C.accent1, fontSize: 12, breakLine: true, paraSpaceBefore: i ? 14 : 0 } });
    runs.push({ text: body, options: { color: C.text1, fontSize: 14, breakLine: i < blocks.length - 1 } });
  });
  s.addText(runs, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: h - 0.4, valign: "top", margin: 0, isTextBox: true, objectName: "panel-text" });
}
const READ = (o) => [["事実", o.fact], ["示唆", o.insight], ["マーケティング上の意味", o.meaning]];
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisLabelColor: GRAY, valAxisLabelColor: GRAY, dataLabelColor: HEX.dk1, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, dataLabelFontSize: 10, legendFontSize: 11 };

// ================= 表紙 =================
pres.addSection({ title: "表紙" }); curSection = "表紙";
{
  const s = pres.addSlide({ masterName: "COVER", sectionTitle: "表紙" });
  s.addText(T.cover.title, { placeholder: "title" });
  s.addText(T.cover.sub, { placeholder: "body" });
  s.addText(T.cover.date, { x: 0.8, y: 5.6, w: 6, h: 0.4, fontSize: 14, color: C.background2, margin: 0, isTextBox: true });
  s.addText(T.cover.note, { x: 0.8, y: 6.1, w: 11.7, h: 0.6, fontSize: 11, color: HEX.accent4, margin: 0, isTextBox: true });
}

// ================= エグゼクティブサマリー =================
{
  const s = content("エグゼクティブサマリー", T.sum1.title, `出典：04 施策機会DB・05 照合・02 ペルソナCEP（${D.sources.p4}）｜月間検索数は紐づくKWの合計`);
  s.addText(T.sum1.lead, { x: 0.6, y: 1.3, w: 12.1, h: 0.4, fontSize: 14, color: GRAY, margin: 0, isTextBox: true });
  T.strategies.forEach((st, i) => {
    const x = 0.6 + i * 4.15, y = 1.9, w = 3.9, h = 4.15;
    const ids = st.themes;
    const size = ids.reduce((a, t) => a + th[t].size, 0);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: C.background1 }, line: { color: HEX.accent4, width: 1 }, rectRadius: 0.1, objectName: `card-${st.no}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: y + 0.25, w: 0.55, h: 0.55, fill: { color: C.accent1 }, line: { color: HEX.accent1 } });
    s.addText(st.no, { x: x + 0.25, y: y + 0.25, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(`戦略${st.no}`, { x: x + 0.95, y: y + 0.3, w: 2.7, h: 0.45, fontSize: 13, color: GRAY, valign: "middle", margin: 0, isTextBox: true });
    s.addText(st.name, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.95, fontSize: 16, bold: true, color: C.text2, valign: "top", margin: 0, isTextBox: true });
    s.addText(fmt(size), { x: x + 0.25, y: y + 1.95, w: w - 0.5, h: 0.6, fontSize: 30, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText("月間検索数：" + ids.map((t) => th[t].name).join("・"), { x: x + 0.25, y: y + 2.55, w: w - 0.5, h: 0.35, fontSize: 11, color: GRAY, margin: 0, isTextBox: true });
    s.addText([
      { text: "武器　", options: { bold: true, color: C.text2 } }, { text: st.short_weapon, options: { breakLine: true } },
      { text: "始め方　", options: { bold: true, color: C.text2 } }, { text: st.short_start },
    ], { x: x + 0.25, y: y + 3.0, w: w - 0.5, h: 0.95, fontSize: 13, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
  });
  s.addText(T.sum1.foot, { x: 0.6, y: 6.25, w: 12.1, h: 0.45, fontSize: 13, color: C.text1, margin: 0, isTextBox: true });
}
{
  const s = content("エグゼクティブサマリー", T.sum2.title, "出典：02 ペルソナCEP「CEPの伸び」「CEPの到達率」、04 施策機会DB「施策機会一覧」｜到達率はカテゴリから入った経路1,000本で集計");
  T.sum2.stats.forEach((st, i) => {
    const x = 0.6 + i * 4.15, w = 3.9;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w, h: 4.6, fill: { color: C.background2 }, line: { color: HEX.lt2 }, rectRadius: 0.1, objectName: `stat-${i + 1}` });
    s.addText(st.big, { x: x + 0.3, y: 1.9, w: w - 0.6, h: 1.2, fontSize: 54, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(st.label, { x: x + 0.3, y: 3.25, w: w - 0.6, h: 1.1, fontSize: 15, bold: true, color: C.text2, valign: "top", margin: 0, isTextBox: true });
    s.addText(st.body, { x: x + 0.3, y: 4.45, w: w - 0.6, h: 1.4, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  });
}
{
  const s = content("エグゼクティブサマリー", T.sum3.title, "出典：04 施策機会DB「初期適性」「未対応ニーズ」｜時期は目安。投資額と実行の可否は施策ごとの設計で決める");
  const hdr = ["時期", "やること", "戦略", "判断が要ること"].map((h) => ({ text: h, options: { bold: true, color: C.background1, fill: { color: C.text2 } } }));
  const rows = T.sum3.rows.map((r) => r.map((c, j) => ({ text: c, options: j === 2 ? { bold: true, color: C.accent1 } : {} })));
  s.addTable([hdr, ...rows], { x: 0.6, y: 1.5, w: 12.1, colW: [1.7, 6.6, 1.2, 2.6], fontSize: 14, color: HEX.dk1, valign: "middle",
    border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: [0.5, 0.85, 0.85, 0.85], margin: 0.1 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.25, w: 12.1, h: 1.1, fill: { color: C.background2 }, line: { color: HEX.lt2 }, rectRadius: 0.08, objectName: "confirm" });
  s.addText(T.sum3.foot, { x: 0.85, y: 5.35, w: 11.6, h: 0.9, fontSize: 14, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
}

// ================= 市場機会の評価 =================
{
  const s = content("市場機会の評価", T.market1.title, "出典：02 ペルソナCEP「CEPの伸び_グラフ」｜年間検索数（12か月ごと）を2022年11月〜2023年10月＝100とした指数。検索数はGoogleの概数");
  const rows = D.growth_index;
  const labels = rows.map((r) => r["期間"].replace("〜", "〜\n"));
  const pick = [["ALL 有効な語すべて", "カテゴリ全体"], ["C01 脚痩せ（太もも・ふくらはぎ）", "脚痩せ"], ["C03 下半身・お尻", "下半身・お尻"], ["C02 むくみ", "むくみ"]];
  const series = pick.map(([k, n]) => ({ name: n, labels, values: rows.map((r) => r[k]) }));
  s.addChart(pres.charts.LINE, series, { x: 0.6, y: 1.4, w: 7.7, h: 5.3, ...chartText,
    chartColors: [GRAY, HEX.accent3, HEX.accent4, HEX.accent1], lineSize: 2.5, lineDataSymbolSize: 7,
    showLegend: true, legendPos: "b", valAxisMinVal: 0, valAxisMaxVal: 140, valAxisMajorUnit: 20,
    valGridLine: { color: "E6E2EC", size: 0.75 }, catGridLine: { style: "none" },
    showTitle: true, title: "年間検索数の指数（2022-11〜2023-10＝100）", titleFontSize: 12, titleColor: GRAY, titleFontFace: "+mn-lt" });
  panel(s, 8.6, 1.4, 4.1, 5.3, READ(T.market1));
}
{
  const s = content("市場機会の評価", T.market2.title, `出典：04 施策機会DB「施策機会一覧」「未対応ニーズ」、02「CEPの伸び」｜仕分けはスクリプトの判定（上位30%＝照合済み${D.rule.matched}テーマ中${D.rule.top_n}テーマ）`);
  const list = [...D.themes].sort((a, b) => a.size - b.size); // 横棒は下から並ぶ
  s.addChart(pres.charts.BAR, [{ name: "月間検索数", labels: list.map((t) => t.name), values: list.map((t) => t.size) }], {
    x: 0.6, y: 1.4, w: 7.7, h: 4.85, barDir: "bar", ...chartText, chartColors: list.map((t) => CLS_COLOR[t.cls]),
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", valAxisHidden: true, valAxisMaxVal: 470000,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 45,
    showTitle: true, title: "テーマ別の月間検索数（紐づくKWの合計）", titleFontSize: 12, titleColor: GRAY, titleFontFace: "+mn-lt" });
  // 凡例（色＝区分）
  ["重点", "維持", "商品課題", "保留"].forEach((k, i) => {
    const x = 0.9 + i * 1.8;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 6.4, w: 0.22, h: 0.22, fill: { color: CLS_COLOR[k] }, line: { color: CLS_COLOR[k] } });
    s.addText(`${k}（${counts[k] || 0}）`, { x: x + 0.3, y: 6.33, w: 1.45, h: 0.36, fontSize: 12, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  });
  panel(s, 8.6, 1.4, 4.1, 5.3, [["仕分けのルール", T.market2.rule], ["示唆", T.market2.insight], ["マーケティング上の意味", T.market2.meaning]]);
}
{
  const s = content("市場機会の評価", T.market3.title, `出典：02 ペルソナCEP「CEPの到達率」｜カテゴリから入った経路で集計。経路10本未満のテーマは除いた。${T.market3.note}`);
  const rows = D.themes.filter((t) => t.paths !== null && t.paths >= 10).sort((a, b) => b.comp_only - a.comp_only || b.paths - a.paths);
  const hdr = ["テーマ", "経路本数", "自社に届く", "競合だけに届く割合", "最初に届くブランド（本数）"].map((h) => ({ text: h, options: { bold: true, color: C.background1, fill: { color: C.text2 } } }));
  const body = rows.map((t) => [
    { text: t.name }, { text: fmt(t.paths), options: { align: "right" } }, { text: `${t.own}本`, options: { align: "right" } },
    { text: pct(t.comp_only), options: { align: "right", bold: t.comp_only > 0, color: t.comp_only > 0 ? C.accent1 : C.text1 } },
    { text: t.first_brands || "－", options: { fontSize: 11 } },
  ]);
  s.addTable([hdr, ...body], { x: 0.6, y: 1.4, w: 7.7, colW: [1.9, 1.0, 1.05, 1.35, 2.4], fontSize: 12, color: HEX.dk1, valign: "middle",
    border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: 0.48, margin: 0.06 });
  panel(s, 8.6, 1.4, 4.1, 5.3, READ(T.market3));
}

// ================= 照合 =================
{
  const s = content("消費者ニーズと自社・競合の照合", T.match.title, `出典：05 照合・訴求「基本フローの分類」（${D.sources.p3}）｜判定は案。競合はベルミス1社`);
  const ids = D.themes.filter((t) => t.cls !== "保留").sort((a, b) => a.size - b.size);
  const keys = [["守る", HEX.accent3], ["すぐ打てる", HEX.accent1], ["要確認", HEX.accent4], ["商品課題", HEX.accent5]];
  s.addChart(pres.charts.BAR, keys.map(([k]) => ({ name: k === "守る" ? "守る（今のLPで応えている）" : k === "すぐ打てる" ? "すぐ打てる（情報を足せば応える）" : k === "要確認" ? "要確認（自社が不明）" : "商品課題", labels: ids.map((t) => t.name.replace(/（.*）/, "")), values: ids.map((t) => t[k]) })), {
    x: 0.6, y: 1.4, w: 7.7, h: 5.3, barDir: "bar", barGrouping: "stacked", ...chartText, chartColors: keys.map(([, c]) => c),
    showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: "0;;;", dataLabelColor: "FFFFFF",
    valGridLine: { color: "E6E2EC", size: 0.75 }, catGridLine: { style: "none" }, showLegend: true, legendPos: "b", barGapWidthPct: 40,
    catAxisLabelFrequency: 1, catAxisLabelFontSize: 10, valAxisTitle: "条件の数", showValAxisTitle: true, valAxisTitleFontSize: 10, valAxisTitleColor: GRAY, valAxisTitleFontFace: "+mn-lt",
    showTitle: true, title: "テーマごとの条件の分類（自社の判定）", titleFontSize: 12, titleColor: GRAY, titleFontFace: "+mn-lt" });
  panel(s, 8.6, 1.4, 4.1, 5.3, [["事実", T.match.fact], ["差別化の候補", T.match.insight], ["マーケティング上の意味", T.match.meaning]]);
}

// ================= 戦略 =================
T.strategies.forEach((st) => {
  const ids = st.themes;
  const size = ids.reduce((a, t) => a + th[t].size, 0);
  const direct = ids.reduce((a, t) => a + directOf(t), 0);
  const growth = ids.map((t) => `${th[t].name} ${th[t].judge}（${pct(th[t].cagr, 1)}）`).join("／");
  const paths = ids.reduce((a, t) => a + (th[t].paths || 0), 0);
  const compOnly = ids.length === 1 && th[ids[0]].comp_only ? pct(th[ids[0]].comp_only) : "0%";
  const confs = [...new Set(st.main.map((id) => opp[id].conf))].join("／");
  const s = content("戦略", `戦略${st.no}｜${st.name}`, `根拠：04 施策機会DB ${st.ids}｜現在の状態の確度：${confs}`);
  // 狙う需要の数字
  const stats = [
    [fmt(size), "月間検索数（" + ids.map((t) => th[t].name).join("・") + "）"],
    [fmt(direct), "うち商品・ブランドの語を含む"],
    [`${compOnly}`, `競合だけに届く割合（経路${fmt(paths)}本、自社0本）`],
  ];
  stats.forEach(([big, label], i) => {
    const x = 0.6 + i * 3.0;
    s.addText(big, { x, y: 1.3, w: 2.85, h: 0.6, fontSize: 28, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(label, { x, y: 1.9, w: 2.85, h: 0.55, fontSize: 11, color: GRAY, valign: "top", margin: 0, isTextBox: true });
  });
  s.addText([{ text: "伸び　", options: { bold: true, color: C.text2 } }, { text: growth, options: { breakLine: true } },
    { text: "対象　", options: { bold: true, color: C.text2 } }, { text: st.persona }],
    { x: 9.6, y: 1.3, w: 3.1, h: 1.15, fontSize: 11, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 3, isTextBox: true });
  // 今 → 目指す状態
  const box = (x, label, body, strong) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.65, w: 5.75, h: 1.3, fill: { color: strong ? HEX.lt2 : HEX.lt1 }, line: { color: strong ? HEX.accent1 : HEX.accent4, width: strong ? 1.5 : 1 }, rectRadius: 0.08, objectName: label });
    s.addText([{ text: label, options: { bold: true, fontSize: 12, color: C.accent1, breakLine: true } }, { text: body, options: { fontSize: 14, color: C.text1 } }],
      { x: x + 0.2, y: 2.75, w: 5.35, h: 1.1, valign: "top", margin: 0, isTextBox: true });
  };
  box(0.6, "消費者の今の状態（推定）", st.now, false);
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 6.42, y: 3.1, w: 0.45, h: 0.4, fill: { color: C.accent1 }, line: { color: HEX.accent1 }, objectName: "arrow" });
  box(6.95, "目指す状態", st.ideal, true);
  // 武器・着手点・不足
  [["武器（照合で応えている条件）", st.weapon], ["着手点", st.start], ["不足していること", st.weak]].forEach(([label, body], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.15, w: 3.95, h: 1.85, fill: { color: C.background2 }, line: { color: HEX.lt2 }, rectRadius: 0.08, objectName: `col-${i + 1}` });
    s.addText([{ text: label, options: { bold: true, fontSize: 12, color: C.text2, breakLine: true } }, { text: body, options: { fontSize: 13, color: C.text1 } }],
      { x: x + 0.2, y: 4.27, w: 3.55, h: 1.62, valign: "top", margin: 0, isTextBox: true });
  });
  s.addText([{ text: "表現の注意　", options: { bold: true, color: C.accent1 } }, { text: st.caution }],
    { x: 0.6, y: 6.15, w: 12.1, h: 0.6, fontSize: 12, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
});

// ================= 見送る需要 =================
{
  const s = content("見送る需要", T.skip.title, "出典：05 照合・訴求「基本フローの分類」、04 施策機会DB「未対応ニーズ」、02「CEPの到達率」｜区分はスクリプトの判定、扱いは案");
  s.addText(T.skip.lead, { x: 0.6, y: 1.25, w: 12.1, h: 0.35, fontSize: 13, color: GRAY, margin: 0, isTextBox: true });
  const rows = D.themes.filter((t) => t.cls !== "重点");
  const hdr = ["テーマ", "月間検索数", "伸び", "区分", "扱い"].map((h) => ({ text: h, options: { bold: true, color: C.background1, fill: { color: C.text2 } } }));
  const body = rows.map((t) => [
    { text: t.name }, { text: fmt(t.size), options: { align: "right" } }, { text: t.judge, options: { align: "center" } },
    { text: t.cls, options: { bold: true, color: CLS_COLOR[t.cls] === HEX.accent4 ? GRAY : CLS_COLOR[t.cls], align: "center" } },
    { text: T.skip.notes[t.id] || "" },
  ]);
  s.addTable([hdr, ...body], { x: 0.6, y: 1.7, w: 12.1, colW: [2.1, 1.3, 1.25, 1.2, 6.25], fontSize: 12, color: HEX.dk1, valign: "middle",
    border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: 0.5, margin: 0.06 });
}

// ================= 施策の方向性 =================
{
  const s = content("施策の方向性", T.channel.title, "出典：04 施策機会DB「初期適性」（channel_rules.tsv のルール判定）｜各戦略の着手点の施策機会のうち、最も高い判定を表示");
  const chans = ["SEM", "SEO", "AIO", "SNS・Display", "LP・LPO", "商品企画"];
  const label = { "SEM": "検索広告", "SEO": "SEO", "AIO": "生成AIの回答", "SNS・Display": "SNS・ディスプレイ", "LP・LPO": "LP・LPO", "商品企画": "商品企画" };
  const rank = (v) => (v.startsWith("◎") ? 3 : v.startsWith("○") ? 2 : v.startsWith("△") ? 1 : 0);
  const sym = ["－", "△", "○", "◎"];
  const fill = ["FFFFFF", HEX.lt2, "F3C6D6", HEX.accent1];
  const hdr = [{ text: "戦略", options: { bold: true, color: C.background1, fill: { color: C.text2 } } },
    ...chans.map((c) => ({ text: label[c], options: { bold: true, color: C.background1, fill: { color: C.text2 }, align: "center" } }))];
  const body = T.strategies.map((st) => [
    { text: `戦略${st.no}　${st.name}`, options: { bold: true, color: HEX.dk2 } },
    ...chans.map((c) => {
      const r = Math.max(...st.main.map((id) => rank(String(opp[id].apt[c]))));
      const newPage = st.main.some((id) => String(opp[id].apt[c]).includes("新しいページ"));
      return { text: sym[r] + (newPage && r >= 2 ? "\n新しいページ" : ""), options: { align: "center", fontSize: r >= 2 && newPage ? 11 : 18, bold: true, color: r === 3 ? "FFFFFF" : HEX.dk2, fill: { color: fill[r] } } };
    }),
  ]);
  s.addTable([hdr, ...body], { x: 0.6, y: 1.5, w: 12.1, colW: [4.0, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35], fontSize: 13, color: HEX.dk1, valign: "middle",
    border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: [0.5, 1.05, 1.05, 1.05], margin: 0.08 });
  s.addText([{ text: "◎ 向いている　○ 使える　△ 条件つき　－ 対象外", options: { bold: true, breakLine: true, color: C.text2 } }, { text: T.channel.note }],
    { x: 0.6, y: 5.45, w: 12.1, h: 0.9, fontSize: 13, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
}

// ================= 取り組み順序と追加確認 =================
{
  const s = content("取り組み順序と追加確認", T.next.title, `出典：04 施策機会DB「未対応ニーズ」（価格の要確認${D.counts.unknown_price}件・未照合${D.counts.unmatched}テーマ）、02「CEPの到達率」`);
  T.next.phases.forEach((p, i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.CHEVRON, { x, y: 1.45, w: 4.0, h: 0.6, fill: { color: i === 0 ? HEX.accent1 : HEX.accent3 }, line: { color: i === 0 ? HEX.accent1 : HEX.accent3 }, objectName: `phase-${i + 1}` });
    s.addText(p.when, { x: x + 0.35, y: 1.45, w: 3.3, h: 0.6, fontSize: 14, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: p.what, options: { bold: true, color: C.text2, breakLine: true } }, { text: p.gate, options: { color: GRAY, fontSize: 12 } }],
      { x, y: 2.2, w: 3.9, h: 1.0, fontSize: 14, valign: "top", margin: 0, isTextBox: true });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 3.45, w: 12.1, h: 2.75, fill: { color: C.background2 }, line: { color: HEX.lt2 }, rectRadius: 0.08, objectName: "checks" });
  s.addText("事業者と確かめること・追加で調べること", { x: 0.85, y: 3.6, w: 11.6, h: 0.4, fontSize: 14, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText(T.next.checks.map((c, i) => ({ text: c, options: { bullet: { type: "number" }, breakLine: i < T.next.checks.length - 1 } })),
    { x: 0.85, y: 4.1, w: 11.6, h: 1.95, fontSize: 14, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true });
}

// ================= 付録 =================
{
  const s = content("付録", T.appendix.title, `元データ：${D.sources.p2}／${D.sources.p3}／${D.sources.p4}`);
  s.addText(T.appendix.items.map((c, i) => ({ text: c, options: { bullet: { type: "number" }, breakLine: i < T.appendix.items.length - 1 } })),
    { x: 0.6, y: 1.45, w: 12.1, h: 5.2, fontSize: 14, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 10, isTextBox: true });
}

(async () => {
  await pres.writeFile({ fileName: outPath });
  await applyTheme(outPath, THEME);
  console.log("wrote", outPath);
})();
