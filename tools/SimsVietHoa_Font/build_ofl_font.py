#!/usr/bin/env python
"""Build SimsVietHoa_Font.package: The Sims 4 UI fonts from SIL OFL fonts only (Vietnamese complete).

Usage: build_ofl_font.py <UI.package> <PublicSans.ttf> <NotoSans.ttf> <out.package>
       build_ofl_font.py --selftest

The game's gfxfontlib (a Scaleform GFx movie, one resource of UI.package) holds one compacted font per tag 1005.
Fonts 3 4 5 8 9 (The Sims Sans SC, BentonSans Medium/Bold/Regular, The Sims Sans SC Bold) get their glyphs from the
OFL fonts (primary = Public Sans, fallback = Noto Sans for Greek, Cyrillic and symbols Public Sans lacks). The CJK
fonts 1 2 6 are emptied to a space glyph, Sims4 Symbols (7) and every other tag stay byte-identical to the source.
Python 3.12+, fonttools, numpy, skia-pathops. Deterministic: same inputs give the same bytes.
"""
import json, math, struct, sys, unicodedata
from pathlib import Path

import numpy as np
import pathops
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfxfont as G

EMPTY_BBOX = [16383, 16383, -16383, -16383]  # bbox of a glyph without outline, as EA stores it
KERN_MIN, KERN_MAX = 3, 16000  # kerning pairs kept per font: |value| >= KERN_MIN units (of 256 em), the KERN_MAX most significant
# wght of Public Sans per game font id, fitted by tune_fit.py so the stem width equals EA's (not the nominal 400/500/700:
# EA Medium/Bold stems are heavier, Regular lighter). SC fonts: (capitals, small caps); small caps are squeezed to ~0.87
# so they use a heavier instance.
WEIGHT = {8: 359, 4: 612, 5: 765}
SC_WEIGHT = {3: (499, 607), 9: (773, 817)}
# line box (ascent, descent, leading) copied from v13 (proven in game: stacked tone marks on capitals are not clipped)
METRICS = {8: (241, 65, 32), 4: (251, 38, 0), 5: (256, 38, 0), 3: (236, 59, 0), 9: (240, 60, 32)}
HSCALE = {8: 0.978, 4: 0.987, 5: 0.997, 3: 0.95, 9: 0.965}  # uniform horizontal scale per font, <= 5%: median width matched to BentonSans / EA small caps
SC_H = 152 / 179  # EA small caps: height / capital height
SC_ADV = 0.876  # EA small caps: median advance ratio small cap / capital
SC_X = 0.867  # EA small caps: median bbox width ratio
LATIN, SC, CJK, KEEP = 'latin', 'sc', 'cjk', 'keep'
KIND = {1: CJK, 2: CJK, 6: CJK, 7: KEEP, 3: SC, 9: SC, 4: LATIN, 5: LATIN, 8: LATIN}
VI_EXTRA = [0x102, 0x103, 0x110, 0x111, 0x128, 0x129, 0x168, 0x169, 0x1A0, 0x1A1, 0x1AF, 0x1B0]
VI = sorted(set(range(0xC0, 0x100)) - {0xD7, 0xF7} | set(VI_EXTRA) | set(range(0x1EA0, 0x1EFA)))


# ---------- OFL font sources ----------
class Src:
    """A (variable) OFL font; .at(wght) is the static instance, cached."""

    def __init__(self, path):
        self.path, self.cache = path, {}

    def at(self, wght):
        if wght not in self.cache:
            f = TTFont(self.path)
            loc = {a.axisTag: a.defaultValue for a in f['fvar'].axes}
            loc['wght'] = wght
            f = instancer.instantiateVariableFont(f, loc)
            self.cache[wght] = Inst(f)
        return self.cache[wght]


