"""Build the pt-BR patched ROM from the clean Japanese ROM + work/translated/*.json."""

import glob
import json
import os
import struct
import sys

import ndspy.lz10
import ndspy.rom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_font import parse_nftr, patch_nftr
from patch_graphics import patch_mengra, patch_newtitle, patch_sysfont
from ptbr_codec import encode_ptbr

SRC = "Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds"
OUT = "build/Mugen no Frontier Exceed - Super Robot Taisen OG Saga (PT-BR).nds"

stats = {}


def bump(k, n=1):
    stats[k] = stats.get(k, 0) + n


# ---------------------------------------------------------------- load translations
by_id = {}      # id -> pt
jp_of = {}      # id -> jp
for bpath in glob.glob("work/batches/*.json"):
    if os.path.basename(bpath).startswith("_"):
        continue
    batch = json.load(open(bpath, encoding="utf-8"))
    tpath = os.path.join("work/translated", os.path.basename(bpath))
    trans = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else {}
    for it in batch["items"]:
        jp_of[it["id"]] = it["jp"]
        if it["id"] in trans and trans[it["id"]].strip():
            by_id[it["id"]] = trans[it["id"]]


def jp_map(prefix):
    return {jp_of[i]: by_id[i] for i in by_id if i.startswith(prefix)}


MAP_EN = jp_map("en_")
MAP_BDAT = jp_map("bdat_")
MAP_SHOP = jp_map("shop_")
MAP_SB = {**jp_map("sb_js_"), **jp_map("sb_cs_")}

# ---------------------------------------------------------------- helpers


def list_folder(folder, prefix=""):
    res = []
    for i, name in enumerate(folder.files):
        res.append((prefix + name, folder.firstID + i))
    for sn, sf in folder.folders:
        res.extend(list_folder(sf, prefix + sn + "/"))
    return res


def read_cstr(buf, off, maxlen):
    end = buf.find(b"\x00", off, off + maxlen)
    if end == -1:
        end = off + maxlen
    return bytes(buf[off:end]).decode("cp932")


def put_slot(buf: bytearray, off: int, slot_len: int, pt: str, key: str):
    enc = encode_ptbr(pt)
    if len(enc) > slot_len - 1:
        raise ValueError(f"{key}: {len(enc)} bytes > slot {slot_len - 1}: {pt!r}")
    buf[off:off + slot_len] = enc + b"\x00" * (slot_len - len(enc))
    bump("fixed_slots")


