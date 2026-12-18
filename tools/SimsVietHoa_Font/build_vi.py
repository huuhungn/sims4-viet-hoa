"""Add Vietnamese letters to the stock Sims 4 UI fonts, built from EA's own glyph parts.

In this repository it is used only as a library by vi_marks.py, which runs it on the OFL glyphs of
SimsVietHoa_Font.package (no EA glyph is involved there).

Our own construction, no third-party glyphs: base letters and the grave/acute/circumflex/tilde/breve marks are cut
from EA's precomposed glyphs (à, Â, ã...), the hook above, horn and dot below are drawn here as tapered strokes
sized from each font's own accent stroke. Stock metrics and all EA kerning stay; new letters inherit the kerning of
their base letter. Usage: build_vi.py <stock UI.package> <out.package> [tone] [capital tone] [dot] [hook weight] [hook bowl] [dot gap] [small-caps dot] [small-caps dot gap] [tilde height] [tilde width] [tilde gap over ^/breve]
Scales enlarge the tone marks (and dot below) around their foot, for reading Vietnamese at game text sizes; with a
scale above 1 EA's own precomposed letters (á à ã é...) are rebuilt too, so every mark has one size. All 1 = v3.
"""
import re
import math, struct, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import gfxfont as G
from shapely.geometry import Polygon
from shapely.ops import unary_union

SCALE = {'tone': 1.0, 'tone_cap': 1.0, 'dot': 1.0, 'hook_weight': 1.0, 'hook_bowl': 1.0, 'dot_gap': 0.9,
         'dot_sc': None, 'dot_gap_sc': None, 'tilde_amp': 1.0, 'tilde_w': 1.0, 'tilde_stack_gap': 0.55, 'sc_fit': False, 'grave_circ': 0.12}  # main(); *_sc: small-caps fonts, None = same as the BentonSans value
EA_TONED = 'àáãèéìíòóõùúýÀÁÃÈÉÌÍÒÓÕÙÚÝ'  # EA draws these itself; rebuilt only when the tone scale is not 1
FONTS = ('The Sims Sans SC', 'The Sims Sans SC Bold', 'BentonSans Regular', 'BentonSans Medium', 'BentonSans Bold')
MARKS = {'grave': 'àÀ', 'acute': 'áÁ', 'circ': 'âÂ', 'tilde': 'ãÃ', 'breve': 'ăĂ'}
SRC = {'grave': '̀', 'acute': '́', 'circ': '̂', 'tilde': '̃', 'breve': '̆'}


# ---------- geometry helpers (font units, y grows down as in the GFx data) ----------
def flatten(c, step=4):
    x, y = c[0], c[1]; out = [(x, y)]
    for e in c[2]:
        if e[0] == 'H': x += e[1]
        elif e[0] == 'V': y += e[1]
        elif e[0] == 'L': x += e[1]; y += e[2]
        else:
            cx, cy = x + e[1], y + e[2]; ax, ay = cx + e[3], cy + e[4]
            for i in range(1, step):
                t = i / step; out.append(((1-t)**2*x + 2*(1-t)*t*cx + t*t*ax, (1-t)**2*y + 2*(1-t)*t*cy + t*t*ay))
            x, y = ax, ay
        out.append((x, y))
    return out


def bbox(contours):
    pts = [p for c in contours for p in flatten(c)]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]


def area(c):
    p = flatten(c); return sum(p[i][0]*p[i-1][1] - p[i-1][0]*p[i][1] for i in range(len(p))) / 2


def move(c, dx, dy): return (c[0] + round(dx), c[1] + round(dy), c[2])


def scale(c, sx, sy, ox, oy):
    """scale a contour about (ox, oy); edges are rounded, the closing gap is absorbed by the last edge"""
    x0 = round(ox + (c[0] - ox) * sx); y0 = round(oy + (c[1] - oy) * sy)
    fx, fy = c[0], c[1]; px, py = x0, y0; edges = []
    for e in c[2]:
        if e[0] == 'H': fx += e[1]
        elif e[0] == 'V': fy += e[1]
        elif e[0] == 'L': fx += e[1]; fy += e[2]
        else:
            cx, cy = fx + e[1], fy + e[2]; fx, fy = cx + e[3], cy + e[4]
            tcx, tcy = round(ox + (cx - ox) * sx), round(oy + (cy - oy) * sy)
            tx, ty = round(ox + (fx - ox) * sx), round(oy + (fy - oy) * sy)
            edges.append(('C', tcx - px, tcy - py, tx - tcx, ty - tcy)); px, py = tx, ty; continue
        tx, ty = round(ox + (fx - ox) * sx), round(oy + (fy - oy) * sy)
        edges.append(('L', tx - px, ty - py)); px, py = tx, ty
    return (x0, y0, [e for e in edges if any(e[1:])])