class Inst:
    def __init__(self, tt):
        self.tt, self.cmap, self.gs, self.hmtx = tt, tt.getBestCmap(), tt.getGlyphSet(), tt['hmtx']
        self.cap, self.xh = self.top('H'), self.top('x')
        self._kern = None

    def top(self, ch):
        bp = BoundsPen(self.gs); self.gs[self.cmap[ord(ch)]].draw(bp); return bp.bounds[3]

    def adv(self, cp): return self.hmtx[self.cmap[cp]][0]

    def raw(self, cp):
        """unsimplified contours of cp, y up: [(start, [('L', p) | ('Q', c, p)])]"""
        rec = DecomposingRecordingPen(self.gs)
        self.gs[self.cmap[cp]].draw(Cu2QuPen(rec, max_err=self.tt['head'].unitsPerEm / 2000, all_quadratic=True))
        return contours_of(rec.value)

    def kern(self, names):
        """GPOS pair kerning among glyph names -> {(g1, g2): design units}; lookups add up, first matching subtable wins"""
        gpos = self.tt['GPOS'].table
        lookups = sorted({i for fr in gpos.FeatureList.FeatureRecord if fr.FeatureTag == 'kern' for i in fr.Feature.LookupListIndex})
        idx = {n: i for i, n in enumerate(names)}; n = len(names)
        total = np.zeros((n, n))
        for li in lookups:
            lk = gpos.LookupList.Lookup[li]; done = np.zeros((n, n), bool)
            for st in lk.SubTable:
                if lk.LookupType == 9: st = st.ExtSubTable
                if getattr(st, 'LookupType', 2) != 2 or not hasattr(st, 'Format'): continue
                if st.Format == 1:
                    for g1, ps in zip(st.Coverage.glyphs, st.PairSet):
                        if g1 not in idx: continue
                        for r in ps.PairValueRecord:
                            if r.SecondGlyph in idx and not done[idx[g1], idx[r.SecondGlyph]]:
                                done[idx[g1], idx[r.SecondGlyph]] = True
                                total[idx[g1], idx[r.SecondGlyph]] += getattr(r.Value1, 'XAdvance', 0) or 0 if r.Value1 else 0
                else:
                    cov = set(st.Coverage.glyphs); cd1, cd2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs
                    c1 = np.array([cd1.get(g, 0) if g in cov else -1 for g in names]); c2 = np.array([cd2.get(g, 0) for g in names])
                    m = np.array([[getattr(r.Value1, 'XAdvance', 0) or 0 if r.Value1 else 0 for r in rec.Class2Record] for rec in st.Class1Record])
                    mask = (c1 >= 0)[:, None] & ~done
                    total += np.where(mask, m[np.clip(c1, 0, None)[:, None], c2[None, :]], 0); done |= mask
        return {(names[i], names[j]): total[i, j] for i, j in zip(*np.nonzero(total))}


def contours_of(ops):
    """recorded pen ops -> [(start, [('L', p) | ('Q', c, p)])], TrueType implied on-curve points expanded"""
    out, cur = [], None
    for op, pts in ops:
        if op == 'moveTo': cur = [pts[0], []]
        elif op == 'lineTo': cur[1].append(('L', pts[0]))
        elif op == 'qCurveTo' and pts[-1] is None:  # closed contour made of off-curve points only
            offs = pts[:-1]; mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            cur = [mid(offs[-1], offs[0]), [('Q', c, mid(c, offs[(i + 1) % len(offs)])) for i, c in enumerate(offs)]]
        elif op == 'qCurveTo':
            *offs, on = pts
            for i, c in enumerate(offs):
                p = on if i == len(offs) - 1 else ((c[0] + offs[i + 1][0]) / 2, (c[1] + offs[i + 1][1]) / 2)
                cur[1].append(('Q', c, p))
        elif op in ('closePath', 'endPath'):
            if cur and cur[1]: out.append(close(cur))
            cur = None
        else: raise ValueError(op)
    return out


def close(c):
    """make the contour end at its start point"""
    s, segs = c
    if segs[-1][-1] != s: segs.append(('L', s))
    return [s, segs]


def bounds(contours):
    pts = [p for c in contours for p in flat(c)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def flat(c, steps=8):
    """polyline of a contour ((x, y), segs) in any coordinates"""
    (x, y), segs = c; out = [(x, y)]
    for s in segs:
        if s[0] == 'Q':
            cx, cy = s[1]; ax, ay = s[2]
            for i in range(1, steps):
                t = i / steps; out.append(((1 - t) ** 2 * x + 2 * (1 - t) * t * cx + t * t * ax, (1 - t) ** 2 * y + 2 * (1 - t) * t * cy + t * t * ay))
        x, y = s[-1]; out.append((x, y))
    return out


def area(c):
    p = flat(c); return sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p))) / 2


def xform(contours, fn):
    return [[fn(c[0]), [(s[0], *[fn(p) for p in s[1:]]) for s in c[1]]] for c in contours]


