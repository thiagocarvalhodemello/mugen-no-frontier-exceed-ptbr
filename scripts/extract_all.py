"""Extract all translatable strings from Mugen no Frontier Exceed (NDS, Japan) into work/extracted/*.json."""

import json
import os
import re
import struct
import ndspy.rom
import ndspy.lz10

ROM_PATH = "Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds"
OUT_DIR = "work/extracted"


def list_folder(folder, prefix=""):
    res = []
    for i, name in enumerate(folder.files):
        res.append((prefix + name, folder.firstID + i))
    for sn, sf in folder.folders:
        res.extend(list_folder(sf, prefix + sn + "/"))
    return res


def dec_be32_ror2(data: bytes) -> bytes:
    out = bytearray(len(data))
    n4 = len(data) // 4
    for i in range(n4):
        w = struct.unpack_from(">I", data, i * 4)[0]
        w = ((w >> 2) | ((w & 3) << 30)) & 0xFFFFFFFF
        struct.pack_into(">I", out, i * 4, w)
    if len(data) % 4:
        out[n4 * 4 :] = data[n4 * 4 :]
    return bytes(out)


def read_cstr(buf: bytes, off: int, max_len: int | None = None) -> str:
    end = buf.find(b"\x00", off) if max_len is None else buf.find(b"\x00", off, off + max_len)
    if end == -1:
        end = len(buf) if max_len is None else off + max_len
    return buf[off:end].decode("cp932")


def has_jp(s: str) -> bool:
    return any(ord(c) >= 0x80 for c in s)


_DEBUG_PREFIXES = (
    "cfShow", "ymSetCell", "STARTCF_", "SCE", "GM_ENT", "ES_ENT",
    "BarrierMes", "BarrierLost", "PipeLock", "PiratesCheck", "PiratesDip",
    "PiratesArr", "SnowMelt", "*****", "@@@@@", "●●●●", "■■■■",
    "ＰＣ：", "●", "■", "★", "☆", "\t", "--------------------------------",
    "ワープ", "ロケーションテロップ", "scene", "Statue", "Coffin",
)
_DEBUG_SUBSTRS = (
    "cfShow", "ymSetCell", "マクロ", "スレッド", "アロケート", "オブジェ",
    "コリジョン", "シナリオカウンタ", "id = ", "rot = ", "デバッグ",
    "ダミーセーブ", "常駐エフェクト", "エフェクト配置", "イベント配置",
    "アニメ取得", "座標取得", "サイズ調整", "向き調整", "位置調整",
    "表示優先度変更", "宝箱配置", "宝箱未取得", "宝箱開いてる",
    "セーブポイント配置", "イベント起動条件", "ボタン押し", "マップジャンプ",
    "マップ書き替え", "エリア開始イベント", "会話可能設定", "破壊可能設定",
    "押し可能設定", "不可視設定", "操作可能 (PC)", "メニュー操作可能",
    "移動でスクロールしない", "元の曲", "各領域情報", "振動SE停止",
    "管理領域", "と入れ替え", "にセット", "あんたそっちに向いてる",
    "隣接", "時計回り", "反時計回り", "現在の向き", "向かせたい",
    "マップロック会話イベント", "出現位置修正", "死亡チェック",
    "処理停止", "キャラ移動", "カットイン終わり", "ウェイトフレーム",
    "SE・ボイス", "ループ再生", "特殊攻撃は未実装", "オートスキル",
    "ラスト演出", "ボイス再生", "ボイス幅", "ボイス番号", "ターゲットを",
    "体追加", "攻撃回", "常時発動精神", "精神1使用", "精神2使用", "精神3使用",
    "発動エフェクト", "HP分岐", "HP自動回復", "自動回復", "自己修復",
    "●●●●", "××××", "&&", "から来た\u3000", "からの戻り\u3000",
    "最後の要素をセット", "足りないパーツを設置", "フラグ立ってない",
    "演出見終わって", "分岐1 HP", "分岐2 HP", "分岐3 HP",
)