def from_points(pts, clockwise_like):
    """polygon points -> contour of line edges, winding matched to clockwise_like (sign of EA outer area)"""
    pts = [(round(x), round(y)) for x, y in pts]
    pts = [p for i, p in enumerate(pts) if p != pts[i - 1]]
    c = (pts[0][0], pts[0][1], [('L', b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])])
    if (area(c) > 0) != (clockwise_like > 0):
        pts = pts[::-1]; c = (pts[0][0], pts[0][1], [('L', b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])])
    return c


def stroke(path, widths):
    """tapered stroke polygon around a polyline; widths per point"""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n; w = widths[i] / 2
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


def qbez(p0, p1, p2, n=12):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]) for t in (i / n for i in range(n + 1))]


def poly(contours):
    """even-odd union of contours -> shapely geometry"""
    g = None
    for c in contours:
        p = Polygon(flatten(c, 8)).buffer(0)
        g = p if g is None else g.symmetric_difference(p)
    return g


# ---------- the builder ----------
class Builder:
    def __init__(self, font):
        self.f = font; self.g = font.by_code()
        self.sign = area(self.g[ord('o')]['contours'][0])  # EA outer-contour winding
        self.kern_base = {}
        # small caps have no descenders: tight two-line headings leave no room to lower the dot below there
        self.sc = max(bbox(self.parts(c))[3] for c in 'pg') < 10

    def parts(self, ch):
        return self.g[ord(ch)]['contours']

    def mark(self, kind, cap):
        """mark contours as EA placed them on a/A"""
        acc = self.parts(MARKS[kind][cap]); base = self.parts('aA'[cap])
        return [c for c in acc if c not in base]

    def stem(self):
        """accent stroke thickness: area / length of the acute"""
        b = bbox(self.mark('acute', 0)); length = math.hypot(b[2] - b[0], b[3] - b[1])
        return abs(area(self.mark('acute', 0)[0])) / length

    def anchor(self, base):
        """x where top marks centre: EA's circumflex centre when EA has that letter, else the base box centre"""
        for comp in (base + '̂',):
            import unicodedata
            pc = unicodedata.normalize('NFC', comp)
            if len(pc) == 1 and ord(pc) in self.g:
                b = bbox([c for c in self.parts(pc) if c not in self.parts(base)]); return (b[0] + b[2]) / 2
        b = bbox(self.parts(base)); return (b[0] + b[2]) / 2

    def top(self, contours): return bbox(contours)[1]

    def fit(self, group, gap):
        """stacked marks on a capital must not rise above EA's own tallest capital accent (Ă, Â...):
        first close part of the gap to the letter, then flatten the marks"""
        ceil = min(self.top(self.parts(c)) for c in 'ÀÁÂÃĂ' if ord(c) in self.g)
        over = ceil - self.top(group)
        if over <= 0: return group
        down = min(over, gap * 0.45); group = [move(c, 0, down) for c in group]
        b = bbox(group); over = ceil - b[1]
        if over <= 0: return group
        k = (b[3] - ceil) / (b[3] - b[1])
        return [scale(c, 1, k, 0, b[3]) for c in group]

    def hook(self, cap, size):
        """hook above: a question-mark curve drawn as a tapered stroke, height = size"""
        # hook_weight thickens the stroke toward the acute's wedge, hook_bowl opens the curl: both keep ả apart from á
        w = self.stem() * (0.85 if cap else 0.95) * SCALE['hook_weight']; r = size * 0.36 * SCALE['hook_bowl']
        arc = [(r * math.cos(a), -r * math.sin(a) - size + r) for a in [math.radians(170 - i * 14) for i in range(18)]]
        tail = qbez(arc[-1], (r * 0.1, -size + r * 2.0), (r * 0.05, 0))[1:]
        path = arc + tail
        widths = [w * (0.62 + 0.38 * math.sin(math.pi * min(1, i / (len(path) - 1) * 1.15))) for i in range(len(path))]
        return Polygon(stroke(path, widths)).buffer(0)

    def dot(self, cap):
        """dot below: the i tittle (BentonSans) or the period (small-caps fonts), as EA drew it"""
        i = self.parts('i')
        if len(i) > 1:
            d, k = min(i, key=lambda c: bbox([c])[1]), 0.85
        else:
            d, k = self.parts('.')[0], 0.8
        k *= SCALE['dot_sc'] if self.sc and SCALE['dot_sc'] is not None else SCALE['dot']
        b = bbox([d]); return scale(d, k, k, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2)

    def horn(self, base, cap):
        """horn: tapered stroke leaving the bowl's (o) or stem's (u) top right, cut where it enters the letter"""
        cs = self.parts(base); b = bbox(cs); h = b[3] - b[1]; w = self.stem() * (1.15 if cap else 1.1)
        if base in 'oO':
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; rx, ry = (b[2] - b[0]) / 2, h / 2
            a = math.radians(38); p0 = (cx + rx * math.cos(a) * 0.86, cy - ry * math.sin(a) * 0.86)
        else:
            p0 = (b[2] - w * 0.55, b[1] + w * 0.6)
        L = h * (0.3 if cap else 0.36)
        path = qbez(p0, (p0[0] + L * 0.75, p0[1] - L * 0.05), (p0[0] + L * 0.78, p0[1] - L * 0.72), 14)
        widths = [w * (1.0 - 0.25 * i / (len(path) - 1)) for i in range(len(path))]
        hp = Polygon(stroke(path, widths)).buffer(0)
        return hp.difference(poly(cs).buffer(0.5))  # touch the letter, never overlap it (even-odd safe)

    def geom_to_contours(self, geom):
        out = []
        for p in getattr(geom, 'geoms', [geom]):
            if p.is_empty: continue
            out.append(from_points(list(p.exterior.coords)[:-1], self.sign))
            for hole in p.interiors: out.append(from_points(list(hole.coords)[:-1], -self.sign))
        return out

    def place_top(self, mark, base_cs, cx, gap, below_top=None):
        b = bbox(mark); top = self.top(base_cs) if below_top is None else below_top
        return [move(c, cx - (b[0] + b[2]) / 2, top - gap - b[3]) for c in mark]

    def compose(self, ch):
        import unicodedata
        d = unicodedata.normalize('NFD', ch); base, marks = d[0], d[1:]
        cap = base.isupper()
        horn = '̛' in marks; dotb = '̣' in marks
        marks = marks.replace('̛', '').replace('̣', '')
        letter = 'ı' if base == 'i' and marks else base
        cs = list(self.parts(letter)); adv = self.g[ord(base)]['adv']
        cx = self.anchor(base) if base not in 'iı' else (bbox(cs)[0] + bbox(cs)[2]) / 2
        # EA's gap between letter and mark, from its own à / À
        ref = self.mark('grave', cap); gap = self.top(self.parts('aA'[cap])) - bbox(ref)[3]
        mark_h = bbox(ref)[3] - bbox(ref)[1]
        # one mark height for every letter, as EA does (á ó ú share it): taken from a/A, not from each
        # letter's own top, whose overshoot (o) or flat top (u) made marks bob up and down along a line
        ref_top = self.top(self.parts('aA'[cap]))
        top_cs = cs
        if horn:
            hc = self.geom_to_contours(self.horn(base, cap)); cs = cs + hc
            hb = bbox(hc); adv = max(adv, round(hb[2] + (adv - bbox(self.parts(base))[2]) * 0.6))
        if dotb:
            dt = self.dot(cap); db = bbox([dt]); bb = bbox(self.parts(base))
            low = bbox(self.parts('oO'[cap]))[3]  # one depth for every dot below (round-bottom overshoot)
            # dot_gap: gap under the letter in units of EA's mark gap; 0.9 fused with the letter at tooltip sizes
            dot_gap = SCALE['dot_gap_sc'] if self.sc and SCALE['dot_gap_sc'] is not None else SCALE['dot_gap']
            x = cx - (db[0] + db[2]) / 2; y = low + gap * dot_gap - db[1]
            if bb[3] > gap:  # letter with a tail (y): dot just under the baseline, right of the tail
                y = gap * dot_gap - db[1]; tail = poly(self.parts(base))
                while poly([move(dt, x, y)]).buffer(gap * 0.6).intersects(tail): x += 2
            # never deeper than this font's own p/g (or its line box, for small caps without descenders): a dot
            # hanging lower sits on the next line's tone marks in tight UI lines; shrink it from its top instead
            floor = max(bbox(self.parts(c))[3] for c in 'pg')
            floor = floor if floor > gap else self.f.descent
            db = bbox([dt]); h = db[3] - db[1]
            if db[3] + y > floor:
                if bb[3] <= gap:  # first lift it toward the letter, but not closer than 1.2 mark gaps
                    y = min(y, max(low + gap * 1.2, floor - h) - db[1])
                room = floor - (db[1] + y)
                # shrink at most 20%: a smaller dot turns faint at UI sizes, so it may then pass the floor a little
                k = max(0.8, room / h) if room > 0 else 1
                if k < 1: dt = scale(dt, k, k, (db[0] + db[2]) / 2, db[1])
            cs = cs + [move(dt, x, y)]
        if not marks: return cs, adv
        first = marks[0]
        if first in '̂̆':  # circumflex / breve, then maybe a tone mark
            kind = 'circ' if first == '̂' else 'breve'
            m = self.mark(kind, cap); stack = len(marks) > 1
            if stack and cap:  # keep stacked capitals low: flatten the first mark
                mb = bbox(m); m = [scale(c, 1, 0.78, 0, mb[3]) for c in m]
            mc = self.place_top(m, top_cs, cx, gap * (0.8 if stack and cap else 1), ref_top)
            if not stack: return cs + mc, adv
            tone = marks[1]; mb = bbox(mc); k = 0.8 if cap else 0.9
            t = self.tone(tone, cap, k, mark_h)
            tb = bbox(t)
            if kind == 'circ' and tone != '̃':  # Vietnamese style: acute/grave/hook beside the circumflex, right
                xk = SCALE['grave_circ'] if tone == '̀' else 0.12  # a grave leans away from the circumflex: start it nearer the apex
                dx = mb[2] - (mb[2] - mb[0]) * xk - tb[0]; dy = (mb[1] + (mb[3] - mb[1]) * 0.42) - tb[3]
            else:  # tilde over circumflex, any tone over breve: stacked
                dx = (mb[0] + mb[2]) / 2 - (tb[0] + tb[2]) / 2
                dy = mb[1] - gap * (SCALE['tilde_stack_gap'] if tone == '̃' else 0.55) - tb[3]
            group = mc + [move(c, dx, dy) for c in t]
            if tone == '̃' and not cap and (SCALE['tilde_amp'], SCALE['tilde_w'], SCALE['tilde_stack_gap']) != (1, 1, 0.55):  # a taller tilde must not make the stack (and the line box) taller than before
                t0 = self.mark('tilde', cap); b0 = bbox(t0); k0 = k * self.tone_scale(cap)
                top0 = mb[1] - gap * 0.55 - (b0[3] - b0[1]) * k0
                gb = bbox(group)
                if gb[1] < top0:
                    ky = (gb[3] - top0) / (gb[3] - gb[1]); group = [scale(c, 1, ky, 0, gb[3]) for c in group]
            # small caps: lower case is capital-shaped, so its stacks keep under the capital ceiling too, or ỗ hits a comma above
            return cs + (self.fit(group, gap) if cap or (self.sc and SCALE['sc_fit']) else group), adv
        t = self.tone(first, cap, 1, mark_h)
        if first in '̀́̃' and ord(unicodedata.normalize('NFC', base + first)) in self.g and self.tone_scale(cap) == 1 and (first != '̃' or (SCALE['tilde_amp'], SCALE['tilde_w']) == (1, 1)):
            ea = self.parts(unicodedata.normalize('NFC', base + first))  # EA already drew this pair: same position
            return cs + [c for c in ea if c not in self.parts(base)], adv
        if first in '̀́':  # keep EA's left/right lean of grave/acute relative to the centre
            ref_m = self.mark('grave' if first == '̀' else 'acute', cap); rb = bbox(ref_m)
            shift = (rb[0] + rb[2]) / 2 - self.anchor('aA'[cap])
        else: shift = 0
        return cs + self.place_top(t, top_cs, cx + shift, gap, ref_top), adv

    def tone_scale(self, cap): return SCALE['tone_cap' if cap else 'tone']

    def tone(self, mark, cap, k, mark_h):
        k *= self.tone_scale(cap)  # bigger marks keep their foot where EA put it: they grow up and out
        if mark == '̉':
            h = mark_h * k * (1.0 if not cap else 0.95)
            hc = self.geom_to_contours(self.hook(cap, h)); b = bbox(hc); s = h / (b[3] - b[1])
            return [scale(c, s, s, (b[0] + b[2]) / 2, b[3]) for c in hc]  # same height as EA's grave
        kind = {'̀': 'grave', '́': 'acute', '̃': 'tilde'}[mark]
        m = self.mark(kind, cap)
        # EA's tilde is a wide, flat wave (about 2.7:1): at UI sizes it reads as a bar, so it can be made taller and narrower
        # lower case only: capitals have no room above them, and EA's capital tilde is already taller
        kx, ky = (k * SCALE['tilde_w'], k * SCALE['tilde_amp']) if kind == 'tilde' and not cap else (k, k)
        if (kx, ky) != (1, 1):
            b = bbox(m); m = [scale(c, kx, ky, (b[0] + b[2]) / 2, b[3]) for c in m]
        return m

    def add(self, ch):
        cs, adv = self.compose(ch)
        self.f.glyphs.append({'code': ord(ch), 'adv': adv, 'bbox': [round(v) for v in bbox(cs)], 'contours': cs})
        import unicodedata
        self.kern_base[ord(ch)] = ord(unicodedata.normalize('NFD', ch)[0])