def simplify(contours):
    """union of overlapping contours (nonzero), so the glyph fills the same under even-odd and nonzero rules"""
    path = pathops.Path(); pen = path.getPen()
    for (x, y), segs in contours:
        pen.moveTo((x, y))
        for s in segs: pen.lineTo(s[1]) if s[0] == 'L' else pen.qCurveTo(s[1], s[2])
        pen.closePath()
    path.simplify(fix_winding=True, keep_starting_points=False)
    rec = RecordingPen(); path.draw(Cu2QuPen(rec, max_err=0.05, all_quadratic=True))
    return contours_of(rec.value)


# ---------- GFx contour conversion ----------
def to_gfx(contours, flip):
    """float contours (GFx space, y down) -> GFx contours [(x, y, edges)] with integer absolute points; flip reverses winding"""
    out = []
    for (x0, y0), segs in contours:
        r = lambda p: (round(p[0]), round(p[1]))
        start = r((x0, y0)); segs = [(s[0], *[r(p) for p in s[1:]]) for s in segs]
        if flip:  # same shape, opposite direction
            pts = [start] + [s[-1] for s in segs]; rev = []
            for i in range(len(segs) - 1, -1, -1): rev.append((segs[i][0], *segs[i][1:-1], pts[i]))
            start, segs = pts[-1], rev
        edges, (px, py) = [], start
        for s in segs:
            ax, ay = s[-1]
            if s[0] == 'L':
                if (ax, ay) == (px, py): continue
                edges.append(('H', ax - px) if ay == py else ('V', ay - py) if ax == px else ('L', ax - px, ay - py))
            else:
                cx, cy = s[1]
                if (cx, cy) == (ax, ay) == (px, py): continue
                edges.append(('C', cx - px, cy - py, ax - cx, ay - cy))
            px, py = ax, ay
        assert (px, py) == start, 'contour does not close'
        if len(edges) >= 2: out.append((start[0], start[1], edges))
    return out


def gfx_contour(c):
    """GFx contour (x, y, edges) -> ((x, y), [('L', p) | ('Q', c, p)]) absolute"""
    x, y, edges = c; px, py = x, y; segs = []
    for e in edges:
        if e[0] == 'H': px += e[1]; segs.append(('L', (px, py)))
        elif e[0] == 'V': py += e[1]; segs.append(('L', (px, py)))
        elif e[0] == 'L': px += e[1]; py += e[2]; segs.append(('L', (px, py)))
        else:
            cx, cy = px + e[1], py + e[2]; px, py = cx + e[3], cy + e[4]; segs.append(('Q', (cx, cy), (px, py)))
    return (x, y), segs


def gfx_glyph(code, adv, contours):
    if not contours: return {'code': code, 'adv': adv, 'bbox': list(EMPTY_BBOX), 'contours': []}
    b = bounds([gfx_contour(c) for c in contours])
    return {'code': code, 'adv': adv, 'bbox': [math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]), math.ceil(b[3])], 'contours': contours}


def selftest():
    """GFx conversion round trip: contour -> edges -> Font.write -> Font.parse -> absolute points, plus winding flip"""
    sq = [((0.4, 0.4), [('L', (100.2, 0.4)), ('Q', (130.0, 50.0), (100.2, 99.6)), ('L', (0.4, 99.6)), ('L', (0.4, 0.4))])]
    want = ((0, 0), [('L', (100, 0)), ('Q', (130, 50), (100, 100)), ('L', (0, 100)), ('L', (0, 0))])
    for flip in (False, True):
        gc = to_gfx(sq, flip)
        f = G.Font(); f.name, f.flags, f.nominal, f.ascent, f.descent, f.leading, f.kerning = 'T', 0x6000, 256, 200, 50, 0, [(65, 66, -3)]
        f.glyphs = [gfx_glyph(65, 120, gc), gfx_glyph(32, 60, [])]
        g, _ = G.Font.parse(f.write(), 0)
        assert g.kerning == f.kerning and [x['code'] for x in g.glyphs] == [65, 32] and g.glyphs[1]['bbox'] == EMPTY_BBOX
        back = gfx_contour(g.glyphs[0]['contours'][0])
        assert g.glyphs[0]['bbox'] == [0, 0, 115, 100], g.glyphs[0]['bbox']  # quad extremum 115, not the control point 130
        assert (area(back) > 0) == ((area(want) > 0) != flip), 'winding'
        pts = {back[0]} | {s[-1] for s in back[1]}
        assert pts == {(0, 0), (100, 0), (100, 100), (0, 100)}, pts
        assert abs(abs(area(back)) - abs(area(want))) < 1, (area(back), area(want))
    assert to_gfx([((0, 0), [('L', (10, 0)), ('L', (10, 10)), ('L', (0, 0))])], False) == [(0, 0, [('H', 10), ('V', 10), ('L', -10, -10)])]
    print('selftest ok')


