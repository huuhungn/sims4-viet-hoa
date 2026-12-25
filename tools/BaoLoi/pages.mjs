// The Vietnamese pages. No scripts, fonts, images or other files: the HTML below is all a browser loads.
import { LIMITS } from './limits.mjs';

const REPO = 'https://github.com/huuhungn/sims4-viet-hoa';
const ISSUES = `${REPO}/issues/new/choose`;
const FAQ = `${REPO}#l%E1%BB%97i-th%C6%B0%E1%BB%9Dng-g%E1%BA%B7p`;

// System fonts all carry Vietnamese. Green follows the game's familiar colour without using any EA artwork.
const CSS = `
:root {
  color-scheme: light dark;
  --bg: #fbfcfa; --text: #1b2520; --muted: #4f5d55; --line: #75837b; --field: #fff;
  --accent: #17633f; --on-accent: #fff; --accent-hover: #0f4a2e; --error: #a8201a;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #141a17; --text: #e6ece8; --muted: #a9b6ae; --line: #7c8b82; --field: #1c2420;
    --accent: #83d3a5; --on-accent: #0c2116; --accent-hover: #a5e2bf; --error: #ffb1a8;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 1rem/1.6 system-ui, sans-serif; overflow-wrap: anywhere; }
main, footer { max-width: 40rem; margin: 0 auto; padding: 0 1rem; }
main { padding-top: 2rem; }
footer { padding-top: 1.5rem; padding-bottom: 2rem; color: var(--muted); font-size: .875rem; }
h1 { margin: 0 0 .75rem; font-size: 1.75rem; line-height: 1.25; text-wrap: balance; }
h2 { margin: 2.25rem 0 0; font-size: 1.25rem; line-height: 1.35; }
p { margin: 0 0 .75rem; }
a { color: var(--accent); text-underline-offset: .15em; }
a:hover { color: var(--accent-hover); }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
fieldset { margin: 2rem 0 0; padding: 0; border: 0; }
legend, .field label { padding: 0; font-weight: 600; }
.choice { display: flex; gap: .75rem; align-items: center; min-height: 2.75rem; cursor: pointer; }
.choice input { flex: none; width: 1.25rem; height: 1.25rem; margin: 0; accent-color: var(--accent); cursor: pointer; }
.field { margin-top: 1.25rem; }
.field label { display: block; }
.hint { margin: .125rem 0 0; color: var(--muted); font-size: .9375rem; }
.field input, textarea {
  display: block; width: 100%; min-height: 2.75rem; margin-top: .375rem; padding: .5rem .75rem;
  border: 1px solid var(--line); border-radius: 6px; background: var(--field); color: inherit; font: inherit;
}
textarea { resize: vertical; }
[aria-invalid] { border: 2px solid var(--error); }
.error { margin: .25rem 0 0; color: var(--error); font-weight: 600; }
.summary { margin: 1.5rem 0 0; padding: .75rem 1rem; border: 2px solid var(--error); border-radius: 6px; }
.summary h2 { margin: 0 0 .25rem; }
.summary p, .summary ul { margin: 0; }
.summary ul { padding-left: 1.25rem; }
button {
  min-height: 3rem; margin-top: 2rem; padding: .5rem 1.5rem; border: 0; border-radius: 6px;
  background: var(--accent); color: var(--on-accent); font: inherit; font-weight: 600; cursor: pointer;
}
button:hover, button:active { background: var(--accent-hover); }
.trap { position: absolute; left: -100vw; width: 1px; height: 1px; overflow: hidden; }
form:has([value="dich"]:checked) .cai-dat, form:has([value="cai-dat"]:checked) .dich { display: none; }
`;

export function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

function layout(nonce, title, main) {
  return `<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<style nonce="${nonce}">${CSS}</style>
</head>
<body>
<main>
${main}
</main>
<footer>
<p><a href="${REPO}">Trang dự án Việt hoá The Sims 4</a>. Dự án không liên quan tới Electronic Arts và không được Electronic Arts xác nhận.</p>
</footer>
</body>
</html>
`;
}

export function errorPage(nonce, title, text) {
  return layout(nonce, title, `<h1>${title}</h1>\n<p>${text}</p>\n<p><a href="/">Mở phiếu báo lỗi</a></p>`);
}

export function thanksPage(nonce) {
  return layout(
    nonce,
    'Đã nhận báo lỗi',
    `<h1>Đã nhận báo lỗi</h1>
<p>Cảm ơn bạn đã giúp sửa bản Việt hoá.</p>
<p><a href="/">Báo thêm lỗi khác</a></p>`,
  );
}

