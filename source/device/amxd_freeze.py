"""Write a frozen (single-file) Max for Live device.

A frozen .amxd carries its dependencies (here the jsui / js scripts) inside the file, so the
device works on its own wherever it is copied. The layout below is taken from a device that
Max 9 froze itself (DubFilter, 11 Dec 2026) and is checked byte-for-byte by
source/tests/test_freeze.py against that file:

  "ampf" <u32 LE 4> "aaaa"                device type: audio effect
  "meta" <u32 LE 4> <u32 LE 7>            7 = frozen (0 for a plain device)
  "ptch" <u32 LE n> container:
      "mx@c" <u32 BE 16> <u32 BE 0> <u32 BE dir_offset>
      file data, back to back: the patcher JSON first, then each dependency
      "dlst" <u32 BE size> then per file:
          "dire" <u32 BE size>
             "type" JSON | TEXT
             "fnam" name, NUL-terminated, padded with NULs to a multiple of 4
             "sz32" size   "of32" offset from the container start
             "vers" 0      "flag" 17 for the patcher, 0 for dependencies
             "mdat" modification time, seconds since 1904-01-01
  Every field is <tag> <u32 BE length including the 8-byte header> <value>; numbers are BE.
"""
import struct
import time

MAC_EPOCH = 2082844800          # seconds from 1904-01-01 to 1970-01-01


def _field(tag, value):
    return tag + struct.pack(">I", 8 + len(value)) + value


def _name(name):
    raw = name.encode("utf-8") + b"\0"
    return raw + b"\0" * (-len(raw) % 4)


def freeze(device_name, patcher_json, deps, mdat=None, device_type=b"aaaa"):
    """device_name: file name stored for the patcher (e.g. 'DubFilter.amxd').
    patcher_json: bytes of the patcher JSON as it would appear in a plain device's ptch chunk.
    deps: list of (file name, bytes) embedded as TEXT, in this order.
    mdat: one Mac timestamp or a list (one per file, patcher first); default now."""
    files = [(device_name, b"JSON", patcher_json, 17)] + [(n, b"TEXT", d, 0) for n, d in deps]
    if mdat is None:
        mdat = int(time.time()) + MAC_EPOCH
    stamps = mdat if isinstance(mdat, (list, tuple)) else [mdat] * len(files)
    body, entries, off = b"", b"", 16
    for (name, typ, data, flag), stamp in zip(files, stamps):
        entry = (_field(b"type", typ) + _field(b"fnam", _name(name)) +
                 _field(b"sz32", struct.pack(">I", len(data))) + _field(b"of32", struct.pack(">I", off)) +
                 _field(b"vers", struct.pack(">I", 0)) + _field(b"flag", struct.pack(">I", flag)) +
                 _field(b"mdat", struct.pack(">I", stamp & 0xFFFFFFFF)))
        entries += _field(b"dire", entry)
        body += data
        off += len(data)
    container = b"mx@c" + struct.pack(">III", 16, 0, off) + body + _field(b"dlst", entries)
    return (b"ampf" + struct.pack("<I", 4) + device_type + b"meta" + struct.pack("<I", 4) + struct.pack("<I", 7) +
            b"ptch" + struct.pack("<I", len(container)) + container)


def unfreeze(blob):
    """Inverse of freeze(): returns [(name, type, data, flag, mdat)] in container order."""
    assert blob[:4] == b"ampf" and blob[24:28] == b"ptch", "not an .amxd"
    p = blob[32:32 + struct.unpack("<I", blob[28:32])[0]]
    assert p[:4] == b"mx@c", "not frozen"
    d = p[struct.unpack(">I", p[12:16])[0]:]
    assert d[:4] == b"dlst"
    out, i, n = [], 8, struct.unpack(">I", d[4:8])[0]
    while i < n:
        size = struct.unpack(">I", d[i + 4:i + 8])[0]
        e, j, f = d[i + 8:i + size], 0, {}
        while j < len(e):
            ln = struct.unpack(">I", e[j + 4:j + 8])[0]
            f[e[j:j + 4]] = e[j + 8:j + ln]
            j += ln
        off, sz = struct.unpack(">I", f[b"of32"])[0], struct.unpack(">I", f[b"sz32"])[0]
        out.append((f[b"fnam"].split(b"\0")[0].decode("utf-8"), f[b"type"], p[off:off + sz],
                    struct.unpack(">I", f[b"flag"])[0], struct.unpack(">I", f[b"mdat"])[0]))
        i += size
    return out
