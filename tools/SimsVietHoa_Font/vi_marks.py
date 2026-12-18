#!/usr/bin/env python
"""Re-place the Vietnamese tone marks of SimsVietHoa_Font.package with the v13 mark rules (build_vi.py).

Usage: vi_marks.py <in.package> <out.package> [build_vi.py args after <out>, default = v13]
The OFL build keeps Public Sans' own precomposed Vietnamese letters, squeezed under the line box: tilde flat like a
macron, capital stacks (Ấ Ầ Ẩ) shrunk unreadable, small dot below. This drops them and rebuilds them with build_vi's
Builder from the same OFL glyphs (marks cut from à á â ã ă, hook / horn / dot below drawn as strokes), so every
owner-checked v13 rule (tone 1.3, hook bowl, dot depth, tilde shape, small-caps fit, grave beside ^) applies again.
Kept: â Â ă Ă (mark sources), Đ đ Ê ê Ô ô. Deterministic.
"""
import struct, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vi as B
import gfxfont as G

V13 = ['1.3', '1.12', '1.6', '1.6', '1.2', '1.8', '1.25', '0.9', '1.3', '0.9', '0.8', '1', '0.35']
KEEP = set('ÂâĂăĐđÊêÔô')
# Public Sans' tilde is flatter and its i tittle smaller than BentonSans': per font (tilde height lower case, capital,
# dot below size) so the result matches v13's measured marks. From research/calib.py against v13 (2026-12-18).
TUNE = {'BentonSans Regular': (1.33, 1.35, 1.24), 'BentonSans Medium': (1.20, 1.28, 1.0),
        'BentonSans Bold': (1.17, 1.18, 0.85), 'The Sims Sans SC': (1.40, 1.57, 1.17),
        'The Sims Sans SC Bold': (1.17, 1.21, 0.95)}


def taller_tilde(f, ky_low, ky_cap):
    """scale the tilde of ã / Ã up about its foot: every tilde build_vi derives (ẫ ỹ Ẵ...) starts from these"""
    g = f.by_code()
    for acc, base, k in (('ã', 'a', ky_low), ('Ã', 'A', ky_cap)):
        b = g[ord(base)]['contours']; gl = g[ord(acc)]
        t = [c for c in gl['contours'] if c not in b]; tb = B.bbox(t)
        if base == 'A': k = min(k, (f.ascent + tb[3]) / (tb[3] - tb[1]))  # a lone capital tilde stays inside the line box
        gl['contours'] = b + [B.scale(c, 1, k, (tb[0] + tb[2]) / 2, tb[3]) for c in t]
        gl['bbox'] = [round(x) for x in B.bbox(gl['contours'])]


def fit(self, group, gap):
    """build_vi's fit with the ceiling taken from À Á Â Ă only: the taller tilde of Ã must not lift every capital stack"""
    ceil = min(self.top(self.parts(c)) for c in 'ÀÁÂĂ' if ord(c) in self.g)
    over = ceil - self.top(group)
    if over <= 0: return group
    down = min(over, gap * 0.45); group = [B.move(c, 0, down) for c in group]
    b = B.bbox(group); over = ceil - b[1]
    if over <= 0: return group
    k = (b[3] - ceil) / (b[3] - b[1])
    return [B.scale(c, 1, k, 0, b[3]) for c in group]


B.Builder.fit = fit
HORN = {}  # font name -> {'o': (contours, adv) of Public Sans' own ơ, ...}: its horn is short and its advance tested


def horn(self, base, cap):
    """the font's own horn (ơ minus o) instead of build_vi's longer stroke: build_vi's made Ơ Ư up to 7% wider"""
    cs, _ = HORN[self.f.name][base]
    return B.poly(cs).buffer(0).difference(B.poly(self.parts(base)).buffer(0.5))


B.Builder.horn = horn
HORNED = {'o': 'ơ', 'O': 'Ơ', 'u': 'ư', 'U': 'Ư'}


def main(src, out, *args):
    a = list(args) or V13
    if len(a) != len(V13): sys.exit(f'give all {len(V13)} scales or none (default = v13); got {len(a)}')
    keys = ['tone', 'tone_cap', 'dot', 'hook_weight', 'hook_bowl', 'dot_gap', 'dot_sc', 'dot_gap_sc', 'tilde_amp',
            'tilde_w', 'tilde_stack_gap', 'sc_fit', 'grave_circ']
    v = dict(zip(keys, a))
    B.SCALE.update({k: (x == '1' if k == 'sc_fit' else float(x)) for k, x in v.items()})
    drop = {ord(c) for c in B.VI if c not in KEEP}
    head, tl = G.tags(G.package_gfx(src)); new = []
    for code, body, long in tl:
        if code == 1005:
            fid, fonts = G.compacted_fonts(body)
            for f in fonts:
                if f.name in B.FONTS:
                    g0 = f.by_code()
                    HORN[f.name] = {b: (g0[ord(h)]['contours'], g0[ord(h)]['adv']) for b, h in HORNED.items()}
                    old_adv = {c: g0[c]['adv'] for c in drop if c in g0}
                    f.glyphs = [g for g in f.glyphs if g['code'] not in drop]
                    tl_, tc_, kd = TUNE[f.name]; taller_tilde(f, tl_, tc_)
                    base = dict(B.SCALE); B.SCALE['dot'] *= kd
                    if B.SCALE['dot_sc'] is not None: B.SCALE['dot_sc'] *= kd
                    try:
                        added, nk = B.build(f)
                    finally:
                        B.SCALE.update(base)
                    for g in f.glyphs:  # horned letters keep Public Sans' advance (line breaks as before)
                        d = unicodedata.normalize('NFD', chr(g['code']))
                        if '\u031b' in d: g['adv'] = HORN[f.name][d[0]][1]
                        elif old_adv.get(g['code'], 0) > g['adv']:  # never narrower than Public Sans (its ĩ is widened for the tilde)
                            dx = (old_adv[g['code']] - g['adv']) / 2; g['adv'] = old_adv[g['code']]
                            g['contours'] = [B.move(c, dx, 0) for c in g['contours']]
                            g['bbox'] = [round(x) for x in B.bbox(g['contours'])]
                    assert {ord(c) for c in B.VI} <= {g['code'] for g in f.glyphs}, f.name
                    print(f'{f.name}: rebuilt {len(added)}, +{nk} kerning (total {len(f.kerning)}), ascent {f.ascent} descent {f.descent}')
            body = struct.pack('<H', fid) + b''.join(f.write() for f in fonts)
        new.append((code, body, long))
    G.write_package(G.build_gfx(head, new), out)


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:])