VI = 'ĂăÂâĐđÊêÔôƠơƯư' + ''.join(chr(c) for c in range(0x1EA0, 0x1EFA)) + 'ĨĩŨũ'


BOLD = re.compile(r'Bold|Medium')


def build(font):
    import unicodedata
    b = Builder(font); have = set(b.g); added = []
    rebuild = ''.join(dict.fromkeys((EA_TONED if SCALE['tone'] != 1 or SCALE['tone_cap'] != 1 else '') +
                                    ('ãõĩũ' if (SCALE['tilde_amp'], SCALE['tilde_w']) != (1, 1) else '')))
    for ch in VI + rebuild:
        if ord(ch) in have:
            if ch not in rebuild: continue
            font.glyphs = [g for g in font.glyphs if g['code'] != ord(ch)]  # EA's own kerning for it stays
        b.add(ch); added.append(ch)
    # kerning: new letters inherit their base letter's pairs (EA kerning kept as is)
    pairs = {(a, c): v for a, c, v in font.kerning}
    base = lambda x: b.kern_base.get(x, x)
    new = set()
    codes = [g['code'] for g in font.glyphs]
    by_first = {}
    for (a, c), v in pairs.items(): by_first.setdefault(a, []).append((c, v))
    for x in codes:
        for y in codes:
            if x in b.kern_base or y in b.kern_base:
                v = pairs.get((base(x), base(y)))
                if v is not None and (x, y) not in pairs: new.add((x, y, v))
    font.kerning = sorted(font.kerning + sorted(new))  # GFx keeps kerning sorted by pair
    font.glyphs.sort(key=lambda g: g['code'])  # GFx looks glyphs up by code: keep the table sorted
    # line box: raise the ascent to the tallest glyph so stacked capital marks (Ấ Ầ...) are not clipped;
    # descent only grows if a new letter goes below EA's own lowest glyph
    tops = [-bbox(g['contours'])[1] for g in font.glyphs if g['contours'] and chr(g['code']) in added]
    old_lo = max((bbox(g['contours'])[3] for g in font.glyphs if g['contours'] and chr(g['code']) not in added), default=0)
    # the dot below hangs past the line box like EA's own p/g do: it must not make the line taller
    new_lo = max((bbox(g['contours'])[3] for g in font.glyphs
                  if g['contours'] and chr(g['code']) in added and '̣' not in unicodedata.normalize('NFD', chr(g['code']))),
                 default=0)
    if not BOLD.search(font.name): return added, len(new)  # owner 12-13: only the bold faces get a taller line box
    font.ascent = max(font.ascent, max(tops, default=0))
    if new_lo > max(old_lo, font.descent): font.descent = new_lo
    return added, len(new)