// `values` and `errors` are keyed by field name; `problem` is a message about the whole form.
export function formPage(nonce, { values = { kind: 'dich' }, errors = {}, problem = '' } = {}) {
  const failed = problem || Object.keys(errors).length;

  const field = (name, label, { hint = '', rows = 0, attributes = '' } = {}) => {
    const value = escapeHtml(values[name] ?? '');
    const describedBy = [hint && `${name}-hint`, errors[name] && `${name}-error`].filter(Boolean).join(' ');
    const common = `id="${name}" name="${name}" maxlength="${LIMITS[name]}" autocomplete="off"${attributes}${
      describedBy && ` aria-describedby="${describedBy}"`
    }${errors[name] ? ' aria-invalid="true"' : ''}`;
    return `<div class="field">
<label for="${name}">${label}</label>
${hint && `<p class="hint" id="${name}-hint">${hint}</p>`}
${rows ? `<textarea ${common} rows="${rows}">${value}</textarea>` : `<input ${common} type="text" value="${value}">`}
${errors[name] ? `<p class="error" id="${name}-error">${errors[name]}</p>` : ''}
</div>`;
  };

  const choice = (kind, label) =>
    `<label class="choice"><input type="radio" name="kind" value="${kind}"${kind === 'dich' ? ' id="kind"' : ''}${
      values.kind === kind ? ' checked' : ''
    }>${label}</label>`;

  const summary = `<div class="summary" role="alert" tabindex="-1" autofocus>
<h2>Chưa gửi được</h2>
${problem ? `<p>${problem}</p>` : ''}
${Object.keys(errors).length ? `<ul>${Object.entries(errors).map(([name, text]) => `<li><a href="#${name}">${text}</a></li>`).join('')}</ul>` : ''}
</div>`;

  return layout(
    nonce,
    `${failed ? 'Chưa gửi được: ' : ''}Báo lỗi bản Việt hoá The Sims 4`,
    `<h1>Báo lỗi bản Việt&nbsp;hoá The&nbsp;Sims&nbsp;4</h1>
<p>Báo câu dịch sai, câu chưa dịch hoặc lỗi cài đặt. Bạn không cần tài khoản.</p>
<p>Phiếu chỉ lưu những gì bạn điền và giờ gửi, không lưu địa chỉ IP. Đừng ghi tên thật, email, mật khẩu hay thông tin cá nhân khác.</p>
<p>Phiếu này chưa nhận ảnh và không có trả lời riêng. Muốn gửi ảnh hoặc được trả lời, hãy dùng <a href="${ISSUES}">phiếu trên GitHub</a> (cần tài khoản GitHub).</p>
${failed ? summary : ''}
<form method="post" action="/">
<fieldset>
<legend>Bạn muốn báo lỗi gì?</legend>
${choice('dich', 'Câu dịch sai hoặc chưa dịch')}
${choice('cai-dat', 'Cài đặt không được hoặc game lỗi')}
${errors.kind ? `<p class="error">${errors.kind}</p>` : ''}
</fieldset>
<section class="dich">
<h2>Câu dịch</h2>
${field('seen', 'Câu bạn thấy trong game (bắt buộc)', {
  hint: 'Chép lại đúng câu đang hiện, tiếng Việt hoặc tiếng Anh nếu câu chưa được dịch.',
  rows: 3,
})}
${field('fix', 'Sai ở đâu, nên sửa thành gì? (nếu biết)', { rows: 3 })}
${field('place', 'Câu này hiện ở đâu?', { hint: 'Ví dụ: menu khi bấm vào tủ lạnh, thông báo khi thăng chức.' })}
${field('english', 'Câu tiếng Anh gốc (nếu biết)', { rows: 2, attributes: ' lang="en"' })}
</section>
<section class="cai-dat">
<h2>Lỗi cài đặt</h2>
<p class="hint">Hãy xem mục <a href="${FAQ}" target="_blank" rel="noopener">Lỗi thường gặp (mở thẻ mới)</a> trước, phần lớn trường hợp có cách sửa ở đó. Trên Windows, công cụ KiemTra ở <a href="${REPO}/releases/latest" target="_blank" rel="noopener">trang tải về (mở thẻ mới)</a> tự tìm chỗ sai.</p>
${field('details', 'Chuyện gì xảy ra? (bắt buộc)', {
  hint: 'Bạn đã làm gì, và game hiện ra sao? Nếu có kết quả của KiemTra hoặc chữ trong khung trắng của VaTenThu, dán cả vào đây. Xoá tên người dùng Windows nếu có trong đường dẫn (C:\\Users\\...).',
  rows: 8,
})}
</section>
${field('release', 'Bản Việt hoá đang dùng', {
  hint: 'Tên file zip bạn đã tải, ví dụ SimsVietHoa-20261223-2.zip. Nếu không còn, ghi ngày bạn tải.',
  attributes: ' spellcheck="false"',
})}
<div class="trap" aria-hidden="true"><label>Để trống ô này <input name="link" tabindex="-1" autocomplete="off"></label></div>
<button>Gửi báo lỗi</button>
</form>`,
  );
}
