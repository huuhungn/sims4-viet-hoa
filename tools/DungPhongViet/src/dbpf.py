"""DBPF 2.1 reader (read_index, read_resource, refpack), copied from the translation hub extract_tuning_context.py."""
import struct
import zlib


def read_index(f):
    """Yield (type, instance, offset, size, compression) for every live resource of a DBPF 2.1 package."""
    head = f.read(96)
    if head[:4] != b'DBPF' or struct.unpack_from('<II', head, 4) != (2, 1):
        raise ValueError('not a DBPF 2.1 package')
    count, pos_low = struct.unpack_from('<II', head, 36)
    pos_high = struct.unpack_from('<I', head, 64)[0]
    f.seek(pos_high or pos_low)
    flags = struct.unpack('<I', f.read(4))[0]
    const = [struct.unpack('<I', f.read(4))[0] if flags & bit else None for bit in (1, 2, 4)]
    for _ in range(count):
        typ, _group, inst_ex = (c if c is not None else struct.unpack('<I', f.read(4))[0] for c in const)
        inst, pos, size, _usize = struct.unpack('<IIII', f.read(16))
        comp = struct.unpack('<HH', f.read(4))[0] if size & 0x80000000 else 0
        if comp == 0xFFE0:  # deleted entry
            continue
        yield typ, inst_ex << 32 | inst, pos, size & 0x7FFFFFFF, comp


def read_resource(f, pos, size, comp):
    f.seek(pos)
    raw = f.read(size)
    if comp == 0:
        return raw
    if comp == 0x5A42:
        return zlib.decompress(raw)
    if comp in (0xFFFF, 0xFFFE):
        return refpack(raw)
    return None


def refpack(b):
    """Decompress EA RefPack (QFS), used by most string tables."""
    if b[1] != 0xFB:
        raise ValueError('not RefPack data')
    width = 4 if b[0] & 0x80 else 3
    size = int.from_bytes(b[2:2 + width], 'big')
    i = 2 + width
    out = bytearray()
    while i < len(b) and len(out) < size:
        c0 = b[i]
        if c0 <= 0x7F:
            c1 = b[i + 1]; i += 2
            plain, n, off = c0 & 3, ((c0 & 0x1C) >> 2) + 3, ((c0 & 0x60) << 3) + c1
        elif c0 <= 0xBF:
            c1, c2 = b[i + 1], b[i + 2]; i += 3
            plain, n, off = c1 >> 6, (c0 & 0x3F) + 4, ((c1 & 0x3F) << 8) + c2
        elif c0 <= 0xDF:
            c1, c2, c3 = b[i + 1], b[i + 2], b[i + 3]; i += 4
            plain, n, off = c0 & 3, ((c0 & 0x0C) << 6) + c3 + 5, ((c0 & 0x10) << 12) + (c1 << 8) + c2
        else:
            i += 1
            plain, n, off = (((c0 & 0x1F) << 2) + 4 if c0 <= 0xFB else c0 & 3), 0, 0
        out += b[i:i + plain]
        i += plain
        for _ in range(n):  # byte by byte: the copy may overlap its own output
            out.append(out[-1 - off])
    return bytes(out)
