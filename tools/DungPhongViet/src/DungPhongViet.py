"""Dùng Phông Việt: window for players; hidden test CLI: --cli build|remove [--game DIR] [--documents DIR] [--log FILE]."""
import argparse, os, sys, threading, traceback

import dpv_core as C


def run_cli(a):
    lines = []
    try:
        game = a.game or C.find_game()
        mods = C.mods_dir(a.documents)
        if a.cli == 'build':
            if not game:
                raise C.ToolError('Không tìm thấy thư mục game.')
            lines.append(C.build(game, mods, lambda f, t: lines.append(f'[{f:.0%}] {t}')))
        else:
            lines.append(C.remove(mods))
        code = 0
    except C.ToolError as e:
        lines.append('LOI: ' + str(e)); code = 2
    except Exception:
        lines.append('LOI KHONG RO: ' + traceback.format_exc()); code = 3
    text = '\n'.join(lines) + '\n'
    if a.log:
        with open(a.log, 'w', encoding='utf-8') as f:
            f.write(text)
    elif sys.stdout:
        sys.stdout.write(text)
    return code


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    try:
        import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk(); root.title('Dùng Phông Việt cho The Sims 4'); root.geometry('560x330'); root.resizable(False, False)
    state = {'game': C.find_game()}
    info = tk.StringVar(); status = tk.StringVar(value='Sẵn sàng.')
    ttk.Label(root, text='Tạo phông tiếng Việt cho The Sims 4 từ chính tệp game trên máy bạn.\n'
                         'Công cụ không tải gì xuống và không gửi gì đi.', wraplength=520).pack(padx=16, pady=(14, 6), anchor='w')
    ttk.Label(root, textvariable=info, wraplength=520, justify='left').pack(padx=16, pady=6, anchor='w')
    bar = ttk.Progressbar(root, maximum=1.0); bar.pack(padx=16, pady=8, fill='x')
    ttk.Label(root, textvariable=status, wraplength=520).pack(padx=16, anchor='w')
    row = ttk.Frame(root); row.pack(padx=16, pady=14, anchor='w')
    btns = []

    def mods_state():
        try:
            return C.mods_dir()
        except C.ToolError as e:
            return str(e)

    def refresh():
        g = state['game']
        info.set(('Game: ' + g if g else 'Chưa tìm thấy game, hãy bấm "Chọn thư mục game".') + '\nMods: ' + mods_state())

    def busy(on):
        for b in btns:
            b.state(['disabled' if on else '!disabled'])

    def work(fn):
        busy(True); bar['value'] = 0; q = {}

        def run():
            try:
                q['ok'] = fn(lambda f, t: q.update(p=(f, t)))
            except C.ToolError as e:
                q['err'] = str(e)
            except Exception:
                q['err'] = 'Lỗi không rõ:\n' + traceback.format_exc(limit=3)
        t = threading.Thread(target=run, daemon=True); t.start()

        def poll():
            if 'p' in q: bar['value'] = q['p'][0]; status.set(q['p'][1])
            if t.is_alive(): root.after(150, poll); return
            busy(False); refresh()
            if 'ok' in q: status.set('Xong.'); messagebox.showinfo('Dùng Phông Việt', q['ok'])
            else: status.set('Chưa xong.'); messagebox.showerror('Dùng Phông Việt', q.get('err', ''))
        root.after(150, poll)

    def do_build():
        if not state['game']: pick()
        if state['game']: work(lambda prog: C.build(state['game'], C.mods_dir(), prog))

    def do_remove():
        if messagebox.askyesno('Gỡ phông', 'Gỡ phông tiếng Việt do công cụ này đã cài?'):
            work(lambda prog: C.remove(C.mods_dir()))

    def pick():
        d = filedialog.askdirectory(title='Chọn thư mục cài The Sims 4 (có Data\\Client\\UI.package)')
        if not d: return
        d = os.path.normpath(d)
        if os.path.isfile(C.ui_package(d)): state['game'] = d; refresh()
        else: messagebox.showerror('Dùng Phông Việt', 'Thư mục này không có Data\\Client\\UI.package. Hãy chọn đúng thư mục cài The Sims 4.')

    for text, cmd in (('Tạo phông', do_build), ('Gỡ phông', do_remove), ('Chọn thư mục game…', pick)):
        b = ttk.Button(row, text=text, command=cmd); b.pack(side='left', padx=(0, 8)); btns.append(b)
    refresh(); root.mainloop()


if __name__ == '__main__':
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--cli', choices=('build', 'remove')); p.add_argument('--game'); p.add_argument('--documents')
    p.add_argument('--log')
    a, _ = p.parse_known_args()
    sys.exit(run_cli(a) if a.cli else run_gui())
