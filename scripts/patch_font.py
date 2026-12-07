"""Patch sys/kanji.NFTR with 30 crisp 11x11 1bpp Brazilian Portuguese glyphs (0xA6..0xC3)."""

import os
import struct
from PIL import Image, ImageDraw
from ptbr_codec import PTBR_CHAR_TO_BYTE

# Each glyph is 11 rows x 11 cols ('.' = 0, '#' = 1), baseline at row 10.
GLYPHS = {
    "á": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        ".###.......",
        "#...#......",
        "....#......",
        ".####......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "à": (1, 5, 6, [
        ".##........",
        "..##.......",
        "...........",
        ".###.......",
        "#...#......",
        "....#......",
        ".####......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "â": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        ".###.......",
        "#...#......",
        "....#......",
        ".####......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "ã": (1, 5, 6, [
        ".##.#......",
        "#..##......",
        "...........",
        ".###.......",
        "#...#......",
        "....#......",
        ".####......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "é": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        ".###.......",
        "#...#......",
        "#####......",
        "#..........",
        "#..........",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "ê": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        ".###.......",
        "#...#......",
        "#####......",
        "#..........",
        "#..........",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "í": (2, 3, 6, [
        "..#........",
        ".#.........",
        "...........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        "...........",
    ]),
    "ó": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "ô": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "õ": (1, 5, 6, [
        ".##.#......",
        "#..##......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "ú": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "ü": (1, 5, 6, [
        ".#.#.......",
        ".#.#.......",
        "...........",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".####......",
        "...........",
    ]),
    "ç": (1, 5, 6, [
        "...........",
        "...........",
        "...........",
        ".###.......",
        "#...#......",
        "#..........",
        "#..........",
        "#...#......",
        ".###.......",
        "..#........",
        ".##........",
    ]),
    "Á": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        "..#........",
        ".#.#.......",
        "#...#......",
        "#...#......",
        "#####......",
        "#...#......",
        "#...#......",
        "...........",
    ]),
    "À": (1, 5, 6, [
        ".##........",
        "..##.......",
        "...........",
        "..#........",
        ".#.#.......",
        "#...#......",
        "#...#......",
        "#####......",
        "#...#......",
        "#...#......",
        "...........",
    ]),
    "Â": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        "..#........",
        ".#.#.......",
        "#...#......",
        "#...#......",
        "#####......",
        "#...#......",
        "#...#......",
        "...........",
    ]),
    "Ã": (1, 5, 6, [
        ".##.#......",
        "#..##......",
        "...........",
        "..#........",
        ".#.#.......",
        "#...#......",
        "#...#......",
        "#####......",
        "#...#......",
        "#...#......",
        "...........",
    ]),
    "É": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        "#####......",
        "#..........",
        "#..........",
        "####.......",
        "#..........",
        "#..........",
        "#####......",
        "...........",
    ]),
    "Ê": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        "#####......",
        "#..........",
        "#..........",
        "####.......",
        "#..........",
        "#..........",
        "#####......",
        "...........",
    ]),
    "Í": (2, 3, 6, [
        "..#........",
        ".#.........",
        "...........",
        "###........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        ".#.........",
        "###........",
        "...........",
    ]),
    "Ó": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "Ô": (1, 5, 6, [
        "..#........",
        ".#.#.......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "Õ": (1, 5, 6, [
        ".##.#......",
        "#..##......",
        "...........",
        ".###.......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "Ú": (1, 5, 6, [
        "...##......",
        "..##.......",
        "...........",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "Ü": (1, 5, 6, [
        ".#.#.......",
        ".#.#.......",
        "...........",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        "#...#......",
        ".###.......",
        "...........",
    ]),
    "Ç": (1, 5, 6, [
        ".###.......",
        "#...#......",
        "#..........",
        "#..........",
        "#..........",
        "#..........",
        "#..........",
        "#...#......",
        ".###.......",
        "..#........",
        ".##........",
    ]),
    "º": (1, 4, 6, [
        ".##........",
        "#..#.......",
        "#..#.......",
        ".##........",
        "####.......",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
    ]),
    "ª": (1, 4, 6, [
        ".###.......",
        "...#.......",
        ".###.......",
        "#..#.......",
        ".###.......",
        "####.......",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
    ]),
    "—": (0, 6, 6, [
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "######.....",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
    ]),
    "…": (1, 5, 6, [
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "...........",
        "#.#.#......",
        "...........",
    ]),
}


def encode_1bpp_glyph(rows: list[str], cw_cell: int = 11, ch_cell: int = 11, clen: int = 16) -> bytes:
    """Pack an 11x11 '.'/'#' bitmap into 16 bytes (MSB first, row-major)."""
    assert len(rows) == ch_cell and all(len(r) == cw_cell for r in rows)
    bits = "".join("1" if c == "#" else "0" for r in rows for c in r)
    bits = bits.ljust(clen * 8, "0")
    return bytes(int(bits[i * 8 : (i + 1) * 8], 2) for i in range(clen))


def parse_nftr(nftr_bytes: bytes):
    """Parse NFTR blocks and return (plgc_data_off, cwdh_data_off, cw, ch, clen, code_to_glyph)."""
    magic, _, _, _, hdr_sz, nblocks = struct.unpack_from("<4sHHIHH", nftr_bytes, 0)
    assert magic == b"RTFN", f"Bad NFTR magic: {magic}"
    off = hdr_sz
    plgc_data_off = cwdh_data_off = None
    cw_cell = ch_cell = clen = 0
    cmaps = []
    for _ in range(nblocks):
        bmagic, bsize = struct.unpack_from("<4sI", nftr_bytes, off)
        if bmagic == b"PLGC":
            cw_cell, ch_cell, clen = struct.unpack_from("<BBH", nftr_bytes, off + 8)
            plgc_data_off = off + 16
        elif bmagic == b"HDWC":
            cwdh_data_off = off + 16
        elif bmagic == b"PAMC":
            cfirst, clast, ctype, _ = struct.unpack_from("<HHII", nftr_bytes, off + 8)
            cmaps.append((cfirst, clast, ctype, off))
        off += bsize

    code_to_glyph = {}
    for cfirst, clast, ctype, coff in cmaps:
        if ctype == 0:
            gstart = struct.unpack_from("<H", nftr_bytes, coff + 20)[0]
            for c in range(cfirst, clast + 1):
                code_to_glyph[c] = gstart + (c - cfirst)
        elif ctype == 1:
            for i, c in enumerate(range(cfirst, clast + 1)):
                g = struct.unpack_from("<H", nftr_bytes, coff + 20 + i * 2)[0]
                if g != 0xFFFF:
                    code_to_glyph[c] = g
        elif ctype == 2:
            cnt = struct.unpack_from("<H", nftr_bytes, coff + 20)[0]
            for i in range(cnt):
                c, g = struct.unpack_from("<HH", nftr_bytes, coff + 22 + i * 4)
                code_to_glyph[c] = g

    return plgc_data_off, cwdh_data_off, cw_cell, ch_cell, clen, code_to_glyph


def patch_nftr(nftr_bytes: bytes) -> bytes:
    """Inject all 30 pt-BR glyphs into sys/kanji.NFTR in-place without changing CMAP or block sizes."""
    buf = bytearray(nftr_bytes)
    plgc_off, cwdh_off, cw_cell, ch_cell, clen, code_to_glyph = parse_nftr(nftr_bytes)
    assert cw_cell == 11 and ch_cell == 11 and clen == 16

    for ch, code in PTBR_CHAR_TO_BYTE.items():
        glyph_id = code_to_glyph[code]
        left, gw, cw, rows = GLYPHS[ch]
        gdata = encode_1bpp_glyph(rows, cw_cell, ch_cell, clen)
        buf[plgc_off + glyph_id * clen : plgc_off + (glyph_id + 1) * clen] = gdata
        struct.pack_into("<bBB", buf, cwdh_off + glyph_id * 3, left, gw, cw)

    return bytes(buf)


def render_preview(nftr_bytes: bytes, out_path: str):
    """Render all 30 custom glyphs + native ASCII reference + sample sentence to PNG."""
    plgc_off, cwdh_off, cw_cell, ch_cell, clen, code_to_glyph = parse_nftr(nftr_bytes)
    from ptbr_codec import encode_ptbr

    scale = 4
    w, h = 420 * scale, 120 * scale
    img = Image.new("RGB", (w, h), (20, 24, 34))
    draw = ImageDraw.Draw(img)

    def draw_line(raw_bytes: bytes, x0: int, y0: int, color=(240, 240, 245)):
        x = x0
        for b in raw_bytes:
            g = code_to_glyph[b]
            left, gw, cw = struct.unpack_from("<bBB", nftr_bytes, cwdh_off + g * 3)
            gbytes = nftr_bytes[plgc_off + g * clen : plgc_off + (g + 1) * clen]
            bits = "".join(f"{byte:08b}" for byte in gbytes)
            for r in range(ch_cell):
                for c in range(cw_cell):
                    if bits[r * cw_cell + c] == "1":
                        px = (x + left + c) * scale
                        py = (y0 + r) * scale
                        draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)
            x += cw

    draw_line(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz", 8, 8, (170, 200, 255))
    draw_line(encode_ptbr("áàâãéêíóôõúüç ÁÀÂÃÉÊÍÓÔÕÚÜÇ ºª—…"), 8, 28, (255, 230, 140))
    draw_line(encode_ptbr("Ação, coração, éter, bênção, único, órgão, 1º, 2ª — Olá…"), 8, 48)
    draw_line(encode_ptbr("Haken: Vamos cruzar o Portão Cruzado agora!"), 8, 68)
    draw_line(encode_ptbr("Kaguya: É hora de mostrar a força de Kagura Amahara!"), 8, 88)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


if __name__ == "__main__":
    import ndspy.rom
    outer = ndspy.rom.NintendoDSRom.fromFile("Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds")
    inner = ndspy.rom.NintendoDSRom(outer.getFileByName("data.srl"))
    orig = inner.getFileByName("sys/kanji.NFTR")
    patched = patch_nftr(orig)
    assert len(patched) == len(orig)
    render_preview(patched, "work/font_preview.png")
    print("Patched sys/kanji.NFTR successfully:", len(patched), "bytes. Preview saved to work/font_preview.png")
