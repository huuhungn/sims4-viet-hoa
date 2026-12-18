"""Read and write Scaleform GFx compacted fonts (tag 1005) in the Sims 4 gfxfontlib.

Format from JPEXS FFDec (types/gfx/*): font = name\0, u16 flags, u16 nominalSize, s16 ascent, descent, leading,
u32 numGlyphs, u32 glyphBytesLen, glyph bytes, glyph info (u16 code, s16 advance, u32 offset from font start),
UI30 kerning count, kerning (u16, u16, s16). Glyph = SI15 bbox[4], UI15 contours; contour = SI15 x, y,
UI30 edges<<1 | isRef; edges are a little-endian bit stream: 4-bit type, then signed fields.
"""
import struct, sys, zlib

import dbpf as etc  # DBPF read_index / read_resource

T, I = 0x62ECC59A, 0x5C7CB2846F0FCA7A
# edge type -> (kind, bits per field); kind H/V = 1 field, L = 2, C = 4
EDGES = {0: ('H', 12), 1: ('H', 20), 2: ('V', 12), 3: ('V', 20), 4: ('L', 6), 5: ('L', 10), 6: ('L', 14), 7: ('L', 18),
         8: ('C', 5), 9: ('C', 7), 10: ('C', 9), 11: ('C', 11), 12: ('C', 13), 13: ('C', 15), 14: ('C', 17), 15: ('C', 19)}
NF = {'H': 1, 'V': 1, 'L': 2, 'C': 4}


def package_gfx(path):
    with open(path, 'rb') as f:
        for typ, inst, pos, size, c in list(etc.read_index(f)):
            if typ == T and inst == I: return etc.read_resource(f, pos, size, c)


class R:
    def __init__(s, b, p=0): s.b, s.p = b, p
    def u8(s): v = s.b[s.p]; s.p += 1; return v
    def u16(s): v, = struct.unpack_from('<H', s.b, s.p); s.p += 2; return v
    def s16(s): v, = struct.unpack_from('<h', s.b, s.p); s.p += 2; return v
    def u32(s): v, = struct.unpack_from('<I', s.b, s.p); s.p += 4; return v
    def ui30(s):
        t = s.u8(); n = t & 3; v = t >> 2
        for i in range(n): v |= s.u8() << (6 + 8 * i)
        return v
    def si15(s):
        t = s.u8()
        if t >= 128: t -= 256
        if not t & 1: return t >> 1
        t2 = s.u8()
        if t2 >= 128: t2 -= 256
        return ((t >> 1) & 0x7F) | (t2 << 7)
    def ui15(s):
        t = s.u8()
        if not t & 1: return t >> 1
        return (t >> 1) | (s.u8() << 7)
    def cstr(s):
        e = s.b.index(0, s.p); v = s.b[s.p:e].decode('latin-1'); s.p = e + 1; return v


class W:
    def __init__(s): s.b = bytearray()
    def u8(s, v): s.b.append(v & 0xFF)
    def u16(s, v): s.b += struct.pack('<H', v & 0xFFFF)
    def s16(s, v): s.b += struct.pack('<h', v)
    def u32(s, v): s.b += struct.pack('<I', v)
    def ui30(s, v):
        n = 0 if v < 1 << 6 else 1 if v < 1 << 14 else 2 if v < 1 << 22 else 3
        x = (v << 2) | n
        for i in range(n + 1): s.u8(x >> (8 * i))
    def si15(s, v):
        if -64 <= v < 64: s.u8(v << 1)
        else: s.u8(((v & 0x7F) << 1) | 1); s.u8(v >> 7)
    def ui15(s, v):
        if v < 128: s.u8(v << 1)
        else: s.u8(((v & 0x7F) << 1) | 1); s.u8(v >> 7)


def sx(v, n): return v - (1 << n) if v & (1 << (n - 1)) else v


def read_edge(r):
    t = r.b[r.p] & 0xF; kind, bits = EDGES[t]
    size = (4 + NF[kind] * bits + 7) // 8
    v = int.from_bytes(r.b[r.p:r.p + size], 'little') >> 4; r.p += size
    f = []
    for _ in range(NF[kind]): f.append(sx(v & ((1 << bits) - 1), bits)); v >>= bits
    return (kind, *f)


def fits(vals, bits): return all(-(1 << (bits - 1)) <= x < (1 << (bits - 1)) for x in vals)


