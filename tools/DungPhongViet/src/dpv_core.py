"""Dùng Phông Việt: build the Vietnamese UI font mod from the player's own UI.package. No network, no bundled game data."""
import contextlib, ctypes, hashlib, io, json, os, re, string, time, winreg

import build_vi
import gfxfont as G

VERSION = '1.0.0'
MOD_NAME = 'zz_vi_font.package'
RECEIPT_NAME = 'zz_vi_font.package.dpv-receipt.json'
# v13, owner-approved: tone, capital tone, dot, hook weight, hook bowl, dot gap, small-caps dot, small-caps dot gap,
# tilde height, tilde width, tilde gap, small-caps fit, grave beside circumflex
V13_ARGS = ('1.3', '1.12', '1.6', '1.6', '1.2', '1.8', '1.25', '0.9', '1.3', '0.9', '0.8', '1', '0.35')
CHECK_GLYPH = ord('ệ')  # a letter EA does not ship: every rebuilt font must carry it


class ToolError(Exception):
    """A problem the player can act on; the text is shown as is (Vietnamese)."""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# ---------- locating things ----------
def known_documents():
    """Documents folder through the Windows known-folder API (follows OneDrive redirection)."""
    class GUID(ctypes.Structure):
        _fields_ = [('a', ctypes.c_ulong), ('b', ctypes.c_ushort), ('c', ctypes.c_ushort), ('d', ctypes.c_ubyte * 8)]
    guid = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
    ptr = ctypes.c_void_p()
    fn = ctypes.windll.shell32.SHGetKnownFolderPath
    fn.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    fn.restype = ctypes.c_long
    if fn(ctypes.byref(guid), 0, None, ctypes.byref(ptr)) != 0:
        raise ToolError('Không tìm được thư mục Documents của Windows.')
    try:
        return ctypes.wstring_at(ptr.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ctypes.c_void_p(ptr.value))


def mods_dir(documents=None):
    return os.path.join(documents or os.environ.get('DPV_DOCUMENTS') or known_documents(),
                        'Electronic Arts', 'The Sims 4', 'Mods')


def ui_package(game):
    return os.path.join(game, 'Data', 'Client', 'UI.package')


