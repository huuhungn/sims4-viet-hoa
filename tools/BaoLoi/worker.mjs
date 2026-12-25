// "Report a mistake" form: one page, one D1 table, no way to read reports from the web.
import { LIMITS, MAX_BODY, MAX_PER_DAY, MAX_STORED } from './limits.mjs';
import { errorPage, formPage, thanksPage } from './pages.mjs';

const REQUIRED = {
  dich: ['seen', 'Chép lại câu bạn thấy trong game vào ô này.'],
  'cai-dat': ['details', 'Kể lại chuyện gì đã xảy ra vào ô này.'],
};

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const isGet = request.method === 'GET' || request.method === 'HEAD';
    if (pathname === '/' && isGet) return html(200, (nonce) => formPage(nonce));
    if (pathname === '/' && request.method === 'POST') return submit(request, env);
    if (pathname === '/cam-on' && isGet) return html(200, thanksPage);
    if (pathname !== '/' && pathname !== '/cam-on') {
      return html(404, (nonce) => errorPage(nonce, 'Không có trang này', 'Địa chỉ bạn mở không tồn tại.'));
    }
    return html(405, (nonce) => errorPage(nonce, 'Không gửi được', 'Hãy mở lại phiếu báo lỗi rồi gửi từ đó.'), {
      Allow: pathname === '/' ? 'GET, HEAD, POST' : 'GET, HEAD',
    });
  },
};

async function submit(request, env) {
  if (!isSameOrigin(request)) {
    return html(403, (nonce) => errorPage(nonce, 'Không gửi được', 'Phiếu phải được gửi từ chính trang này. Hãy mở lại phiếu rồi gửi.'));
  }
  const type = (request.headers.get('Content-Type') ?? '').split(';')[0].trim().toLowerCase();
  if (type !== 'application/x-www-form-urlencoded') {
    return html(415, (nonce) => errorPage(nonce, 'Không gửi được', 'Hãy mở lại phiếu báo lỗi rồi gửi từ đó.'));
  }
  const body = await readBody(request);
  if (body === null) {
    return html(413, (nonce) => errorPage(nonce, 'Nội dung quá dài', 'Hãy quay lại trang trước, cắt bớt rồi gửi lại.'));
  }

  const form = new URLSearchParams(body);
  // Only bots fill the hidden field. They get the normal answer, so they do not learn why nothing was stored.
  if (form.get('link')) return thanks();

  const kind = form.get('kind') ?? '';
  const values = { kind };
  const errors = {};
  if (!Object.hasOwn(REQUIRED, kind)) errors.kind = 'Chọn một trong hai loại lỗi.';
  for (const [name, max] of Object.entries(LIMITS)) {
    const value = clean(form.get(name) ?? '');
    values[name] = value;
    if (value.length > max) errors[name] = `Ô này đang có ${value.length} ký tự, tối đa ${max}. Hãy cắt bớt.`;
  }
  if (!errors.kind) {
    const [name, message] = REQUIRED[kind];
    if (!values[name]) errors[name] = message;
  }
  if (Object.keys(errors).length) return html(400, (nonce) => formPage(nonce, { values, errors }));

  const retry = (status, problem, headers) => html(status, (nonce) => formPage(nonce, { values, problem }), headers);
  try {
    const { success } = await env.LIMITER.limit({ key: clientKey(request) });
    if (!success) {
      return retry(429, 'Bạn gửi hơi nhanh. Nội dung vẫn còn bên dưới, chờ một phút rồi bấm gửi lại.', { 'Retry-After': '60' });
    }
    if (!(await store(env.DB, values))) {
      return retry(
        503,
        (await isFull(env.DB))
          ? 'Phiếu này tạm thời không nhận thêm báo lỗi. Hãy chép lại nội dung bên dưới và gửi qua phiếu trên GitHub ở đầu trang.'
          : 'Hôm nay phiếu đã nhận đủ số báo lỗi trong ngày. Hãy chép lại nội dung bên dưới và gửi lại sau 7 giờ sáng (giờ Việt Nam).',
      );
    }
  } catch (error) {
    console.error('Report not stored:', error.message);
    return retry(500, 'Chưa lưu được báo lỗi. Nội dung vẫn còn bên dưới, hãy thử gửi lại sau ít phút.');
  }
  return thanks();
}

// Reads two rows instead of the whole table. Rows deleted between the oldest and the newest still count.
const STORED = 'coalesce((SELECT max(id) FROM reports) - (SELECT min(id) FROM reports) + 1, 0)';

// One statement, so two reports sent at the same moment cannot both take the last place.
async function store(db, { kind, seen, fix, place, english, release, details }) {
  const row = await db
    .prepare(
      `INSERT INTO reports (kind, seen, fix, place, english, release, details)
       SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?7
       WHERE (SELECT count(*) FROM reports WHERE created_at >= date('now')) < ?8
         AND ${STORED} < ?9
       RETURNING id`,
    )
    .bind(kind, seen, fix, place, english, release, details, MAX_PER_DAY, MAX_STORED)
    .first();
  return row !== null;
}

async function isFull(db) {
  return (await db.prepare(`SELECT ${STORED} >= ?1 AS yes`).bind(MAX_STORED).first()).yes === 1;
}

// Every current browser sends at least one of the two headers with a form; a request with neither is refused.
function isSameOrigin(request) {
  const origin = request.headers.get('Origin');
  const site = request.headers.get('Sec-Fetch-Site');
  if (origin === null && site === null) return false;
  return (origin === null || origin === new URL(request.url).origin) && (site === null || site === 'same-origin');
}

// Counts bytes while reading, because Content-Length can be missing or wrong.
async function readBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request.body ?? []) {
    size += chunk.byteLength;
    if (size > MAX_BODY) return null;
    chunks.push(chunk);
  }
  return new Blob(chunks).text();
}

// Browsers send line breaks as CRLF but count them as one character in maxlength.
function clean(text) {
  return text.replace(/\r\n?/g, '\n').replace(/[\0-\x08\x0b\x0c\x0e-\x1f\x7f]/g, '').trim();
}

// Used only as the rate limiter's key, never stored. One IPv6 customer holds a whole /64, so the key is its first half.
// shortcut: an address shortened with "::" inside its first half gives a longer key, expand it if somebody abuses that.
function clientKey(request) {
  return (request.headers.get('CF-Connecting-IP') ?? '').split(':').slice(0, 4).join(':');
}

function thanks() {
  return new Response(null, { status: 303, headers: { Location: '/cam-on', 'Cache-Control': 'no-store' } });
}

function html(status, render, headers = {}) {
  const nonce = crypto.randomUUID();
  return new Response(render(nonce), {
    status,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Security-Policy': `default-src 'none'; style-src 'nonce-${nonce}'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`,
      'X-Content-Type-Options': 'nosniff',
      // Not no-referrer: with that, browsers send "Origin: null" and the same-origin check refuses the form.
      'Referrer-Policy': 'same-origin',
      'Strict-Transport-Security': 'max-age=31536000',
      'Cache-Control': 'no-store',
      ...headers,
    },
  });
}
