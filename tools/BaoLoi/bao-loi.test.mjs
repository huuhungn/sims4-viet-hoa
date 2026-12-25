// Self-tests: the Worker's fetch handler with the real migration on an in-memory SQLite, and the CSV writer.
//   node --test tools/BaoLoi/bao-loi.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';
import { lastFetchedId, newReportsSql, toCsv } from './lay-bao-cao.mjs';
import { LIMITS, MAX_BODY, MAX_PER_DAY, MAX_STORED } from './limits.mjs';
import * as entry from './worker.mjs';

const worker = entry.default;
const SITE = 'https://bao-loi.example';
const IP = '203.0.113.7';

function makeEnv({ allow = true } = {}) {
  const db = new DatabaseSync(':memory:');
  db.exec(readFileSync(new URL('./migrations/0001_reports.sql', import.meta.url), 'utf8'));
  const keys = [];
  return {
    keys,
    rows: (sql = 'SELECT * FROM reports ORDER BY id') => db.prepare(sql).all(),
    exec: (sql) => db.exec(sql),
    LIMITER: { limit: async ({ key }) => (keys.push(key), { success: allow }) },
    DB: { prepare: (sql) => ({ bind: (...values) => ({ first: async () => db.prepare(sql).get(...values) ?? null }) }) },
  };
}

const get = (env, path) => worker.fetch(new Request(SITE + path), env);

function post(env, fields, headers = {}) {
  const body = typeof fields === 'string' ? fields : new URLSearchParams(fields).toString();
  return worker.fetch(
    new Request(`${SITE}/`, {
      method: 'POST',
      body,
      headers: { 'Content-Type': 'application/x-www-form-urlencoded', Origin: SITE, 'CF-Connecting-IP': IP, ...headers },
    }),
    env,
  );
}

const valid = { kind: 'dich', seen: 'Đi Ngủ Sớm', fix: 'Nên là "Đi ngủ"', place: 'Menu giường', english: 'Go to Sleep', release: 'SimsVietHoa-20261225.zip' };

test('the entry file exports only the handler, or the Workers runtime does not start', () => {
  assert.deepEqual(Object.keys(entry), ['default']);
});

test('the page renders with every field and nothing to load', async () => {
  const response = await get(makeEnv(), '/');
  const page = await response.text();
  assert.equal(response.status, 200);
  for (const name of [...Object.keys(LIMITS), 'kind', 'link']) assert.match(page, new RegExp(` name="${name}"`));
  assert.match(page, /<html lang="vi">/);
  assert.doesNotMatch(page, /<script|<img|<link|\u2014|\u2013/);
});

test('every page has the strict headers and its own nonce', async () => {
  const env = makeEnv();
  const nonces = new Set();
  const responses = [await get(env, '/'), await get(env, '/'), await get(env, '/cam-on'), await get(env, '/x'), await post(env, {})];
  for (const response of responses) {
    const nonce = /<style nonce="([\w-]{20,})">/.exec(await response.text())[1];
    nonces.add(nonce);
    assert.equal(
      response.headers.get('Content-Security-Policy'),
      `default-src 'none'; style-src 'nonce-${nonce}'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`,
    );
    assert.equal(response.headers.get('Strict-Transport-Security'), 'max-age=31536000');
    assert.equal(response.headers.get('Cache-Control'), 'no-store');
    assert.equal(response.headers.get('Referrer-Policy'), 'same-origin');
    assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
  }
  assert.equal(nonces.size, responses.length);
  assert.equal((await post(env, valid)).headers.get('Cache-Control'), 'no-store');
});

test('the configuration stores no logs and keeps the rate limit', () => {
  const text = readFileSync(new URL('./wrangler.jsonc', import.meta.url), 'utf8');
  const config = JSON.parse(text.replace(/^\s*\/\/.*$/gm, ''));
  assert.deepEqual(config.observability, { enabled: false });
  for (const name of ['logpush', 'tail_consumers', 'streaming_tail_consumers', 'env']) assert.equal(config[name], undefined, name);
  assert.equal(config.preview_urls, false);
  assert.deepEqual(config.ratelimits.map(({ name, simple }) => [name, simple]), [['LIMITER', { limit: 2, period: 60 }]]);
});

test('neither the report nor the IP address is logged', async (t) => {
  const logged = [];
  for (const name of ['log', 'info', 'warn', 'error', 'debug']) t.mock.method(console, name, (...args) => logged.push(...args));
  const broken = makeEnv();
  broken.exec('DROP TABLE reports');
  await post(makeEnv(), valid);
  await post(makeEnv(), { ...valid, seen: '' });
  await post(makeEnv(), { ...valid, link: 'x' });
  await post(makeEnv({ allow: false }), valid);
  await post(broken, valid);
  const text = logged.map((item) => (item instanceof Error ? item.stack : JSON.stringify(item))).join('\n');
  assert.match(text, /no such table/);
  for (const secret of [IP, ...Object.values(valid).slice(1)]) assert.ok(!text.includes(secret), secret);
});