def write_edge(w, e):
    kind, vals = e[0], e[1:]
    for t, (k, bits) in EDGES.items():
        if k == kind and fits(vals, bits): break
    else: raise ValueError(f'edge too big {e}')
    v, sh = t, 4
    for x in vals: v |= (x & ((1 << bits) - 1)) << sh; sh += bits
    w.b += v.to_bytes((sh + 7) // 8, 'little')


class Font:
    """glyphs: list of dict(code, adv, bbox, contours=[(x, y, [edges])]) in file order."""

    @classmethod
    def parse(cls, b, start):
        r = R(b, start); f = cls()
        f.name = r.cstr(); f.flags = r.u16(); f.nominal = r.u16()
        f.ascent, f.descent, f.leading = r.s16(), r.s16(), r.s16()
        n = r.u32(); gl = r.u32(); r.p += gl
        info = [(r.u16(), r.s16(), r.u32()) for _ in range(n)]
        f.kerning = [(r.u16(), r.u16(), r.s16()) for _ in range(r.ui30())]
        end = r.p; f.glyphs = []
        for code, adv, off in info:
            g = R(b, start + off); bbox = [g.si15() for _ in range(4)]; cont = []
            for _ in range(g.ui15()):
                x, y = g.si15(), g.si15(); ne = g.ui30()
                e = R(b, start + (ne >> 1)) if ne & 1 else g
                if ne & 1: ne = e.ui30()
                cont.append((x, y, [read_edge(e) for _ in range(ne >> 1)]))
            f.glyphs.append({'code': code, 'adv': adv, 'bbox': bbox, 'contours': cont})
        return f, end

    def write(self):
        head = W(); head.b += self.name.encode('latin-1') + b'\0'
        head.u16(self.flags); head.u16(self.nominal)
        for v in (self.ascent, self.descent, self.leading): head.s16(v)
        head.u32(len(self.glyphs))
        base = len(head.b) + 4; gb = W(); offs = []
        for g in self.glyphs:
            offs.append(base + len(gb.b))
            for v in g['bbox']: gb.si15(v)
            gb.ui15(len(g['contours']))
            for x, y, edges in g['contours']:
                gb.si15(x); gb.si15(y); gb.ui30(len(edges) << 1)
                for e in edges: write_edge(gb, e)
        head.u32(len(gb.b)); head.b += gb.b
        for g, o in zip(self.glyphs, offs): head.u16(g['code']); head.s16(g['adv']); head.u32(o)
        head.ui30(len(self.kerning))
        for a, c, v in self.kerning: head.u16(a); head.u16(c); head.s16(v)
        return bytes(head.b)

    def by_code(self): return {g['code']: g for g in self.glyphs}


def tags(gfx):
    """-> (header bytes, [(code, body)])  with gfx uncompressed."""
    if gfx[:3] == b'CFX': gfx = b'GFX' + gfx[3:8] + zlib.decompress(gfx[8:])
    assert gfx[:3] == b'GFX'
    nbits = gfx[8] >> 3; pos = 8 + (5 + 4 * nbits + 7) // 8 + 4
    head, out = gfx[:pos], []
    while pos < len(gfx):
        cl, = struct.unpack_from('<H', gfx, pos); pos += 2
        code, ln = cl >> 6, cl & 0x3F
        if ln == 0x3F: ln, = struct.unpack_from('<I', gfx, pos); pos += 4
        out.append((code, gfx[pos:pos + ln], cl & 0x3F == 0x3F)); pos += ln
        if code == 0: break
    return head, out


def compacted_fonts(body):
    """tag 1005 body -> (font id, [Font])"""
    fid, = struct.unpack_from('<H', body); p = 2; fonts = []
    while p < len(body):
        f, p = Font.parse(body, p)
        # glyph offsets are relative to the font start: Font.parse used absolute start, fix below
        fonts.append(f)
    return fid, fonts


def build_gfx(head, tag_list):
    parts = [head]
    for code, body, long in tag_list:  # keep each tag's short/long header form as read
        if len(body) < 0x3F and not long: parts.append(struct.pack('<H', (code << 6) | len(body)) + body)
        else: parts.append(struct.pack('<HI', (code << 6) | 0x3F, len(body)) + body)
    out = bytearray(b''.join(parts)); struct.pack_into('<I', out, 4, len(out))
    return bytes(out)


def write_package(gfx, path):
    """minimal DBPF 2.1 package with the one gfxfontlib resource (zlib), as gfxsplice.py"""
    data = zlib.compress(gfx, 9); idx_off = 96 + len(data)
    hdr = bytearray(96); hdr[0:4] = b'DBPF'
    struct.pack_into('<II', hdr, 4, 2, 1); struct.pack_into('<I', hdr, 36, 1); struct.pack_into('<I', hdr, 44, 36)
    struct.pack_into('<I', hdr, 60, 3); struct.pack_into('<Q', hdr, 64, idx_off)
    idx = struct.pack('<IIIIIIIIHH', 0, T, 0, I >> 32, I & 0xFFFFFFFF, 96, len(data) | 0x80000000, len(gfx), 0x5A42, 1)
    open(path, 'wb').write(bytes(hdr) + data + idx)
    assert package_gfx(path) == gfx
