"""Checks Add-Manifest.ps1 without the library it uses: reads the files and computes every hash again.

  python tools/PlumbBuddy/test_manifest.py                    synthetic release, run by CI
  python tools/PlumbBuddy/test_manifest.py <release> <out>    a real run of Add-Manifest.ps1
"""
import hashlib, json, pathlib, re, struct, subprocess, sys, tempfile, zipfile, zlib
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).parent
MANIFEST, STBL = 0x7DF2169C, 0x220557DA
FILES = {'SimsVietHoa': 'Mods/SimsVietHoa.package', 'SimsVietHoa_Font': 'Mods/SimsVietHoa_Font.package',
         'SimsVietHoa_SaveText': 'TuyChon/SimsVietHoa_SaveText/SimsVietHoa_SaveText.ts4script'}


def read_package(path):
    data = path.read_bytes()
    assert data[:4] == b'DBPF'
    count, = struct.unpack_from('<I', data, 0x24)
    pos, = struct.unpack_from('<Q', data, 0x40)
    flags, = struct.unpack_from('<I', data, pos)
    pos += 4
    fixed = {}
    for bit in range(3):
        if flags >> bit & 1:
            fixed[bit], = struct.unpack_from('<I', data, pos)
            pos += 4
    out = {}
    for _ in range(count):
        key = []
        for bit in range(4):
            if bit in fixed:
                key.append(fixed[bit])
            else:
                key.append(struct.unpack_from('<I', data, pos)[0])
                pos += 4
        offset, size, full, kind, _ = struct.unpack_from('<IIIHH', data, pos)
        pos += 16
        body = data[offset:offset + (size & 0x7FFFFFFF)]
        assert kind in (0, 0x5A42), hex(kind)
        body = zlib.decompress(body) if kind else body
        assert len(body) == full
        out[key[0], key[1], key[2] << 32 | key[3]] = body
    assert len(out) == count, 'duplicate keys'
    return out


def write_package(path, resources):
    head, index = bytearray(96), struct.pack('<I', 0)
    body = b''
    for (t, g, i), data in resources.items():
        packed = zlib.compress(data)
        index += struct.pack('<IIIIIIIHH', t, g, i >> 32, i & 0xFFFFFFFF, 96 + len(body), len(packed) | 0x80000000, len(data), 0x5A42, 1)
        body += packed
    head[:4] = b'DBPF'
    struct.pack_into('<II', head, 4, 2, 1)
    struct.pack_into('<I', head, 0x24, len(resources))
    struct.pack_into('<I', head, 0x2C, len(index))
    struct.pack_into('<I', head, 0x3C, 3)
    struct.pack_into('<Q', head, 0x40, 96 + len(body))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(head) + body + index)


def package_hash(resources):
    h = hashlib.sha256()
    for (t, g, i), body in sorted(resources.items()):
        h.update(struct.pack('<QII', i, t, g) + body)
    return h.hexdigest()


def texts(root, name):
    node = root.find(f"*[@n='{name}']")
    return [] if node is None else [x.text for x in node.iter('T')]


def check(source, out, version, replaced):
    hashes = json.loads((out / 'manifest-hashes.json').read_text())
    xml = {}
    for key in ('SimsVietHoa_Font', 'SimsVietHoa'):
        before, after = read_package(source / FILES[key]), read_package(out / FILES[key])
        extra = set(after) - set(before)
        assert len(extra) == 1 and all(after[k] == before[k] for k in before), f'{key}: a resource changed'
        (t, g, i), = extra
        name = f'huuhungn:{key}_manifest'
        f = 0xCBF29CE484222325
        for b in name.lower().encode():
            f = f * 0x100000001B3 % 2 ** 64 ^ b
        assert (t, g, i) == (MANIFEST, 0x80000000, f | 1 << 63), 'manifest key'
        root = ET.fromstring(after[t, g, i].decode('utf-8-sig'))
        assert root.get('n') == name and int(root.get('s')) == i
        own = package_hash(before)
        assert root.find("T[@n='hash']").text == own == hashes[key][0], f'{key}: hash'
        assert root.find("T[@n='version']").text == version
        assert len(texts(root, 'hash_resource_keys')) == len(before)
        assert texts(root, 'exclusivities') == [f'huuhungn:{key}']
        assert texts(root, 'subsumed_hashes') == replaced.get(key, []) == hashes[key][1:]
        xml[key] = root
    root = xml['SimsVietHoa']
    assert texts(root, 'repurposed_languages') == ['en-US', 'vi-VN']
    assert hashes['SimsVietHoa_Font'][0] in texts(root, 'required_mods'), 'the text package must ask for this font'

    key = 'SimsVietHoa_SaveText'
    with zipfile.ZipFile(source / FILES[key]) as a, zipfile.ZipFile(out / FILES[key]) as b:
        manifest, = set(b.namelist()) - set(a.namelist())
        assert manifest == 'llamalogic.modfilemanifest.yml' or manifest.endswith('/llamalogic.modfilemanifest.yml')
        assert b.testzip() is None and all(a.read(n) == b.read(n) for n in a.namelist())
        h = hashlib.sha256()
        for e in sorted(a.infolist(), key=lambda e: e.filename.encode('utf-16-be')):
            h.update(e.filename.encode() + struct.pack('<I', e.CRC))
        yml = b.read(manifest).decode('utf-8-sig')
        assert h.hexdigest() == hashes[key][0] and re.search(r'^hash: .?' + h.hexdigest(), yml, re.M), 'script hash'
        assert all(x in yml for x in replaced.get(key, []))


    listed = dict(reversed(line.split('  ', 1)) for line in (out / 'SHA256SUMS.txt').read_text().splitlines())
    assert listed.keys() == dict(reversed(line.split('  ', 1)) for line in (source / 'SHA256SUMS.txt').read_text().splitlines()).keys()
    assert all(hashlib.sha256((out / name).read_bytes()).hexdigest() == sha for name, sha in listed.items()), 'SHA256SUMS.txt'


