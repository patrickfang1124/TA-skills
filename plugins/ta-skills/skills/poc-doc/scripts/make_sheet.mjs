// Run a working copy with the Spreadsheets runtime, as described in sheet-format.md.
import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

// The same palette and font fallback as design-doc/assets/tdd-template.html.
const coconut = "#FFFFFF", licorice = "#11110D", fern = "#203524";
const matcha = "#D1F470", sesame = "#F5F5F2", pineapple = "#FEEB7E";
const font = "Helvetica Neue";
const results = ["Passed", "Failed", "Not run"];
const states = ["Open", "Blocked", "Resolved"];
const sections = [
  ["overview", "Overview", ["Proof of concept", "Scope and decision"], [210, 680]],
  ["journey", "Customer journey", ["Step", "Who", "What happens", "Outcome"], [90, 165, 310, 335]],
  ["configuration", "Configuration", ["Item", "Type", "Behavior and conditions", "Source"], [195, 160, 370, 210]],
  ["tests", "Tests", ["Requirement", "Case", "Expected", "Observed", "Evidence", "Result"], [125, 165, 235, 240, 150, 125]],
  ["decisions", "Decisions", ["Check or decision", "Owner", "Status", "Next step or resolution"], [215, 210, 135, 360]],
  ["rollback", "Rollback", ["Step", "Item", "How to undo it", "How to verify"], [90, 185, 345, 315]],
];