def ror2_dec(data):
    out = bytearray(len(data))
    for i in range(len(data) // 4):
        w = struct.unpack_from(">I", data, i * 4)[0]
        struct.pack_into(">I", out, i * 4, ((w >> 2) | ((w & 3) << 30)) & 0xFFFFFFFF)
    if len(data) % 4:
        out[(len(data) // 4) * 4:] = data[(len(data) // 4) * 4:]
    return bytes(out)


def rol2_enc(data):
    assert len(data) % 4 == 0
    out = bytearray(len(data))
    for i in range(len(data) // 4):
        w = struct.unpack_from(">I", data, i * 4)[0]
        struct.pack_into(">I", out, i * 4, ((w << 2) | (w >> 30)) & 0xFFFFFFFF)
    return bytes(out)


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


# ---------------------------------------------------------------- per-format patchers


def patch_msg(data: bytes) -> bytes:
    p0 = struct.unpack_from("<I", data, 0)[0]
    n_main = p0 // 4
    n_sub = (struct.unpack_from("<I", data, 4)[0] - p0) // 4
    strings = []  # (kind, idx, bytes)
    for k in range(1, n_main):
        p = struct.unpack_from("<I", data, k * 4)[0]
        raw = data[p:data.find(b"\x00", p)]
        key = f"main_{k:03d}"
        if key in by_id:
            raw = encode_ptbr(by_id[key]); bump("msg")
        strings.append(("m", k, raw))
    for k in range(n_sub):
        p = struct.unpack_from("<I", data, p0 + k * 4)[0]
        raw = data[p:data.find(b"\x00", p)]
        key = f"sub_{k:03d}"
        if key in by_id:
            raw = encode_ptbr(by_id[key]); bump("msg")
        strings.append(("s", k, raw))
    head = bytearray(p0 + n_sub * 4)
    struct.pack_into("<I", head, 0, p0)
    body = bytearray()
    base = len(head)
    for kind, k, raw in strings:
        pos = base + len(body)
        if kind == "m":
            struct.pack_into("<I", head, k * 4, pos)
        else:
            struct.pack_into("<I", head, p0 + k * 4, pos)
        body += raw + b"\x00"
        while len(body) % 4:
            body += b"\x00"
    return bytes(head + body)


def patch_dat_records(data, slots_fn, key_fn):
    buf = bytearray(data)
    h, r, c = struct.unpack_from("<HHI", buf, 0)
    for i in range(c):
        base = h + i * r
        for off, ln, field in slots_fn(r):
            pt = key_fn(i, field, read_cstr(buf, base + off, ln))
            if pt is not None:
                put_slot(buf, base + off, ln, pt, f"rec{i}.{field}")
    return bytes(buf)


def patch_sb(data: bytes) -> bytes:
    hdr = list(struct.unpack_from("<13I", data, 8))
    off, nxt = hdr[4], hdr[5]
    rel, cnt, esz = struct.unpack_from("<III", data, off)
    if cnt == 0:
        return data
    assert rel == 12 and esz == 2
    offs = [struct.unpack_from("<H", data, off + rel + k * 2)[0] for k in range(cnt)]
    sbase = off + rel + offs[0]
    dec = ror2_dec(data[sbase:nxt])
    changed = False
    blob = bytearray()
    new_offs = []
    for k in range(cnt):
        so = offs[k] - offs[0]
        raw = dec[so:dec.find(b"\x00", so)]
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            s = None
        if s is not None and s in MAP_SB:
            raw = encode_ptbr(MAP_SB[s]); changed = True; bump("sb_strings")
        new_offs.append(offs[0] + len(blob))
        blob += raw + b"\x00"
    if not changed:
        return data
    while len(blob) % 4:
        blob += b"\x00"
    assert max(new_offs) < 0x10000, "sb u16 offset overflow"
    sec = bytearray(struct.pack("<III", rel, cnt, esz))
    sec += b"".join(struct.pack("<H", o) for o in new_offs)
    sec += data[off + rel + cnt * 2: sbase]  # any original gap before strings
    assert len(sec) == rel + offs[0]
    sec += rol2_enc(bytes(blob))
    while (off + len(sec)) % 4:
        sec += b"\x00"
    delta = len(sec) - (nxt - off)
    new = bytearray(data[:off]) + sec + data[nxt:]
    for i in range(5, 13):
        if hdr[i]:
            hdr[i] += delta
    struct.pack_into("<13I", new, 8, *hdr)
    while len(new) % 512:
        new += b"\x00"
    bump("sb_files")
    return bytes(new)


# ---------------------------------------------------------------- main


def main():
    os.makedirs("build", exist_ok=True)
    outer = ndspy.rom.NintendoDSRom.fromFile(SRC)
    inner = ndspy.rom.NintendoDSRom(outer.getFileByName("data.srl"))
    files = list_folder(inner.filenames)
    fid_of = dict(files)

    def setf(path, data):
        inner.files[fid_of[path]] = data

    patched_nftr = patch_nftr(inner.getFileByName("sys/kanji.NFTR"))
    setf("sys/kanji.NFTR", patched_nftr)
    _, cwdh_off, _, _, _, code_to_glyph = parse_nftr(patched_nftr)

    def nftr_px_width(pt: str) -> int:
        raw = encode_ptbr(pt)
        w, idx = 0, 0
        while idx < len(raw):
            b = raw[idx]
            if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and idx + 1 < len(raw):
                code = (b << 8) | raw[idx + 1]
                idx += 2
            else:
                code = b
                idx += 1
            g = code_to_glyph.get(code)
            w += struct.unpack_from("<bBB", patched_nftr, cwdh_off + g * 3)[2] if g is not None else 6
        return w

    setf("sys/JA/msg.bin", patch_msg(inner.getFileByName("sys/JA/msg.bin")))

    setf("sys/JA/pcparam.dat", patch_dat_records(
        inner.getFileByName("sys/JA/pcparam.dat"),
        lambda r: [(0x01, 18, "short"), (0x13, 35, "full")],
        lambda i, f, jp: by_id.get(f"pc_{i:02d}_{f}")))
    setf("sys/JA/enparam.dat", patch_dat_records(
        inner.getFileByName("sys/JA/enparam.dat"),
        lambda r: [(0x02, 34, "name")],
        lambda i, f, jp: MAP_EN.get(jp)))
    setf("sys/JA/skill.dat", patch_dat_records(
        inner.getFileByName("sys/JA/skill.dat"),
        lambda r: [(0x01, 32, "name"), (0x21, 128, "desc")],
        lambda i, f, jp: by_id.get(f"skill_{i:02d}_{f}")))
    setf("sys/JA/spirit.dat", patch_dat_records(
        inner.getFileByName("sys/JA/spirit.dat"),
        lambda r: [(0x01, 8, "name"), (0x09, 82, "desc")],
        lambda i, f, jp: by_id.get(f"spirit_{i:02d}_{f}")))

    it = bytearray(inner.getFileByName("sys/JA/itemname.bin"))
    for i in range(len(it) // 146):
        for off, ln, f in [(0x00, 18, "name"), (0x12, 128, "desc")]:
            pt = by_id.get(f"item_{i:03d}_{f}")
            if pt is not None:
                put_slot(it, i * 146 + off, ln, pt, f"item{i}.{f}")
    setf("sys/JA/itemname.bin", bytes(it))

    bslots = {380: [(0x00, 26, "a"), (0x1A, 82, "b")], 416: [(0x00, 26, "a"), (0x1A, 122, "b")],
              148: [(0x00, 28, "a"), (0x1C, 102, "b")], 124: [(0x00, 28, "a"), (0x1C, 82, "b")]}
    for p, fid in files:
        if p.startswith("battle/dat/JA/"):
            inner.files[fid] = patch_dat_records(inner.files[fid], lambda r: bslots[r],
                                                 lambda i, f, jp: MAP_BDAT.get(jp))

    # shopdata
    shop = bytearray(ndspy.lz10.decompress(inner.getFileByName("cf/sys/JA/shopdata.pk")))
    o0, _ = struct.unpack_from("<II", shop, 4)
    cnt_s = struct.unpack_from("<H", shop, o0)[0]
    for i in range(cnt_s):
        base = o0 + 2 + i * 64
        pt = MAP_SHOP.get(read_cstr(shop, base + 0x20, 32))
        if pt is not None:
            put_slot(shop, base + 0x20, 32, pt, f"shop{i}")
    comp = ndspy.lz10.compress(bytes(shop))
    assert ndspy.lz10.decompress(comp) == bytes(shop)
    setf("cf/sys/JA/shopdata.pk", comp)

    # tuto
    for p, fid in files:
        if not p.startswith("tuto/JA/"):
            continue
        buf = bytearray(inner.files[fid])
        h, r, c = struct.unpack_from("<HHI", buf, 0)
        bn = os.path.basename(p)[:-4]
        for i in range(c):
            base = h + i * r
            if bn == "000":
                slots = [(0x04, 36, f"tuto_000_r{i:02d}_cat")] + \
                        [(0x2C + j * 0x24, 36, f"tuto_000_r{i:02d}_t{j:02d}") for j in range(10)]
            else:
                slots = [(0x02, 1026, f"tuto_{bn}_p{i:02d}")]
            for off, ln, key in slots:
                if key in by_id:
                    put_slot(buf, base + off, ln, by_id[key], key)
        inner.files[fid] = bytes(buf)

    # tev
    for p, fid in files:
        if not p.startswith("tev/JA/"):
            continue
        dec = bytearray(ndspy.lz10.decompress(inner.files[fid]))
        o1, _ = struct.unpack_from("<II", dec, 12)
        h, r, c = struct.unpack_from("<HHI", dec, o1)
        bn = os.path.basename(p)[:-4]
        for i in range(c):
            rec_base = o1 + h + i * r
            c1_slots = []
            for sl in range(12):
                slot_off = rec_base + 7 + sl * 87
                key_c0 = f"tev_{bn}_r{i:02d}_s{sl:02d}_c0"
                key_c1 = f"tev_{bn}_r{i:02d}_s{sl:02d}"
                orig_xt = dec[slot_off + 86]
                has_c0 = key_c0 in by_id
                has_c1 = key_c1 in by_id
                if has_c0:
                    put_slot(dec, slot_off, 42, by_id[key_c0], key_c0)
                if has_c1:
                    put_slot(dec, slot_off + 42, 42, by_id[key_c1], key_c1)
                    if orig_xt < 0x10:
                        c1_slots.append((slot_off, orig_xt, nftr_px_width(by_id[key_c1])))
                if has_c0 and not has_c1 and orig_xt == 0x10:
                    assert nftr_px_width(by_id[key_c0]) <= 248, f"{key_c0} exceeds 248px"
                if has_c0 and has_c1:
                    w0 = nftr_px_width(by_id[key_c0])
                    w1 = nftr_px_width(by_id[key_c1])
                    new_xt = orig_xt
                    if 8 + orig_xt * 8 + w1 > 252:
                        new_xt = min(orig_xt, max((w0 + 15) // 8, (240 - w1) // 8))
                        dec[slot_off + 86] = new_xt
                    assert 8 + w0 + 4 <= 8 + new_xt * 8, f"{key_c0}/{key_c1} overlap: w0={w0}, xt={new_xt}"
                    assert 8 + new_xt * 8 + w1 <= 252, f"{key_c1} overflow: w1={w1}, xt={new_xt}"
            if c1_slots:
                max_w = max(w for _, _, w in c1_slots)
                orig_xt = c1_slots[0][1]
                new_xt = min(orig_xt, max(0, (240 - max_w) // 8))
                assert 8 + new_xt * 8 + max_w <= 248, f"tev_{bn}_r{i:02d} overflow: max_w={max_w}, xt={new_xt}"
                for slot_off, _, _ in c1_slots:
                    dec[slot_off + 86] = new_xt
        comp = ndspy.lz10.compress(bytes(dec))
        assert ndspy.lz10.decompress(comp) == bytes(dec)
        inner.files[fid] = comp

    # graphics (title buttons, party HUD names, battle tabs & names)
    setf("sys/newtitle.pk", patch_newtitle(inner.getFileByName("sys/newtitle.pk"))); bump("gfx_files")
    setf("sys/sysfont.pk", patch_sysfont(inner.getFileByName("sys/sysfont.pk"))); bump("gfx_files")
    setf("battle/sys/mengra.pk", patch_mengra(inner.getFileByName("battle/sys/mengra.pk"))); bump("gfx_files")

    # sb scripts
    for p, fid in files:
        if p.startswith("sb/js/JA/") or p.startswith("sb/cs/JA/"):
            inner.files[fid] = patch_sb(inner.files[fid])

    # repack
    outer.setFileByName("data.srl", inner.save())

    # banner
    bn = bytearray(outer.iconBanner)
    title = by_id.get("banner_title", "Mugen no Frontier EXCEED\nSuper Robot Wars OG Saga\nBandai Namco Games")
    enc = title.encode("utf-16le")[:0xFE]
    for lang in range(6):
        o = 0x240 + lang * 0x100
        bn[o:o + 0x100] = enc + b"\x00" * (0x100 - len(enc))
    struct.pack_into("<H", bn, 2, crc16(bytes(bn[0x20:0x840])))
    outer.iconBanner = bytes(bn)

    outer.saveToFile(OUT)
    print("Built", OUT, os.path.getsize(OUT), "bytes")
    print("Translations loaded:", len(by_id), "/", len(jp_of))
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
