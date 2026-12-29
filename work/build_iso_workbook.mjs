export async function buildIsoWorkbook(art, fs, base) {
  const { Workbook, SpreadsheetFile } = art;
  const wb = Workbook.create();

  function colName(n) {
    let result = "";
    while (n) {
      n -= 1;
      result = String.fromCharCode(65 + (n % 26)) + result;
      n = Math.floor(n / 26);
    }
    return result;
  }

  function addTitle(sheet, lastCol, title) {
    sheet.showGridLines = false;
    sheet.getRange("A1:A4").format.columnWidth = 2.83203125;
    sheet.getRange("B2").values = [[title]];
    sheet.getRange("B3").values = [[sheet.name]];
    sheet.getRange(`B2:${lastCol}2`).format.borders = {
      bottom: { style: "thin", color: "#A9BCC9" },
    };
    sheet.getRange("B2").format.font = {
      name: "Helvetica Neue",
      size: 14,
      bold: true,
      color: "#233B50",
    };
    sheet.getRange("B3").format.font = {
      name: "Helvetica Neue",
      size: 10,
      italic: true,
      color: "#666666",
    };
  }

  const checkpoint = JSON.parse(
    await fs.readFile(`${base}/work/iso24617_clip_annotation_checkpoint_v1.json`, "utf8"),
  );
  const summary = wb.worksheets.add("Summary");
  addTitle(summary, "H", "DOLOS ISO 24617-2 clip annotations");
  summary.getRange("B5:C5").values = [["Metric", "Count"]];
  summary.getRange("B6:C13").values = [
    ["Clip anchors", checkpoint.clip_rows],
    ["Functional segments", checkpoint.functional_segments],
    ["Dialogue acts", checkpoint.dialogue_acts],
    ["Dependence links", checkpoint.dependence_links],
    ["High confidence", checkpoint.confidence_counts.high],
    ["Medium confidence", checkpoint.confidence_counts.medium],
    ["Low confidence", checkpoint.confidence_counts.low],
    ["Review queue", checkpoint.review_queue],
  ];
  summary.getRange("E5:H5").values = [["Scope", "Value", "Source", "Notes"]];
  summary.getRange("E6:H10").values = [
    ["Profile", "DOLOS V1.1", "ISO 24617-2:2020", "Automatic baseline; not gold"],
    ["Taxonomy", "DIT++ 5.2", "https://dit.uvt.nl/", "Task functions and selected multidimensional candidates"],
    ["Context", "v10 claim Sessions", "", "Old IIU/S-R not used as labels"],
    ["Truth/lie", "", "", "Not used"],
    ["Full detail", "CSV files", "", "Segments, dialogue acts and links remain separate"],
  ];
  for (const range of ["B5:C5", "E5:H5"]) {
    summary.getRange(range).format = {
      fill: "#233B50",
      font: { name: "Helvetica Neue", size: 10, bold: true, color: "#FFFFFF" },
      horizontalAlignment: "center",
      verticalAlignment: "center",
    };
  }
  summary.getRange("B6:H13").format.font = { name: "Helvetica Neue", size: 10 };
  summary.getRange("B:B").format.columnWidth = 28;
  summary.getRange("C:C").format.columnWidth = 14;
  summary.getRange("E:E").format.columnWidth = 16;
  summary.getRange("F:F").format.columnWidth = 25;
  summary.getRange("G:G").format.columnWidth = 34;
  summary.getRange("H:H").format.columnWidth = 42;
  summary.getRange("E6:H10").format.wrapText = true;

  async function addCsvSheet(name, relativeFile, tableName) {
    const csvText = await fs.readFile(`${base}/${relativeFile}`, "utf8");
    const temp = await Workbook.fromCSV(csvText, { sheetName: name });
    const values = temp.worksheets.getItem(name).getUsedRange().values;
    const rows = values.length;
    const cols = values[0].length;
    const lastCol = colName(cols + 1);
    const sheet = wb.worksheets.add(name);
    addTitle(sheet, lastCol, `DOLOS ISO 24617-2 ${name.toLowerCase()}`);
    for (let start = 0; start < rows; start += 400) {
      const block = values.slice(start, Math.min(start + 400, rows));
      sheet.getRangeByIndexes(4 + start, 1, block.length, cols).values = block;
    }
    sheet.getRangeByIndexes(4, 1, 1, cols).format = {
      fill: "#233B50",
      font: { name: "Helvetica Neue", size: 10, bold: true, color: "#FFFFFF" },
      horizontalAlignment: "center",
      verticalAlignment: "center",
      wrapText: true,
    };
    sheet.getRangeByIndexes(5, 1, rows - 1, cols).format.font = {
      name: "Helvetica Neue",
      size: 10,
    };
    sheet.freezePanes.freezeRows(5);
    sheet.freezePanes.freezeColumns(2);
    const headers = values[0].map(String);
    for (let column = 0; column < cols; column += 1) {
      const width = /text|reason|notes/i.test(headers[column])
        ? 42
        : Math.min(Math.max(headers[column].length + 2, 11), 23);
      sheet.getRangeByIndexes(4, column + 1, rows, 1).format.columnWidth = width;
      if (/text|reason|notes|ids/i.test(headers[column])) {
        sheet.getRangeByIndexes(5, column + 1, rows - 1, 1).format.wrapText = true;
      }
    }
    sheet.tables.add(`B5:${lastCol}${rows + 4}`, true, tableName).style = "TableStyleMedium2";
    return sheet;
  }

  await addCsvSheet(
    "Clip annotations",
    "outputs/DOLOS_ISO_clip_annotations_v1.csv",
    "ClipAnnotations",
  );
  await addCsvSheet("Review queue", "outputs/DOLOS_ISO_review_queue_v1.csv", "ReviewQueue");

  const guide = wb.worksheets.add("Label guide");
  addTitle(guide, "F", "DOLOS ISO 24617-2 label guide");
  guide.getRange("B5:F5").values = [[
    "Dimension",
    "Function",
    "Use",
    "Dependence",
    "Automatic status",
  ]];
  guide.getRange("B6:F18").values = [
    ["Task", "Inform", "Unsolicited information or claim", "", "supported"],
    ["Task", "SetQuestion", "Open-set or WH information request", "", "supported"],
    ["Task", "PropositionalQuestion", "Question about truth of proposition", "", "supported"],
    ["Task", "CheckQuestion", "Propositional question with expected truth", "", "candidate"],
    ["Task", "ChoiceQuestion", "Select from explicit alternatives", "", "supported"],
    ["Task", "Answer", "Information satisfying a question", "functionalDependence", "supported"],
    ["Task", "Confirm", "Positive answer to propositional/check question", "functionalDependence", "supported"],
    ["Task", "Disconfirm", "Negative answer to propositional/check question", "functionalDependence", "supported"],
    ["Task", "Agreement / Disagreement", "Accept or reject another position", "functionalDependence", "candidate"],
    ["Task", "Correction", "Replace believed-wrong information", "functionalDependence", "candidate"],
    ["AutoFeedback", "ExecNegativeAutoFeedback", "Unable to execute a question, e.g. cannot recall", "feedbackDependence", "review"],
    ["TimeManagement", "Stalling", "Needs time to formulate", "", "review"],
    ["OwnCommunicationManagement", "SelfCorrection", "Explicit self-repair", "", "review"],
  ];
  guide.getRange("B5:F5").format = {
    fill: "#233B50",
    font: { name: "Helvetica Neue", size: 10, bold: true, color: "#FFFFFF" },
    horizontalAlignment: "center",
    verticalAlignment: "center",
  };
  guide.getRange("B6:F18").format = {
    font: { name: "Helvetica Neue", size: 10 },
    wrapText: true,
  };
  guide.getRange("B:B").format.columnWidth = 30;
  guide.getRange("C:C").format.columnWidth = 31;
  guide.getRange("D:D").format.columnWidth = 48;
  guide.getRange("E:E").format.columnWidth = 25;
  guide.getRange("F:F").format.columnWidth = 18;

  wb.recalculate();
  const output = await SpreadsheetFile.exportXlsx(wb);
  const outputPath = `${base}/outputs/DOLOS_ISO24617_clip_annotations_v1.xlsx`;
  await output.save(outputPath);
  return { workbook: wb, outputPath };
}
