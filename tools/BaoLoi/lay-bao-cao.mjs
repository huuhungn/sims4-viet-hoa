// Saves the reports that were not fetched yet to a CSV file for Excel. For the maintainer only, see README.md.
//   node lay-bao-cao.mjs            reads the live database (needs `npx wrangler@4.177.0 login`)
//   node lay-bao-cao.mjs --local    reads the database of `wrangler dev`
import { execSync } from 'node:child_process';
import { mkdirSync, readdirSync, realpathSync, renameSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const COLUMNS = ['id', 'created_at', 'kind', 'seen', 'fix', 'place', 'english', 'release', 'details'];
const PER_RUN = 500;

// Excel runs a cell that starts with one of these characters as a formula, so they get a ' in front. That happens after
// every ";", tab and line break too: where Excel's list separator is ";" a new cell would start there. A " becomes a
// typographic quote, so no value can open or close a quoted cell under either separator. D1 keeps the untouched text.
export function toCsv(rows) {
  const cell = (value) =>
    `"${String(value).replaceAll('"', '”').replace(/(?<=(?:^|[;\t\r\n])[\s”]*)[=+\-@＝＋－＠]/g, "'$&")}"`;
  return `\uFEFF${[COLUMNS, ...rows.map((row) => COLUMNS.map((name) => row[name]))].map((line) => `${line.map(cell).join(',')}\r\n`).join('')}`;
}

// The files are named bao-cao-<first id>-<last id>.csv, so the folder itself records what was fetched.
export function lastFetchedId(names) {
  return Math.max(0, ...names.map((name) => Number(/^bao-cao-\d+-(\d+)\.csv$/.exec(name)?.[1] ?? 0)));
}

export function newReportsSql(last) {
  return `SELECT ${COLUMNS.join(', ')} FROM reports WHERE id > ${last} ORDER BY id LIMIT ${PER_RUN}`;
}

function main() {
  const here = path.dirname(fileURLToPath(import.meta.url));
  const source = process.argv.includes('--local') ? 'local' : 'remote';
  const folder = path.join(here, 'bao-cao', source);
  mkdirSync(folder, { recursive: true });

  const sql = newReportsSql(lastFetchedId(readdirSync(folder)));
  const output = execSync(`npx --yes wrangler@4.177.0 d1 execute DB --${source} --json --command "${sql}"`, {
    cwd: here,
    encoding: 'utf8',
    maxBuffer: Infinity,
    stdio: ['ignore', 'pipe', 'inherit'],
  });
  const rows = JSON.parse(output)[0].results;
  if (!rows.length) return console.log('No new reports.');

  const file = path.join(folder, `bao-cao-${rows[0].id}-${rows.at(-1).id}.csv`);
  // Renamed into place, so a run that stops halfway does not count as fetched.
  writeFileSync(`${file}.tmp`, toCsv(rows));
  renameSync(`${file}.tmp`, file);
  console.log(`${rows.length} new reports: ${file}`);
  if (rows.length === PER_RUN) console.log('There may be more, run this again.');
}

// realpath: Node resolves junctions and symbolic links in import.meta.url, but not in argv.
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) main();
