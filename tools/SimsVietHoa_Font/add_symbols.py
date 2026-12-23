#!/usr/bin/env python
"""Add the symbols and CJK characters the Vietnamese text uses to SimsVietHoa_Font.package.

Usage: add_symbols.py <in.package> <NotoSansCJKsc-VF.ttf> <out.package>
The game drew these from its CJK fonts 1 2 6, which build_ofl_font.py empties, so they showed as empty boxes. They are
added to the five text fonts (3 4 5 8 9) from Noto Sans CJK (SIL OFL 1.1). Every other glyph and tag stays as it is.
shortcut: only the characters in CHARS, extend it when lint finds a new one in the Vietnamese text.
"""
import struct, sys
from fontTools.ttLib import TTFont
import build_ofl_font as O
import gfxfont as G

CHARS = '★☆♥♪○█═╔╗╚╝╠╣╦╩ツ' '不國席年成无時東歲炸糕記酱面高鱼' '갈국기동밥비세시잡찜채'


class CjkInst(O.Inst):
    def __init__(self, tt, wght):
        self.tt, self.cmap, self.gs = tt, tt.getBestCmap(), tt.getGlyphSet(location={'wght': wght})
        self.cap = self.xh = self.top('H')

    def adv(self, cp): return self.gs[self.cmap[cp]].width


def main(src, cjk, out):
    head, tl = G.tags(G.package_gfx(src)); tt = TTFont(cjk); new = []
    for code, body, long in tl:
        if code == 1005:
            fid, (f,) = G.compacted_fonts(body)
            if O.KIND[fid] in (O.LATIN, O.SC):
                inst = CjkInst(tt, min(900, (O.SC_WEIGHT.get(fid) or (O.WEIGHT.get(fid),))[0]))
                m = O.Maker(f, None, None, fid); k = m.cap_gfx / inst.cap; have = f.by_code()
                add = [O.gfx_glyph(cp, round(inst.adv(cp) * k * m.hs), m.scaled(inst, cp, k, m.hs, 1))
                       for cp in sorted(map(ord, set(CHARS))) if cp not in have]
                assert all(g['contours'] for g in add)
                f.glyphs = sorted(f.glyphs + add, key=lambda g: g['code'])
                body = struct.pack('<H', fid) + f.write()
                back = G.compacted_fonts(body)[1][0].by_code()  # old glyphs unchanged, new ones readable
                assert all(back[c]['contours'] == g['contours'] and back[c]['adv'] == g['adv'] for c, g in have.items())
                print(fid, f.name, 'added', len(add), 'glyphs', len(back))
        new.append((code, body, long))
    G.write_package(G.build_gfx(head, new), out)


if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