def run(source, out, version, *more, check=True):
    return subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'Add-Manifest.ps1'), '-Source', str(source), '-Out', str(out), '-Version', version, *more],
                          check=check, stdout=subprocess.PIPE, stderr=None if check else subprocess.PIPE, text=True, encoding='utf-8')


def synthetic(folder, word):
    write_package(folder / FILES['SimsVietHoa'], {(STBL, 0x80000000, n): f'{word} {n}'.encode() * 40 for n in (7, 0xFFEEDDCCBBAA0099, 3)})
    write_package(folder / FILES['SimsVietHoa_Font'], {(0x276CA4B9, 0, 5): word.encode() * 99, (0x62E94D38, 0, 1): b'x'})
    path = folder / FILES['SimsVietHoa_SaveText']
    path.parent.mkdir(parents=True)
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('vi_savetext/__init__.pyc', word)
        z.writestr('vi_savetext/texts.pyc', word * 2)
    (folder / 'SHA256SUMS.txt').write_text(''.join(f'{hashlib.sha256((folder / f).read_bytes()).hexdigest()}  {f}\n' for f in FILES.values()))


if __name__ == '__main__':
    if len(sys.argv) == 3:
        source, out = map(pathlib.Path, sys.argv[1:])
        hashes = json.loads((out / 'manifest-hashes.json').read_text())
        version = ET.fromstring(next(b for k, b in read_package(out / FILES['SimsVietHoa']).items() if k[0] == MANIFEST).decode('utf-8-sig')).find("T[@n='version']").text
        check(source, out, version, {k: v[1:] for k, v in hashes.items()})
        print('PASS', version, {k: len(v) - 1 for k, v in hashes.items()})
    else:
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            synthetic(t / 'a', 'one'), synthetic(t / 'b', 'two')
            run(t / 'a', t / 'a2', '2026.12.25')
            check(t / 'a', t / 'a2', '2026.12.25', {})
            first = json.loads((t / 'a2/manifest-hashes.json').read_text())
            run(t / 'b', t / 'b2', '2027.01.02.1', '-Earlier', str(t / 'a2/manifest-hashes.json'))
            check(t / 'b', t / 'b2', '2027.01.02.1', first)
            # Nothing changed since the last release: a file must not replace itself, or PlumbBuddy reports it as two builds.
            run(t / 'a', t / 'a4', '2026.12.26', '-Earlier', str(t / 'a2/manifest-hashes.json'))
            check(t / 'a', t / 'a4', '2026.12.26', {})
            # Relative paths follow the current folder, not the one PowerShell started in.
            subprocess.run(['pwsh', '-NoProfile', '-Command', f"Set-Location '{t}'; & '{(HERE / 'Add-Manifest.ps1').resolve()}' -Source a -Out rel/ -Version 2026.12.25"],
                           check=True, stdout=subprocess.DEVNULL)
            check(t / 'a', t / 'rel', '2026.12.25', {})
            # A run that fails leaves no folder with the final name; a wrong -Earlier file is refused.
            (t / 'b' / FILES['SimsVietHoa_SaveText']).unlink()
            (t / 'wrong.json').write_text('{"SimsVietHoa": null, "SimsVietHoa_Font": null, "SimsVietHoa_SaveText": null}')
            for out, source, more, why in (('bad1', 'b', (), 'SaveText'), ('bad2', 'a', ('-Earlier', str(t / 'wrong.json')), 'is not a manifest-hashes')):
                r = run(t / source, t / out, '2026.12.25', *more, check=False)
                assert r.returncode and why in r.stderr + r.stdout and not (t / out).exists(), (out, r.stderr)
            assert not (t / 'bad2.partial').exists()
            # A build made from files that already carry a manifest replaces it and keeps the same content hash.
            run(t / 'a2', t / 'a3', '2026.12.25')
            assert json.loads((t / 'a3/manifest-hashes.json').read_text()) == first, 'the old manifest was hashed too'
        print('PASS')