# ---------- font construction ----------
def outer_sign(contours): return area(max(contours, key=lambda c: abs(area(c)))) > 0


class Maker:
    def __init__(self, ea, prim, fall, fid):
        self.ea, self.fid, self.srcs = ea, fid, (prim, fall)
        self.cap_gfx = -ea.by_code()[ord('H')]['bbox'][1]
        self.hs = HSCALE[fid]
        self.asc = METRICS[fid][0]
        self.ea_sign = outer_sign([gfx_contour(c) for c in ea.by_code()[ord('O')]['contours']])  # winding of EA outer contours
        self.fallbacks, self.missing, self.info = [], [], {}

    def pick(self, wght, cp):
        """-> (Src, Inst) of the first source covering cp; the fallback is recorded"""
        for i, s in enumerate(self.srcs):
            inst = s.at(wght)
            if cp in inst.cmap:
                if i: self.fallbacks.append(cp)
                return s, inst
        self.missing.append(cp)
        return None, None

    def finish(self, raw):
        """unioned, oriented GFx contours of float contours already in GFx space (y down)"""
        out = simplify(raw) if raw else []
        return to_gfx(out, outer_sign(out) != self.ea_sign) if out else []

    def squeeze(self, grp):
        """a group of mark contours (GFx floats, y down) taller than the ascent is scaled down about its bottom centre"""
        b = bounds(grp); lim = -(self.asc - 1)
        if b[1] >= lim: return grp
        f = (b[3] - lim) / (b[3] - b[1]); cx = (b[0] + b[2]) / 2
        return xform(grp, lambda p: (cx + (p[0] - cx) * f, b[3] + (p[1] - b[3]) * f))

    def scaled(self, inst, cp, k, sx, sy):
        out = xform(inst.raw(cp), lambda p: (p[0] * k * sx, -p[1] * k * sy))
        if out and bounds(out)[1] < -(self.asc - 1):  # glyph pokes above the line box: tone marks above the letter are squeezed
            ref = (inst.cap if unicodedata.category(chr(cp)) in ('Lu', 'Lt') else inst.xh) * k * sy * 0.97
            marks = [c for c in out if bounds([c])[3] <= -ref]
            out = [c for c in out if not any(c is m for m in marks)] + (self.squeeze(marks) if marks else [])
        return self.finish(out)

    def latin(self, cp, wght):
        s, inst = self.pick(wght, cp)
        if not s: return None
        k = self.cap_gfx / inst.cap
        self.info[cp] = (s, cp, k * self.hs)
        return gfx_glyph(cp, round(inst.adv(cp) * k * self.hs), self.scaled(inst, cp, k, self.hs, 1))

    def small_cap(self, cp, wght):
        """lowercase code point of the SC fonts: its capital drawn small (height 152/179, EA's own ratio)"""
        up = chr(cp).upper()
        if cp == 0xDF: return self.sharp_s(wght)
        if len(up) != 1 or up == chr(cp): return self.lower_scaled(cp, wght)
        u = ord(up); s, inst = self.pick(wght, u)
        if not s: return None
        k = self.cap_gfx / inst.cap; hk = k * self.hs
        adv_cap = inst.adv(u) * hk; adv_sc = adv_cap * SC_ADV
        top, low = inst.cap * 0.97, inst.cap * 0.02
        marks, under, base = [], [], []  # tone marks above the capital and a dot below keep their size, only move
        for c in inst.raw(u):
            y0, y1 = bounds([c])[1], bounds([c])[3]
            (marks if y0 >= top else under if y1 <= low else base).append(c)
        out = xform(base, lambda p: (p[0] * hk * SC_X + (adv_sc - adv_cap * SC_X) / 2, -p[1] * k * SC_H))
        for grp, dy in ((marks, self.cap_gfx * (1 - SC_H)), (under, 0.0)):  # y down: marks drop with the smaller capital
            if not grp: continue
            b = bounds(grp); mid = (b[0] + b[2]) / 2 * hk
            dx = adv_sc / 2 + (mid - adv_cap / 2) * SC_X - mid
            moved = xform(grp, lambda p: (p[0] * hk + dx, -p[1] * k + dy))
            out += self.squeeze(moved) if grp is marks else moved
        self.info[cp] = (s, u, hk * SC_ADV)
        return gfx_glyph(cp, round(adv_sc), self.finish(out))

    def lower_scaled(self, cp, wght):
        """lowercase without a one-letter capital (kra, Greek tonos+dialytika): lowercase scaled to the small-cap x-height"""
        s, inst = self.pick(wght, cp)
        if not s: return None
        k = self.cap_gfx / inst.cap; r = self.cap_gfx * SC_H / (inst.xh * k); hk = k * self.hs
        self.info[cp] = (s, cp, hk * r)
        return gfx_glyph(cp, round(inst.adv(cp) * hk * r), self.scaled(inst, cp, k * r, self.hs, 1))

    def sharp_s(self, wght):
        g = self.small_cap(ord('s'), wght); a = g['adv']  # two small-cap S
        self.info[0xDF] = self.info[ord('s')]
        return gfx_glyph(0xDF, 2 * a, g['contours'] + [(x + a, y, e) for x, y, e in g['contours']])

    def kerning(self, codes, wght):
        """GPOS pair kerning of the sources for the glyphs we emit -> [(code, code, GFx units)], most significant first"""
        table = {}
        for src in self.srcs:
            inst = src.at(wght); cs = [c for c in codes if self.info[c][0] is src]
            by_src = {}
            for c in cs: by_src.setdefault(self.info[c][1], []).append(c)
            names = [inst.cmap[u] for u in sorted(by_src)]; of = {n: u for n, u in zip(names, sorted(by_src))}
            for (n1, n2), v in inst.kern(names).items():
                for a in by_src[of[n1]]:
                    for b in by_src[of[n2]]:
                        table[(a, b)] = int(round(v * (self.info[a][2] + self.info[b][2]) / 2))  # small caps are squeezed
        return sorted(((a, b, v) for (a, b), v in table.items() if abs(v) >= KERN_MIN), key=lambda t: (-abs(t[2]), t[0], t[1]))[:KERN_MAX]


