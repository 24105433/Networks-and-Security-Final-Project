// Lays out report.json (from plans/src/report_build.py) as a USC-format Word file.
// A4, Times New Roman 12, 1.5 spacing, 1-inch margins, justified body, template heading colors.
// Run: node report_docx.js   ->  <GROUP>_Proposed_Structured_Cabling_Plan.docx (template file name; set GROUP below)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, BorderStyle,
  ShadingType, AlignmentType, HeadingLevel, TableOfContents, SequentialIdentifier, Footer, PageNumber,
  LevelFormat, VerticalAlign, TableLayoutType,
} = require("docx");

const blocks = JSON.parse(fs.readFileSync(path.join(__dirname, "report.json"), "utf8"));
const GROUP = "Group1";   // template file name: <GroupName>_Proposed_Structured_Cabling_Plan
const OUT = path.join(__dirname, `${GROUP}_Proposed_Structured_Cabling_Plan.docx`);
const FONT = "Times New Roman";
const TEXT_W = 11906 - 2 * 1440; // A4 width minus margins (DXA)
const H1C = "365F91", H2C = "4F81BD";

function pngSize(file) {
  const b = fs.readFileSync(file);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
const run = (text, o = {}) => new TextRun({ text, font: FONT, ...o });

function caption(kind, text) {
  return new Paragraph({
    style: "Caption", keepNext: kind === "Table", alignment: kind === "Figure" ? AlignmentType.CENTER : AlignmentType.LEFT,
    children: [run(`${kind} `, { bold: true }), new SequentialIdentifier(kind), run(`. ${text}`, { bold: true })],
  });
}

function table(b) {
  const total = b.widths.reduce((a, c) => a + c, 0);
  const widths = b.widths.map((w) => Math.round((w * TEXT_W) / Math.max(total, TEXT_W)));
  const size = (b.font || 10) * 2;
  const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const cell = (text, i, header, bold) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: header ? { type: ShadingType.CLEAR, color: "auto", fill: "DCE6F1" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({
      spacing: { line: 240, before: 0, after: 0 },
      alignment: !header && b.right.includes(i) ? AlignmentType.RIGHT : AlignmentType.LEFT,
      children: [run(text, { size, bold: header || bold })],
    })],
  });
  const rows = [new TableRow({ tableHeader: true, cantSplit: true, children: b.cols.map((c, i) => cell(c, i, true, false)) })];
  b.rows.forEach((r, k) => {
    const bold = b.bold_last && k === b.rows.length - 1;
    rows.push(new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false, bold)) }));
  });
  return [caption("Table", b.caption),
    new Table({ width: { size: widths.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: widths,
      layout: TableLayoutType.FIXED, rows }),
    new Paragraph({ spacing: { before: 0, after: 120 }, children: [] })];
}

function figure(b) {
  const [w, h] = pngSize(b.path);
  const wpx = Math.round(b.width * 96);
  const hpx = Math.round((wpx * h) / w);
  return [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0, line: 240 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(b.path), transformation: { width: wpx, height: hpx } })] }),
  caption("Figure", b.caption)];
}

function figpair(b) {
  // two images side by side in a borderless table, one caption under both
  const cells = b.paths.map((p) => {
    const [w, h] = pngSize(p);
    const wpx = Math.round(b.width * 96), hpx = Math.round((wpx * h) / w);
    return new TableCell({ width: { size: Math.round(TEXT_W / 2), type: WidthType.DXA }, borders: none(),
      children: [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 240, after: 0 },
        children: [new ImageRun({ type: "png", data: fs.readFileSync(p), transformation: { width: wpx, height: hpx } })] })] });
  });
  return [new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W / 2, TEXT_W / 2],
    layout: TableLayoutType.FIXED, rows: [new TableRow({ cantSplit: true, children: cells })] }),
    caption("Figure", b.caption)];
}

