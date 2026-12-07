"""Split extracted manifests into ordered translation batches in work/batches/."""

import json
import os
import re

EXTRACTED_DIR = "work/extracted"
BATCH_DIR = "work/batches"
TAG_RE = re.compile(r"(<(?:n|w|s|cf|c\d+|f\d+|%s)>|%[sd]|%\d+d)")


def extract_tags(s: str) -> list[str]:
    return TAG_RE.findall(s)


def enrich_item(item: dict) -> dict:
    return {
        "id": item["id"],
        "jp": item["jp"],
        "max_bytes": item.get("max_bytes"),
        "max_line_chars": item.get("max_line_chars"),
        "tags": extract_tags(item["jp"]),
    }


def write_batch(name: str, tier: str, desc: str, items: list[dict]):
    path = os.path.join(BATCH_DIR, f"{name}.json")
    payload = {
        "batch": name,
        "tier": tier,
        "description": desc,
        "items": [enrich_item(x) for x in items],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def main():
    os.makedirs(BATCH_DIR, exist_ok=True)
    manifest = []

    def add_chunks(prefix: str, tier: str, desc: str, src_file: str, chunk_size: int):
        data = json.load(open(os.path.join(EXTRACTED_DIR, src_file), encoding="utf-8"))
        if len(data) <= chunk_size:
            bname = prefix
            write_batch(bname, tier, desc, data)
            manifest.append({"batch": bname, "tier": tier, "count": len(data)})
        else:
            for idx in range(0, len(data), chunk_size):
                part = idx // chunk_size + 1
                bname = f"{prefix}_{part:03d}"
                chunk = data[idx : idx + chunk_size]
                write_batch(bname, tier, f"{desc} (parte {part})", chunk)
                manifest.append({"batch": bname, "tier": tier, "count": len(chunk)})

    # Tier A: Core UI, characters, spirits, skills, shops, quest log, intro/ending, banner
    add_chunks("tierA_core", "A", "Personagens, lojas, bandeira do jogo e comandos Espírito", "pcparam.json", 999)
    # Combine small Tier A files cleanly: pcparam + shopdata + banner + spirit -> separate or small batches
    # Actually let's keep each logical category clean so workers have focused context!
    manifest.clear()
    pc = json.load(open(f"{EXTRACTED_DIR}/pcparam.json", encoding="utf-8"))
    sh = json.load(open(f"{EXTRACTED_DIR}/shopdata.json", encoding="utf-8"))
    bn = json.load(open(f"{EXTRACTED_DIR}/banner.json", encoding="utf-8"))
    sp = json.load(open(f"{EXTRACTED_DIR}/spirit.json", encoding="utf-8"))
    sk = json.load(open(f"{EXTRACTED_DIR}/skill.json", encoding="utf-8"))
    js = json.load(open(f"{EXTRACTED_DIR}/sb_js.json", encoding="utf-8"))
    tev = json.load(open(f"{EXTRACTED_DIR}/tev.json", encoding="utf-8"))

    # Remove the temporary tierA_core if we didn't write it yet — overwrite cleanly
    for f in os.listdir(BATCH_DIR):
        os.remove(os.path.join(BATCH_DIR, f))

    write_batch("tierA_chars_shops_banner", "A", "Nomes de personagens, lojas e título do banner", pc + sh + bn)
    manifest.append({"batch": "tierA_chars_shops_banner", "tier": "A", "count": len(pc) + len(sh) + len(bn)})

    write_batch("tierA_spirit", "A", "Comandos Espírito (nomes <= 7 bytes estrito!)", sp)
    manifest.append({"batch": "tierA_spirit", "tier": "A", "count": len(sp)})

    write_batch("tierA_skill", "A", "Habilidades passivas (nomes <= 31B, desc <= 127B)", sk)
    manifest.append({"batch": "tierA_skill", "tier": "A", "count": len(sk)})

    add_chunks("tierA_msg", "A", "Mensagens de sistema, menus e bios (msg.bin)", "msg.json", 130)

    write_batch("tierA_sb_js", "A", "Registro de objetivos / diário de missão (sb/js)", js)
    manifest.append({"batch": "tierA_sb_js", "tier": "A", "count": len(js)})

    write_batch("tierA_tev", "A", "Eventos narrados / introdução e epílogos (tev)", tev)
    manifest.append({"batch": "tierA_tev", "tier": "A", "count": len(tev)})

    # Tier B: Catalogs & Tutorials
    add_chunks("tierB_enparam", "B", "Nomes de inimigos e chefes (<= 33B)", "enparam.json", 120)
    add_chunks("tierB_itemname", "B", "Itens, armas, armaduras e acessórios (nomes <= 17B!)", "itemname.json", 140)
    add_chunks("tierB_battle_dat", "B", "Golpes normais, apoios e ataques supremos", "battle_dat.json", 140)
    add_chunks("tierB_tuto", "B", "Tutoriais do jogo (títulos <= 35B, páginas com \\n)", "tuto.json", 120)

    # Tier C: Main Story Dialogue (sb_cs) - 150 strings per batch (~64 batches)
    add_chunks("tierC_cs", "C", "Diálogos da história, nomes de falantes e locais", "sb_cs.json", 150)

    with open(os.path.join(BATCH_DIR, "_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Created {len(manifest)} batches in {BATCH_DIR}/:")
    for tier in ("A", "B", "C"):
        bs = [m for m in manifest if m["tier"] == tier]
        print(f"  Tier {tier}: {len(bs):3d} batches, {sum(m['count'] for m in bs):6,d} strings")


if __name__ == "__main__":
    main()
