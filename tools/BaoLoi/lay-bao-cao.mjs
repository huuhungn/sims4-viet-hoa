// Saves the reports that were not fetched yet to a CSV file for Excel. For the maintainer only, see README.md.
//   node lay-bao-cao.mjs            reads the live database (needs `npx wrangler@4 login`)
//   node lay-bao-cao.mjs --local    reads the database of `wrangler dev`
import { execSync } from 'node:child_process';
import { mkdirSync, readdirSync, renameSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const COLUMNS = ['id', 'created_at', 'kind', 'seen', 'fix', 'place', 'english', 'release', 'details'];
const PER_RUN = 500;

// Excel runs a cell that starts with one of these characters as a formula. The quote mark goes after every ";", tab and
// line break too: where Excel's list separator is ";" it would start a new cell there. D1 keeps the untouched text.
export function toCsv(rows) {
  const cell = (value) =>
    `"${String(value).replace(/(^|[;\t\r\n])([^\S\t\r\n]*[=+\-@＝＋－＠])/g, "$1'$2").replaceAll('"', '""')}"`;
  return `\uFEFF${[COLUMNS, ...rows.map((row) => COLUMNS.map((name) => row[name]))].map((line) => `${line.map(cell).join(',')}\r\n`).join('')}`;
}

// The files are named bao-cao-<first id>-<last id>.csv, so the folder itself records what was fetched.
export function lastFetchedId(names) {
  return Math.max(0, ...names.map((name) => Number(/^bao-cao-\d+-(\d+)\.csv$/.exec(name)?.[1] ?? 0)));
}

function main() {
  const here = path.dirname(fileURLToPath(import.meta.url));
  const source = process.argv.includes('--local') ? 'local' : 'remote';
  const folder = path.join(here, 'bao-cao', source);
  mkdirSync(folder, { recursive: true });

  const last = lastFetchedId(readdirSync(folder));
  const sql = `SELECT ${COLUMNS.join(', ')} FROM reports WHERE id > ${last} ORDER BY id LIMIT ${PER_RUN}`;
  const output = execSync(`npx --yes wrangler@4 d1 execute DB --${source} --json --command "${sql}"`, {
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

if (process.argv[1] === fileURLToPath(import.meta.url)) main();
