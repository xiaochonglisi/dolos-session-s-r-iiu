import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/HRH/Desktop/实验/研究项目/数据集/Dolos/DOLOS/Dolos.xlsx";
const outDir = "C:/Users/HRH/Documents/Codex/2026-12-17/dolos-session-session-s-r-iiu/work/dolos_previews";

const input = await FileBlob.load(source);
const workbook = await SpreadsheetFile.importXlsx(input);
const overview = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 18000,
  tableMaxRows: 10,
  tableMaxCols: 20,
  tableMaxCellChars: 140,
});
console.log(overview.ndjson);

await fs.mkdir(outDir, { recursive: true });
for (let i = 0; i < workbook.worksheets.items.length; i += 1) {
  const sheet = workbook.worksheets.getItemAt(i);
  const used = sheet.getUsedRange(true);
  console.log(JSON.stringify({ sheet: sheet.name, usedRange: used?.address ?? null }));
  const preview = await workbook.render({ sheetName: sheet.name, autoCrop: "all", scale: 1, format: "png" });
  const safeName = sheet.name.replace(/[\\/:*?"<>|]/g, "_");
  await fs.writeFile(`${outDir}/${String(i + 1).padStart(2, "0")}_${safeName}.png`, new Uint8Array(await preview.arrayBuffer()));
}