function validate(data) {
  const keys = new Set(["title", ...sections.map(([key]) => key)]);
  for (const key of Object.keys(data)) {
    if (!keys.has(key)) throw Error("Unexpected section " + key);
  }
  function checkText(value, location) {
    if (typeof value !== "string" || !value.trim() || value.length > 500 ||
        /^\s*[=+@]|[\u0000-\u001f]|\{\{.*?\}\}|<\/?[a-z][^>]*>|!\[|\]\(|file:\/\//i.test(value)) {
      throw Error(location + " needs plain text. Remove formulas, markup, placeholders and local links.");
    }
  }
  checkText(data.title, "Title");
  if (data.title.length > 60) throw Error("Shorten the title to 60 characters or less.");
  for (const [key, name, headers] of sections) {
    const rows = data[key];
    if (!Array.isArray(rows) || !rows.length) throw Error("Missing rows in " + name);
    rows.forEach((row, i) => {
      const where = name + " row " + (i + 1);
      if (!Array.isArray(row) || row.length !== headers.length) {
        throw Error(where + " needs " + headers.length + " cells.");
      }
      row.forEach((cell, j) => checkText(cell, where + " " + headers[j]));
      if (key === "tests") {
        if (!results.includes(row[5])) throw Error(where + " needs one of " + results.join(", "));
        if (row[5] !== "Not run" && row.slice(3, 5).some(s => /^(not run|unknown|none|pending|no evidence.*|n\/a|-)$/i.test(s.trim()))) {
          throw Error(where + " needs an observation and evidence for a completed run.");
        }
      }
      if (key === "decisions" && !states.includes(row[2])) throw Error(where + " needs one of " + states.join(", "));
    });
  }
}

function lines(text, width) {
  // Leave space for wrapping in both the export and the native Google Sheet.
  const limit = Math.max(6, Math.floor((width - 22) / 8));
  let used = 0, count = 1;
  for (const word of text.split(/\s+/)) {
    const size = word.replace(/[^\x00-\xff]/g, "xx").length;
    if (used && used + size > limit) { count++; used = 0; }
    count += Math.floor((size - 1) / limit);
    used += (size - 1) % limit + 2;
  }
  return count;
}

function heading(range, accent = false) {
  range.format.fill = accent ? matcha : fern;
  range.format.font = { name: font, bold: true, size: 10, color: accent ? licorice : coconut };
  range.format.horizontalAlignment = "center";
  range.format.rowHeight = 28;
}

function addSection(sheet, title, rows, headers, widths) {
  const span = (row) => sheet.getRangeByIndexes(row - 1, 1, 1, widths.length);
  sheet.showGridLines = false;
  sheet.getRange("A1").format.columnWidth = 2;
  widths.forEach((w, j) => { sheet.getCell(0, j + 1).format.columnWidthPx = w; });
  const area = sheet.getRangeByIndexes(1, 1, rows.length + 4, widths.length);
  area.format.font = { name: font, size: 10, color: licorice };
  area.format.verticalAlignment = "center";
  area.format.fill = coconut;
  sheet.getRange("B2").values = [[title]];
  span(2).format.font = { name: font, bold: true, size: 14, color: fern };
  span(2).format.rowHeight = 30;
  span(2).format.borders = { bottom: { style: "thin", color: matcha } };
  sheet.getRange("B3").values = [[sheet.name]];
  sheet.getCell(2, widths.length).values = [["Zendesk"]];
  sheet.getCell(2, widths.length).format.horizontalAlignment = "right";
  span(3).format.font = { name: font, size: 10, color: fern, bold: true };
  span(3).format.rowHeight = 20;
  span(4).format.rowHeight = 8;
  span(5).values = [headers];
  heading(span(5));
  rows.forEach((row, i) => {
    const range = span(i + 6);
    range.values = [row];
    range.format.wrapText = true;
    if (i % 2) range.format.fill = sesame;
    sheet.getCell(i + 5, 1).format.font.bold = true;
    const height = Math.max(...row.map((cell, j) => lines(cell, widths[j])));
    if (height > 20) throw Error(sheet.name + " row " + (i + 6) + " is too tall. Split it into shorter rows.");
    range.format.rowHeight = Math.max(30, 15 * height + 10);
  });
  if (rows.length > 10) sheet.freezePanes.freezeRows(5);
}

function addChoices(sheet, column, length, choices) {
  const range = sheet.getRange(column + "6:" + column + (5 + length));
  range.dataValidation = { rule: { type: "list", values: choices } };
  range.format.horizontalAlignment = "center";
  range.conditionalFormats.addCustom('=' + column + '6="' + choices[1] + '"', {
    fill: pineapple, font: { bold: true, color: licorice },
  });
}

function addSummary(sheet, data) {
  const start = 7 + data.overview.length;
  const summary = sheet.getRangeByIndexes(start - 1, 1, 5, 2);
  summary.format.font = { name: font, size: 10, color: licorice };
  summary.format.verticalAlignment = "center";
  summary.format.rowHeight = 23;
  const band = summary.getRow(0);
  band.values = [["Count", "Review"]];
  heading(band, true);
  const tests = "Tests!C6:C" + (data.tests.length + 5);
  const outcomes = "Tests!G6:G" + (data.tests.length + 5);
  const items = "Decisions!B6:B" + (data.decisions.length + 5);
  const statuses = "Decisions!D6:D" + (data.decisions.length + 5);
  // A cleared result still needs review. A cleared case name removes the record.
  const metrics = [
    ["Cases passed", '=COUNTIFS(' + tests + ',"<>",' + outcomes + ',"Passed")'],
    ["Cases failed", '=COUNTIFS(' + tests + ',"<>",' + outcomes + ',"Failed")'],
    ["Cases awaiting a result", '=COUNTA(' + tests + ')-SUM(B' + (start + 1) + ':B' + (start + 2) + ')'],
    ["Unresolved decisions", '=COUNTA(' + items + ')-COUNTIFS(' + items + ',"<>",' + statuses + ',"Resolved")'],
  ];
  metrics.forEach(([label, formula], i) => {
    const row = summary.getRow(i + 1);
    row.getCell(0, 0).formulas = [[formula]];
    row.getCell(0, 0).setNumberFormat("#,##0");
    row.getCell(0, 0).format.font.bold = true;
    row.getCell(0, 1).values = [[label]];
    if (i % 2) row.format.fill = sesame;
  });
  return start;
}

async function build(input, output) {
  if (!input || !output?.endsWith(".xlsx")) throw Error("Usage: node make_sheet.mjs input.json output.xlsx");
  const data = JSON.parse(await fs.readFile(input, "utf8"));
  validate(data);
  const workbook = Workbook.create({ defaultFont: font });
  for (const [key, name, headers, widths] of sections) {
    addSection(workbook.worksheets.add(name), data.title, data[key], headers, widths);
  }
  addChoices(workbook.worksheets.getItem("Tests"), "G", data.tests.length, results);
  addChoices(workbook.worksheets.getItem("Decisions"), "D", data.decisions.length, states);
  const start = addSummary(workbook.worksheets.getItem("Overview"), data);
  workbook.recalculate();
  const file = await SpreadsheetFile.exportXlsx(workbook);
  // Verify the exact bytes before writing a new file. Never replace a TA's edits.
  const saved = await SpreadsheetFile.importXlsx(file.data);
  for (const [key, name, headers] of sections) {
    const sheet = saved.worksheets.getItem(name);
    const cells = sheet.getRangeByIndexes(4, 1, data[key].length + 1, headers.length);
    if (sheet.getRange("B2").values[0][0] !== data.title ||
        JSON.stringify(cells.values) !== JSON.stringify([headers, ...data[key]])) {
      throw Error("Export changed the contents of " + name);
    }
  }
  const counts = saved.worksheets.getItem("Overview").getRangeByIndexes(start, 1, 4, 1);
  const expected = results.map(result => data.tests.filter(row => row[5] === result).length);
  expected.push(data.decisions.filter(row => row[2] !== "Resolved").length);
  if (counts.formulas.flat().some(f => !f) || expected.some((n, i) => n !== counts.values[i][0])) {
    throw Error("Exported review counts disagree with the source rows.");
  }
  await fs.writeFile(output, file.data, { flag: "wx" });
  console.log("Verified six tabs and four review counts. Run the customer check before import.");
}

build(...process.argv.slice(2)).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