test('without the rate limiter nothing is accepted', async (t) => {
  t.mock.method(console, 'error', () => {});
  const env = makeEnv();
  delete env.LIMITER;
  assert.equal((await post(env, valid)).status, 500);
  assert.equal(env.rows().length, 0);
});

test('control characters are dropped, tabs and line breaks stay', async () => {
  const env = makeEnv();
  await post(env, { ...valid, seen: 'a\0b\x07c\x1b[0m\x7f\td\r\ne' });
  assert.equal(env.rows()[0].seen, 'abc[0m\td\ne');
});

test('a valid report is stored without the IP address and redirects to the thank-you page', async () => {
  const env = makeEnv();
  const response = await post(env, valid);
  assert.equal(response.status, 303);
  assert.equal(response.headers.get('Location'), '/cam-on');
  const [{ id, created_at, ...row }] = env.rows();
  assert.deepEqual({ ...row }, { ...valid, details: '' });
  assert.match(created_at, /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/);
  assert.deepEqual(env.keys, [IP]);
  assert.ok(!JSON.stringify(env.rows()).includes(IP));
  assert.equal((await get(env, '/cam-on')).status, 200);
});

test('an install report needs the description, not the game text', async () => {
  const env = makeEnv();
  assert.equal((await post(env, { kind: 'cai-dat', details: 'Chữ thành ô vuông' })).status, 303);
  assert.equal((await post(env, { kind: 'cai-dat', seen: 'x' })).status, 400);
  assert.equal(env.rows().length, 1);
});

test('a missing field or an unknown kind shows the form again with the text kept', async () => {
  const env = makeEnv();
  const response = await post(env, { ...valid, seen: ' \r\n ' });
  const page = await response.text();
  assert.equal(response.status, 400);
  assert.match(page, /id="seen"[^>]*aria-invalid="true"/);
  assert.match(page, /value="Menu giường"/);
  for (const kind of ['', 'toString']) assert.equal((await post(env, { ...valid, kind })).status, 400);
  assert.equal(env.rows().length, 0);
  assert.equal(env.keys.length, 0);
});

test('length limits count a line break once, like the browser', async () => {
  const env = makeEnv();
  assert.equal((await post(env, { ...valid, seen: 'a\r\n'.repeat(LIMITS.seen / 2 - 1) + 'ab' })).status, 303);
  assert.equal((await post(env, { ...valid, seen: 'a'.repeat(LIMITS.seen + 1) })).status, 400);
  const full = Object.fromEntries(Object.entries(LIMITS).map(([name, max]) => [name, 'ế'.repeat(max)]));
  assert.equal((await post(env, { kind: 'dich', ...full })).status, 303);
  assert.equal((await post(env, `seen=${'a'.repeat(MAX_BODY)}`)).status, 413);
  assert.equal(env.rows().length, 2);
});

test('other sites, missing origin headers and other content types are refused', async () => {
  const env = makeEnv();
  assert.equal((await post(env, valid, { Origin: 'https://evil.example' })).status, 403);
  assert.equal((await post(env, valid, { Origin: 'null' })).status, 403);
  assert.equal((await post(env, valid, { 'Sec-Fetch-Site': 'cross-site' })).status, 403);
  assert.equal((await post(env, valid, { 'Sec-Fetch-Site': 'same-site' })).status, 403);
  const bare = new Request(`${SITE}/`, { method: 'POST', body: new URLSearchParams(valid) });
  assert.equal((await worker.fetch(bare, env)).status, 403);
  assert.equal((await post(env, '{}', { 'Content-Type': 'application/json' })).status, 415);
  assert.equal(env.rows().length, 0);
  assert.equal((await post(env, valid, { 'Sec-Fetch-Site': 'same-origin' })).status, 303);
});

test('a filled honeypot looks accepted and stores nothing', async () => {
  const env = makeEnv();
  assert.equal((await post(env, { ...valid, link: 'https://spam.example' })).status, 303);
  assert.equal(env.rows().length, 0);
});

test('a rate limited client keeps the text and stores nothing', async () => {
  const env = makeEnv({ allow: false });
  const response = await post(env, valid);
  assert.equal(response.status, 429);
  assert.match(await response.text(), /Đi Ngủ Sớm/);
  assert.equal(env.rows().length, 0);
});

test('one IPv6 network shares a rate limit', async () => {
  const env = makeEnv();
  await post(env, valid, { 'CF-Connecting-IP': '2001:db8:1:2:aaaa::1' });
  await post(env, valid, { 'CF-Connecting-IP': '2001:db8:1:2:bbbb::2' });
  assert.deepEqual(env.keys, ['2001:db8:1:2', '2001:db8:1:2']);
});

test('the daily cap counts the UTC day only', async () => {
  const env = makeEnv();
  const fill = (when, count) =>
    env.exec(`WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < ${count})
      INSERT INTO reports (created_at, kind, seen, fix, place, english, release, details)
      SELECT datetime(date('now'), '${when}'), 'dich', 'x', '', '', '', '', '' FROM n`);
  fill('-1 second', MAX_PER_DAY);
  fill('+0 seconds', MAX_PER_DAY - 1);
  assert.equal((await post(env, valid)).status, 303);
  const refused = await post(env, valid);
  assert.equal(refused.status, 503);
  assert.match(await refused.text(), /gửi lại sau 7 giờ sáng \(giờ Việt Nam\)/);
  assert.equal(env.rows().length, 2 * MAX_PER_DAY);
});