def main(src, out, tone='1', tone_cap='1', dot='1', hook_weight='1', hook_bowl='1', dot_gap='0.9', dot_sc=None,
         dot_gap_sc=None, tilde_amp='1', tilde_w='1', tilde_stack_gap='0.55', sc_fit='0', grave_circ='0.12'):
    SCALE.update(tone=float(tone), tone_cap=float(tone_cap), dot=float(dot), hook_weight=float(hook_weight),
                 hook_bowl=float(hook_bowl), dot_gap=float(dot_gap), dot_sc=dot_sc and float(dot_sc),
                 dot_gap_sc=dot_gap_sc and float(dot_gap_sc), tilde_amp=float(tilde_amp), tilde_w=float(tilde_w),
                 tilde_stack_gap=float(tilde_stack_gap), sc_fit=sc_fit == '1', grave_circ=float(grave_circ))
    gfx = G.package_gfx(src); head, tl = G.tags(gfx); new_tags = []
    for code, body, long in tl:
        if code == 1005:
            fid, fonts = G.compacted_fonts(body)
            for f in fonts:
                if f.name in FONTS:
                    added, nk = build(f); print(f'{f.name}: +{len(added)} glyphs, +{nk} kerning pairs, ascent {f.ascent} descent {f.descent}')
            body = struct.pack('<H', fid) + b''.join(f.write() for f in fonts)
        new_tags.append((code, body, long))
    G.write_package(G.build_gfx(head, new_tags), out)


if __name__ == '__main__':
    main(*sys.argv[1:16])