function cover(b) {
  const logo = (f) => new TableCell({
    width: { size: 1800, type: WidthType.DXA }, borders: none(), verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width: 96, height: 96 } })] })],
  });
  const mid = new TableCell({
    width: { size: TEXT_W - 3600, type: WidthType.DXA }, borders: none(), verticalAlign: VerticalAlign.CENTER,
    children: b.lines.map((t, i) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 276, after: 0 },
      children: [run(t, { bold: true, size: i === 0 ? 38 : 28 })] })),
  });
  const out = [new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [1800, TEXT_W - 3600, 1800],
    rows: [new TableRow({ children: [logo(b.logos[0]), mid, logo(b.logos[1])] })] })];
  const center = (t, o = {}, sp = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120, ...sp },
    children: [run(t, o)] });
  out.push(center("", {}, { before: 1800 }));
  out.push(center(b.title, { bold: true, size: 40, color: "1F3864" }));
  out.push(center(b.subtitle, { size: 28 }));
  out.push(center(b.sub2, { size: 24, italics: true }, { after: 2400 }));
  b.info.forEach((t) => out.push(center(t, { size: 24 }, { after: 60 })));
  return out;
}

function none() {
  const n = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  return { top: n, bottom: n, left: n, right: n };
}

let listNo = 0;
const front = [], main = [];
let first = true;
for (const b of blocks) {
  if (b.t === "cover") { front.push(...cover(b)); continue; }
  const sink = main;
  switch (b.t) {
    case "toc": case "lof": case "lot": {
      const title = { toc: "TABLE OF CONTENTS", lof: "LIST OF FIGURES", lot: "LIST OF TABLES" }[b.t];
      sink.push(new Paragraph({ style: "FrontTitle", pageBreakBefore: !first, children: [run(title)] }));
      first = false;
      const opts = b.t === "toc" ? { hyperlink: true, headingStyleRange: "1-2" }
        : { hyperlink: true, captionLabelIncludingNumbers: b.t === "lof" ? "Figure" : "Table" };
      sink.push(new TableOfContents(title, opts));
      break;
    }
    case "h1": sink.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [run(b.text)] })); break;
    case "h2": sink.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [run(b.text)] })); break;
    case "p": sink.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, children: [run(b.text)] })); break;
    case "bullets":
      b.items.forEach((t) => sink.push(new Paragraph({ numbering: { reference: "bullets", level: 0 },
        alignment: AlignmentType.JUSTIFIED, spacing: { after: 40 }, children: [run(t)] })));
      break;
    case "numbered":
      listNo += 1;
      b.items.forEach((t) => sink.push(new Paragraph({ numbering: { reference: "numbers", level: 0, instance: listNo },
        alignment: AlignmentType.JUSTIFIED, spacing: { after: 40 }, children: [run(t)] })));
      break;
    case "table": sink.push(...table(b)); break;
    case "figure": sink.push(...figure(b)); break;
    case "figpair": sink.push(...figpair(b)); break;
    case "placeholder":
      sink.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120, line: 240 },
        shading: { type: ShadingType.CLEAR, color: "auto", fill: "F2F2F2" },
        border: { top: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 },
          bottom: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 },
          left: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 },
          right: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 } },
        children: [run(b.text, { italics: true, color: "595959" })] }));
      break;
    case "code":
      b.lines.forEach((l, i) => sink.push(new Paragraph({ spacing: { line: 240, before: 0, after: 0 },
        shading: { type: ShadingType.CLEAR, color: "auto", fill: "F5F5F5" },
        children: [new TextRun({ text: l || " ", font: "Consolas", size: 16 })] })));
      sink.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
      break;
    case "refs":
      // *text* = italic title (APA 7)
      b.items.forEach((t) => sink.push(new Paragraph({ indent: { left: 720, hanging: 720 }, spacing: { after: 120 },
        children: t.split("*").map((part, i) => run(part, { italics: i % 2 === 1 })) })));
      break;
    case "pagebreak": sink.push(new Paragraph({ pageBreakBefore: true, children: [] })); break;
    default: throw new Error("unknown block " + b.t);
  }
}

const page = { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } };
const doc = new Document({
  creator: "Group 1",
  title: "Proposed Structured Cabling Plan: Tulay Contact Solutions, Inc.",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: 24 }, paragraph: { spacing: { line: 360, after: 120 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: H1C },
        paragraph: { spacing: { before: 240, after: 240 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: H2C },
        paragraph: { spacing: { before: 240, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: "Caption", name: "Caption", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20, bold: true, color: H2C },
        paragraph: { spacing: { before: 80, after: 120, line: 240 } } },
      { id: "FrontTitle", name: "Front Title", basedOn: "Normal", next: "Normal",
        run: { font: FONT, size: 28, bold: true, color: H1C },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { after: 240 } } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ] },
  sections: [
    { properties: { page }, children: front },
    { properties: { page: { ...page, pageNumbers: { start: 1 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
      children: main },
  ],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("wrote", OUT, buf.length, "bytes"); });