test('the total cap points to GitHub until the oldest reports are deleted', async () => {
  const env = makeEnv();
  env.exec(`INSERT INTO reports SELECT value, '2026-01-01 00:00:00', 'dich', 'x', '', '', '', '', ''
    FROM json_each('[1, 2, ${MAX_STORED - 1}]')`);
  assert.equal((await post(env, valid)).status, 303);
  const refused = await post(env, valid);
  assert.equal(refused.status, 503);
  assert.match(await refused.text(), /gửi qua phiếu trên GitHub/);
  env.exec('DELETE FROM reports WHERE id = 1');
  assert.equal((await post(env, valid)).status, 303);
  assert.equal((await post(env, valid)).status, 503);
});

test('a database failure keeps the text and does not leak the error', async (t) => {
  t.mock.method(console, 'error', () => {});
  const env = makeEnv();
  env.exec('DROP TABLE reports');
  const response = await post(env, valid);
  const page = await response.text();
  assert.equal(response.status, 500);
  assert.match(page, /Đi Ngủ Sớm/);
  assert.doesNotMatch(page, /no such table/);
});

test('text sent back to the page is escaped', async () => {
  const attack = `</textarea><script>alert(1)</script>"'&`;
  const page = await (await post(makeEnv(), { kind: 'dich', fix: attack, place: attack })).text();
  assert.doesNotMatch(page, /<script|alert\(1\)<\/script>/);
  assert.equal(page.split('&#60;/textarea&#62;&#60;script&#62;alert(1)&#60;/script&#62;&#34;&#39;&#38;').length, 3);
});

test('no route returns stored reports, and unknown paths are 404', async () => {
  const env = makeEnv();
  await post(env, { ...valid, seen: 'BI-MAT' });
  for (const path of ['/', '/cam-on', '/reports', '/admin', '/bao-cao.csv', '/api/reports', '/?id=1']) {
    const response = await get(env, path);
    assert.equal(response.status, ['/', '/cam-on', '/?id=1'].includes(path) ? 200 : 404, path);
    assert.doesNotMatch(await response.text(), /BI-MAT/);
  }
  assert.equal((await worker.fetch(new Request(`${SITE}/`, { method: 'DELETE' }), env)).status, 405);
});

test('the CSV opens in Excel without running formulas', () => {
  const row = { id: 1, created_at: '2026-12-25 01:02:03', kind: 'dich', seen: '=1+1', fix: ' @SUM(A1)', place: 'a;=cmd|x', english: 'He said "hi"', release: '\t-1', details: 'dòng 1\n\n+2' };
  const csv = toCsv([row]);
  assert.ok(csv.startsWith('\uFEFF"id","created_at",'));
  assert.ok(csv.endsWith('\r\n'));
  for (const cell of [`"'=1+1"`, `" '@SUM(A1)"`, `"a;'=cmd|x"`, `"He said ”hi”"`, `"\t'-1"`, `"dòng 1\n\n'+2"`]) {
    assert.ok(csv.includes(cell), cell);
  }
});

test('a quote after a separator cannot open a formula cell in the CSV', () => {
  const cellOf = (seen) => toCsv([{ id: 1, seen }]).split('"1","undefined","undefined",')[1].split(',"undefined"')[0];
  assert.equal(cellOf('a;"=1+1'), `"a;”'=1+1"`);
  assert.equal(cellOf('a\n"=1+1'), `"a\n”'=1+1"`);
  for (const start of ['', ';', '\t', '\n', '\r\n']) {
    for (const gap of ['', '"', '""', ' "', '" ', '\n"', '" ;"']) {
      for (const sign of '=+-@') {
        const cell = cellOf(`${start}${gap}${sign}1`).slice(1, -1);
        assert.ok(!cell.includes('"'));
        // Every place where a new cell can start, whichever way the file is split.
        for (const part of cell.split(/[;\t\r\n]/)) assert.doesNotMatch(part, /^[\s”]*[=+\-@]/);
      }
    }
  }
});

test('the export reads only newer reports, oldest first', () => {
  const env = makeEnv();
  env.exec(`INSERT INTO reports (kind, seen, fix, place, english, release, details)
    SELECT 'dich', value, '', '', '', '', '' FROM json_each('["a", "b", "c", "d"]')`);
  // SQLite then returns rows backwards wherever ORDER BY is missing.
  env.exec('PRAGMA reverse_unordered_selects = ON');
  assert.deepEqual(env.rows(newReportsSql(1)).map((row) => row.seen), ['b', 'c', 'd']);
});

test('the next fetch starts after the newest file', () => {
  assert.equal(lastFetchedId([]), 0);
  assert.equal(lastFetchedId(['bao-cao-1-9.csv', 'bao-cao-10-12.csv', 'bao-cao-13-99.csv.tmp', 'notes.txt']), 12);
});