def is_debug_str(s: str) -> bool:
    if any(t in s for t in ("<w>", "<n>", "<s>", "<c1>", "<c2>", "<c7>", "<cf>", "<f")):
        return False
    if s.startswith(_DEBUG_PREFIXES):
        return True
    if any(sub in s for sub in _DEBUG_SUBSTRS):
        return True
    if re.search(r"^[A-Za-z0-9_]+\u3000", s):
        return True
    return False


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    outer = ndspy.rom.NintendoDSRom.fromFile(ROM_PATH)
    inner = ndspy.rom.NintendoDSRom(outer.getFileByName("data.srl"))
    all_files = sorted(list_folder(inner.filenames), key=lambda x: x[0])

    summary = {}

    # 1. msg.bin
    msg = inner.getFileByName("sys/JA/msg.bin")
    p0 = struct.unpack_from("<I", msg, 0)[0]
    n_main = p0 // 4
    p1 = struct.unpack_from("<I", msg, 4)[0]
    n_sub = (p1 - p0) // 4
    msg_items = []
    for k in range(1, n_main):
        p = struct.unpack_from("<I", msg, k * 4)[0]
        s = read_cstr(msg, p)
        msg_items.append({"id": f"main_{k:03d}", "jp": s, "max_bytes": None, "max_line_chars": 38})
    for k in range(n_sub):
        p = struct.unpack_from("<I", msg, p0 + k * 4)[0]
        s = read_cstr(msg, p)
        msg_items.append({"id": f"sub_{k:03d}", "jp": s, "max_bytes": None, "max_line_chars": 38})
    with open(f"{OUT_DIR}/msg.json", "w", encoding="utf-8") as f:
        json.dump(msg_items, f, ensure_ascii=False, indent=2)
    summary["msg.json"] = len(msg_items)

    # 2. pcparam.dat
    d = inner.getFileByName("sys/JA/pcparam.dat")
    h, r, c = struct.unpack_from("<HHI", d, 0)
    pc_items = []
    for i in range(c):
        rec = d[h + i * r : h + (i + 1) * r]
        sn = read_cstr(rec, 0x01, 18)
        fn = read_cstr(rec, 0x13, 35)
        if has_jp(sn):
            pc_items.append({"id": f"pc_{i:02d}_short", "rec": i, "field": "short", "jp": sn, "max_bytes": 17})
        if has_jp(fn):
            pc_items.append({"id": f"pc_{i:02d}_full", "rec": i, "field": "full", "jp": fn, "max_bytes": 34})
    with open(f"{OUT_DIR}/pcparam.json", "w", encoding="utf-8") as f:
        json.dump(pc_items, f, ensure_ascii=False, indent=2)
    summary["pcparam.json"] = len(pc_items)

    # 3. enparam.dat (deduplicated)
    d = inner.getFileByName("sys/JA/enparam.dat")
    h, r, c = struct.unpack_from("<HHI", d, 0)
    seen = {}
    en_items = []
    for i in range(c):
        rec = d[h + i * r : h + (i + 1) * r]
        nm = read_cstr(rec, 0x02, 34)
        if has_jp(nm) and nm not in seen:
            seen[nm] = len(en_items)
            en_items.append({"id": f"en_{len(en_items):03d}", "jp": nm, "max_bytes": 33})
    with open(f"{OUT_DIR}/enparam.json", "w", encoding="utf-8") as f:
        json.dump(en_items, f, ensure_ascii=False, indent=2)
    summary["enparam.json"] = len(en_items)

    # 4. skill.dat
    d = inner.getFileByName("sys/JA/skill.dat")
    h, r, c = struct.unpack_from("<HHI", d, 0)
    sk_items = []
    for i in range(c):
        rec = d[h + i * r : h + (i + 1) * r]
        nm = read_cstr(rec, 0x01, 32)
        ds = read_cstr(rec, 0x21, 128)
        if has_jp(nm):
            sk_items.append({"id": f"skill_{i:02d}_name", "rec": i, "field": "name", "jp": nm, "max_bytes": 31})
        if has_jp(ds):
            sk_items.append({"id": f"skill_{i:02d}_desc", "rec": i, "field": "desc", "jp": ds, "max_bytes": 127, "max_line_chars": 38})
    with open(f"{OUT_DIR}/skill.json", "w", encoding="utf-8") as f:
        json.dump(sk_items, f, ensure_ascii=False, indent=2)
    summary["skill.json"] = len(sk_items)

    # 5. spirit.dat
    d = inner.getFileByName("sys/JA/spirit.dat")
    h, r, c = struct.unpack_from("<HHI", d, 0)
    sp_items = []
    for i in range(c):
        rec = d[h + i * r : h + (i + 1) * r]
        nm = read_cstr(rec, 0x01, 8)
        ds = read_cstr(rec, 0x09, 82)
        if has_jp(nm):
            sp_items.append({"id": f"spirit_{i:02d}_name", "rec": i, "field": "name", "jp": nm, "max_bytes": 7})
        if has_jp(ds):
            sp_items.append({"id": f"spirit_{i:02d}_desc", "rec": i, "field": "desc", "jp": ds, "max_bytes": 81, "max_line_chars": 38})
    with open(f"{OUT_DIR}/spirit.json", "w", encoding="utf-8") as f:
        json.dump(sp_items, f, ensure_ascii=False, indent=2)
    summary["spirit.json"] = len(sp_items)

    # 6. itemname.bin
    it = inner.getFileByName("sys/JA/itemname.bin")
    it_items = []
    for i in range(len(it) // 146):
        rec = it[i * 146 : (i + 1) * 146]
        nm = read_cstr(rec, 0x00, 18)
        ds = read_cstr(rec, 0x12, 128)
        if has_jp(nm):
            it_items.append({"id": f"item_{i:03d}_name", "rec": i, "field": "name", "jp": nm, "max_bytes": 17})
        if has_jp(ds):
            it_items.append({"id": f"item_{i:03d}_desc", "rec": i, "field": "desc", "jp": ds, "max_bytes": 127, "max_line_chars": 38})
    with open(f"{OUT_DIR}/itemname.json", "w", encoding="utf-8") as f:
        json.dump(it_items, f, ensure_ascii=False, indent=2)
    summary["itemname.json"] = len(it_items)

    # 7. battle/dat/JA/*.dat (deduplicated with min max_bytes)
    bdat_map = {}  # jp -> min_max_bytes
    bdat_order = []
    for p, fid in all_files:
        if p.startswith("battle/dat/JA/"):
            d = inner.files[fid]
            h, r, c = struct.unpack_from("<HHI", d, 0)
            if r == 380:
                slots = [(0x00, 25), (0x1A, 81)]
            elif r == 416:
                slots = [(0x00, 25), (0x1A, 121)]
            elif r == 148:
                slots = [(0x00, 27), (0x1C, 101)]
            elif r == 124:
                slots = [(0x00, 27), (0x1C, 81)]
            else:
                raise ValueError(f"Unexpected battle/dat rec size {r} in {p}")
            for i in range(c):
                rec = d[h + i * r : h + (i + 1) * r]
                for soff, smax in slots:
                    s = read_cstr(rec, soff, smax + 1)
                    if has_jp(s):
                        if s not in bdat_map:
                            bdat_map[s] = smax
                            bdat_order.append(s)
                        else:
                            bdat_map[s] = min(bdat_map[s], smax)
    bdat_items = [
        {"id": f"bdat_{idx:04d}", "jp": s, "max_bytes": bdat_map[s], "max_line_chars": 38}
        for idx, s in enumerate(bdat_order)
    ]
    with open(f"{OUT_DIR}/battle_dat.json", "w", encoding="utf-8") as f:
        json.dump(bdat_items, f, ensure_ascii=False, indent=2)
    summary["battle_dat.json"] = len(bdat_items)

    # 8. cf/sys/JA/shopdata.pk (deduplicated)
    shop = ndspy.lz10.decompress(inner.getFileByName("cf/sys/JA/shopdata.pk"))
    o0, s0 = struct.unpack_from("<II", shop, 4)
    sub0 = shop[o0 : o0 + s0]
    cnt_s = struct.unpack_from("<H", sub0, 0)[0]
    shop_seen = set()
    shop_items = []
    for i in range(cnt_s):
        rec = sub0[2 + i * 64 : 2 + (i + 1) * 64]
        nm = read_cstr(rec, 0x20, 32)
        if has_jp(nm) and nm not in shop_seen:
            shop_seen.add(nm)
            shop_items.append({"id": f"shop_{len(shop_items):02d}", "jp": nm, "max_bytes": 31})
    with open(f"{OUT_DIR}/shopdata.json", "w", encoding="utf-8") as f:
        json.dump(shop_items, f, ensure_ascii=False, indent=2)
    summary["shopdata.json"] = len(shop_items)

    # 9. tuto/JA/*.dat
    tuto_items = []
    d0 = inner.getFileByName("tuto/JA/000.dat")
    h, r, c = struct.unpack_from("<HHI", d0, 0)
    for i in range(c):
        rec = d0[h + i * r : h + (i + 1) * r]
        cat = read_cstr(rec, 0x04, 36)
        if has_jp(cat):
            tuto_items.append({"id": f"tuto_000_r{i:02d}_cat", "file": "tuto/JA/000.dat", "rec": i, "off": 0x04, "jp": cat, "max_bytes": 35})
        for j in range(10):
            toff = 0x2C + j * 0x24
            top = read_cstr(rec, toff, 36)
            if has_jp(top):
                tuto_items.append({"id": f"tuto_000_r{i:02d}_t{j:02d}", "file": "tuto/JA/000.dat", "rec": i, "off": toff, "jp": top, "max_bytes": 35})
    for p, fid in all_files:
        if p.startswith("tuto/JA/") and p != "tuto/JA/000.dat":
            dd = inner.files[fid]
            h, r, c = struct.unpack_from("<HHI", dd, 0)
            bn = os.path.basename(p).replace(".dat", "")
            for i in range(c):
                rec = dd[h + i * r : h + (i + 1) * r]
                txt = read_cstr(rec, 0x02, 1026)
                if has_jp(txt):
                    tuto_items.append({"id": f"tuto_{bn}_p{i:02d}", "file": p, "rec": i, "off": 0x02, "jp": txt, "max_bytes": 1025, "max_line_chars": 38})
    with open(f"{OUT_DIR}/tuto.json", "w", encoding="utf-8") as f:
        json.dump(tuto_items, f, ensure_ascii=False, indent=2)
    summary["tuto.json"] = len(tuto_items)

    # 10. tev/JA/*.tev (sequential per file, slot at 7 + sl*87: col0 42B, col1 42B, meta 3B)
    tev_items = []
    for p, fid in all_files:
        if p.startswith("tev/JA/"):
            dec = ndspy.lz10.decompress(inner.files[fid])
            o1, s1 = struct.unpack_from("<II", dec, 12)
            sub1 = dec[o1 : o1 + s1]
            h, r, c = struct.unpack_from("<HHI", sub1, 0)
            bn = os.path.basename(p).replace(".tev", "")
            for i in range(c):
                rec = sub1[h + i * r : h + (i + 1) * r]
                for sl in range(12):
                    slot_off = 7 + sl * 87
                    col0 = read_cstr(rec, slot_off, 42)
                    col1 = read_cstr(rec, slot_off + 42, 42)
                    xtile = rec[slot_off + 86]
                    if col0 not in ("", "0", "1") and has_jp(col0):
                        tev_items.append({
                            "id": f"tev_{bn}_r{i:02d}_s{sl:02d}_c0",
                            "file": p, "rec": i, "slot": sl, "col": 0, "xtile": xtile,
                            "jp": col0, "max_bytes": 41, "max_line_chars": 40
                        })
                    if col1 not in ("", "0", "1") and has_jp(col1):
                        tev_items.append({
                            "id": f"tev_{bn}_r{i:02d}_s{sl:02d}",
                            "file": p, "rec": i, "slot": sl, "col": 1, "xtile": xtile,
                            "jp": col1, "max_bytes": 41, "max_line_chars": 40
                        })
    with open(f"{OUT_DIR}/tev.json", "w", encoding="utf-8") as f:
        json.dump(tev_items, f, ensure_ascii=False, indent=2)
    summary["tev.json"] = len(tev_items)

    # 11. sb/js and sb/cs (sequential unique by first appearance)
    filtered_debug = set()
    for label, pref, out_name in [
        ("js", "sb/js/JA/", "sb_js.json"),
        ("cs", "sb/cs/JA/", "sb_cs.json"),
    ]:
        seen_s = set()
        items = []
        for p, fid in all_files:
            if p.startswith(pref):
                d = inner.files[fid]
                hdr = struct.unpack_from("<4sHH14I", d, 0)
                off, next_off = hdr[3 + 4], hdr[3 + 5]
                rel, cnt, _ = struct.unpack_from("<III", d, off)
                if cnt == 0:
                    continue
                offs = [struct.unpack_from("<H", d, off + rel + k * 2)[0] for k in range(cnt)]
                sbase = off + rel + offs[0]
                dec = dec_be32_ror2(d[sbase:next_off])
                for k in range(cnt):
                    so = offs[k] - offs[0]
                    end = dec.find(b"\x00", so)
                    s = dec[so:end].decode("cp932")
                    if not has_jp(s) or s in seen_s:
                        continue
                    seen_s.add(s)
                    if is_debug_str(s):
                        filtered_debug.add(s)
                    else:
                        items.append({
                            "id": f"sb_{label}_{len(items):05d}",
                            "first_file": p,
                            "jp": s,
                            "max_bytes": None,
                            "max_line_chars": 38,
                        })
        with open(f"{OUT_DIR}/{out_name}", "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        summary[out_name] = len(items)

    with open(f"{OUT_DIR}/sb_filtered_debug.json", "w", encoding="utf-8") as f:
        json.dump(sorted(filtered_debug), f, ensure_ascii=False, indent=2)
    summary["sb_filtered_debug.json"] = len(filtered_debug)

    # 12. banner
    banner = outer.iconBanner
    b_txt = banner[0x240 : 0x240 + 0x100].decode("utf-16le").rstrip("\x00")
    banner_items = [{"id": "banner_title", "jp": b_txt, "max_bytes": None}]
    with open(f"{OUT_DIR}/banner.json", "w", encoding="utf-8") as f:
        json.dump(banner_items, f, ensure_ascii=False, indent=2)
    summary["banner.json"] = 1

    print("=== Extraction Summary ===")
    total = 0
    for k, v in summary.items():
        print(f"  {k:26s}: {v:6,d}")
        if k != "sb_filtered_debug.json":
            total += v
    print(f"  {'TOTAL TRANSLATABLE':26s}: {total:6,d}")


if __name__ == "__main__":
    main()