def find_game():
    """Install folder of The Sims 4 (the one holding Data\\Client\\UI.package), or None."""
    cands = []
    if os.environ.get('DPV_GAME_DIR'):
        cands.append(os.environ['DPV_GAME_DIR'])
    for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Maxis\The Sims 4'),
                      (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Maxis\The Sims 4'),
                      (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Electronic Arts\The Sims 4'),
                      (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Electronic Arts\The Sims 4')):
        try:
            with winreg.OpenKey(hive, key) as k:
                cands.append(winreg.QueryValueEx(k, 'Install Dir')[0])
        except OSError:
            pass
    rels = [r'Program Files\EA Games\The Sims 4', r'Program Files (x86)\EA Games\The Sims 4',
            r'Program Files\Electronic Arts\The Sims 4', r'Program Files (x86)\Electronic Arts\The Sims 4',
            r'Program Files\Origin Games\The Sims 4', r'Program Files (x86)\Origin Games\The Sims 4',
            r'Program Files (x86)\Steam\steamapps\common\The Sims 4', r'Program Files\Steam\steamapps\common\The Sims 4',
            r'SteamLibrary\steamapps\common\The Sims 4', r'EA Games\The Sims 4', r'Games\The Sims 4']
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i, d in enumerate(string.ascii_uppercase):
        if mask >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(d + ':\\') == 3:  # fixed disks only
            cands += [f'{d}:\\{r}' for r in rels]
    try:  # Steam libraries on other disks
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as k:
            steam = winreg.QueryValueEx(k, 'SteamPath')[0]
        with open(os.path.join(steam, 'steamapps', 'libraryfolders.vdf'), encoding='utf-8', errors='replace') as f:
            cands += [os.path.join(p.replace('\\\\', '\\'), 'steamapps', 'common', 'The Sims 4')
                      for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
    except OSError:
        pass
    for c in cands:
        if c and os.path.isfile(ui_package(c.strip().strip('"'))):
            return os.path.normpath(c.strip().strip('"'))
    return None


# ---------- receipt ----------
def _read_receipt(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _owned(mods):
    """True/False: is the mod file there ours (receipt hash matches)? None when the file is absent."""
    target = os.path.join(mods, MOD_NAME)
    if not os.path.exists(target):
        return None
    r = _read_receipt(os.path.join(mods, RECEIPT_NAME))
    ok = {r.get('sha256'), r.get('previous_sha256')} - {None} if isinstance(r, dict) else set()
    return sha256(target) in ok


def _atomic_write(path, data):
    tmp = path + '.dpv-tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def _require_mods(mods):
    if not os.path.isdir(mods):
        raise ToolError('Chưa thấy thư mục Mods của The Sims 4:\n' + mods +
                        '\n\nHãy mở The Sims 4 một lần cho đến màn hình chính rồi thoát game, sau đó chạy lại công cụ này.')


# ---------- build ----------
def verify(path):
    gfx = G.package_gfx(path)
    if not gfx:
        raise ToolError('Tệp phông vừa tạo không đọc lại được.')
    got = set()
    for code, body, _ in G.tags(gfx)[1]:
        if code == 1005:
            got |= {f.name for f in G.compacted_fonts(body)[1] if CHECK_GLYPH in f.by_code()}
    if got != set(build_vi.FONTS):
        raise ToolError('Tệp phông vừa tạo thiếu chữ Việt ở một số phông, nên chưa được cài.')


class _Lines(io.TextIOBase):
    def __init__(self, cb): self.cb, self.buf = cb, ''

    def writable(self): return True

    def write(self, s):
        self.buf += s
        while '\n' in self.buf:
            line, self.buf = self.buf.split('\n', 1)
            if line.strip():
                self.cb(line.strip())
        return len(s)


def build(game, mods, progress=lambda frac, text: None):
    """Build the font mod from <game>\\Data\\Client\\UI.package into <mods>. Returns the result text."""
    src = ui_package(game)
    if not os.path.isfile(src):
        raise ToolError('Không thấy tệp UI.package trong thư mục game:\n' + src)
    _require_mods(mods)
    target, receipt = os.path.join(mods, MOD_NAME), os.path.join(mods, RECEIPT_NAME)
    if _owned(mods) is False:
        raise ToolError('Trong thư mục Mods đã có tệp ' + MOD_NAME + ' không phải do công cụ này tạo '
                        '(hoặc đã bị sửa).\nĐể tránh ghi đè nhầm, công cụ không đụng vào tệp đó. '
                        'Hãy tự đổi tên hoặc xóa tệp ấy nếu muốn dùng công cụ.')
    tmp = target + '.dpv-tmp'
    steps = [0]

    def line(text):
        steps[0] += 1
        progress(min(0.1 + 0.8 * steps[0] / len(build_vi.FONTS), 0.9), 'Đã dựng xong phông ' + text.split(':')[0])

    try:
        progress(0.05, 'Đang đọc UI.package của game…')
        with contextlib.redirect_stdout(_Lines(line)):
            try:
                build_vi.main(src, tmp, *V13_ARGS)
            except Exception as e:  # unknown input file: report it instead of crashing
                raise ToolError('Không đọc hoặc dựng được từ UI.package của game (' + type(e).__name__ + ': ' + str(e) + ').\n'
                                'Tệp có thể bị hỏng, hoặc game vừa cập nhật theo cách công cụ chưa hỗ trợ.') from e
        progress(0.93, 'Đang kiểm tra tệp vừa tạo…')
        verify(tmp)
        new = sha256(tmp)
        old = sha256(target) if os.path.exists(target) else None
        _atomic_write(receipt, json.dumps({'tool': 'DungPhongViet', 'version': VERSION, 'file': MOD_NAME, 'sha256': new,
                                           'previous_sha256': old, 'built_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                           'game_ui_sha256': sha256(src)}, indent=1).encode())
        os.replace(tmp, target)
    except OSError as e:
        raise ToolError('Không ghi được tệp vào thư mục Mods:\n' + str(e)) from e
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)
    progress(1.0, 'Xong.')
    return ('Đã tạo phông tiếng Việt thành công.\n\n'
            'Tệp: ' + target + '\nDựng từ: ' + src + '\n\n'
            'Hãy khởi động lại The Sims 4 để dùng phông mới.\n'
            'Sau mỗi lần game cập nhật, hãy chạy lại công cụ này.')


def remove(mods):
    """Remove only the tool's own file and receipt."""
    target, receipt = os.path.join(mods, MOD_NAME), os.path.join(mods, RECEIPT_NAME)
    owned = _owned(mods)
    if owned is False:
        raise ToolError('Tệp ' + MOD_NAME + ' trong thư mục Mods không phải do công cụ này tạo (hoặc đã bị sửa), '
                        'nên công cụ không xóa nó.')
    if owned is None and not os.path.exists(receipt):
        return 'Không có phông nào do công cụ này cài trong thư mục Mods, không có gì để gỡ.'
    try:
        for p in (target, receipt):
            with contextlib.suppress(FileNotFoundError):
                os.remove(p)
    except OSError as e:
        raise ToolError('Không xóa được tệp:\n' + str(e)) from e
    return 'Đã gỡ phông tiếng Việt. Hãy khởi động lại The Sims 4.'