def make_font(ea, fid, prim, fall):
    m = Maker(ea, prim, fall, fid); glyphs = []
    w_up, w_low = SC_WEIGHT.get(fid) or (WEIGHT.get(fid),) * 2
    for cp in sorted({g['code'] for g in ea.glyphs} | set(VI)):
        if cp < 0x20: glyphs.append(gfx_glyph(cp, 0, [])); continue  # control slots, EA keeps them empty
        lower = KIND[fid] == SC and unicodedata.category(chr(cp)) == 'Ll'
        g = m.small_cap(cp, w_low) if lower else m.latin(cp, w_up)
        if g: glyphs.append(g)
    ea.glyphs = glyphs; ea.ascent, ea.descent, ea.leading = METRICS[fid]
    ea.kerning = sorted(m.kerning([g['code'] for g in glyphs if g['code'] in m.info], w_up), key=lambda t: (t[0], t[1]))
    return {'glyphs': len(glyphs), 'kerning': len(ea.kerning), 'fallback': sorted(set(m.fallbacks)), 'missing': sorted(set(m.missing))}


def make_cjk(ea):
    sp = ea.by_code().get(0x20); adv = sp['adv'] if sp else ea.nominal // 4
    ea.glyphs = [gfx_glyph(0x20, adv, [])]; ea.kerning = []


def main(ui, prim_path, fall_path, out):
    selftest()
    gfx = G.package_gfx(ui); head, tl = G.tags(gfx); prim, fall = Src(prim_path), Src(fall_path); new, report = [], {}
    for code, body, long in tl:
        if code == 1005:
            fid, fonts = G.compacted_fonts(body); f = fonts[0]; assert len(fonts) == 1
            kind = KIND[fid]
            if kind == KEEP: pass
            else:
                if kind == CJK: make_cjk(f); report[fid] = {'name': 'CJK emptied', 'glyphs': 1}
                else: report[fid] = make_font(f, fid, prim, fall)
                body = struct.pack('<H', fid) + f.write()
        new.append((code, body, long))
    G.write_package(G.build_gfx(head, new), out)
    Path(out).with_suffix('.build.json').write_text(json.dumps(report, indent=1, sort_keys=True))
    for fid, r in sorted(report.items()): print(fid, {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()})


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']: selftest()
    else: main(*sys.argv[1:5])
