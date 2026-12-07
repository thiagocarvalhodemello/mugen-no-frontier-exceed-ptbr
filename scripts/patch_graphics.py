"""Patch graphical UI assets (title menu buttons, party HUD names, battle menu tabs & names)."""

import os
import struct
import ndspy.lz10

# ---------------------------------------------------------------------------
# Generic .pk / NCGR / 4bpp tile helpers
# ---------------------------------------------------------------------------


def unpack_pk(raw_pk: bytes) -> tuple[list[bytes], bytes]:
    """Decompress an LZ10 .pk archive and return (subfiles, raw_decompressed)."""
    dec = ndspy.lz10.decompress(raw_pk)
    magic, cnt = struct.unpack_from("<HH", dec, 0)
    assert magic == 0, f"Unexpected .pk magic: {magic:#x}"
    subs = []
    for i in range(cnt):
        off, sz = struct.unpack_from("<II", dec, 4 + i * 8)
        subs.append(dec[off : off + sz])
    return subs, dec


def repack_pk(orig_dec: bytes, updated_subs: dict[int, bytes]) -> bytes:
    """Replace subfiles in-place (same size) and LZ10-compress back to .pk."""
    buf = bytearray(orig_dec)
    _, cnt = struct.unpack_from("<HH", orig_dec, 0)
    for idx, new_data in updated_subs.items():
        assert 0 <= idx < cnt
        off, sz = struct.unpack_from("<II", orig_dec, 4 + idx * 8)
        assert len(new_data) == sz, f"sub[{idx}] size mismatch: {len(new_data)} != {sz}"
        buf[off : off + sz] = new_data
    comp = ndspy.lz10.compress(bytes(buf))
    assert ndspy.lz10.decompress(comp) == bytes(buf), "LZ10 round-trip mismatch"
    return comp


def raw4bpp_to_grid(raw: bytes, tw: int, th: int) -> list[list[int]]:
    """Decode 4bpp 8x8 tiled bytes into a (th*8) x (tw*8) pixel-index grid."""
    grid = [[0] * (tw * 8) for _ in range(th * 8)]
    ntiles = min(tw * th, len(raw) // 32)
    for t in range(ntiles):
        tx = (t % tw) * 8
        ty = (t // tw) * 8
        td = raw[t * 32 : (t + 1) * 32]
        for y in range(8):
            for x in range(8):
                b = td[y * 4 + x // 2]
                grid[ty + y][tx + x] = (b & 0xF) if (x % 2 == 0) else (b >> 4)
    return grid


def grid_to_raw4bpp(grid: list[list[int]], tw: int, th: int, orig_len: int) -> bytes:
    """Encode a pixel-index grid back to 4bpp 8x8 tiled bytes."""
    out = bytearray(orig_len)
    ntiles = min(tw * th, orig_len // 32)
    for t in range(ntiles):
        tx = (t % tw) * 8
        ty = (t // tw) * 8
        base = t * 32
        for y in range(8):
            for x_pair in range(4):
                x = x_pair * 2
                lo = grid[ty + y][tx + x] & 0xF
                hi = grid[ty + y][tx + x + 1] & 0xF
                out[base + y * 4 + x_pair] = lo | (hi << 4)
    return bytes(out)


def parse_ncgr_4bpp(ncgr: bytes) -> tuple[list[list[int]], int, int, int, int]:
    """Return (grid, tw, th, data_off, data_sz) for a 4bpp tiled NCGR."""
    idx = ncgr.find(b"RAHC")
    assert idx != -1, "Missing RAHC in NCGR"
    _, th, tw, fmt, _, tiled, data_sz, data_rel = struct.unpack_from("<IHHIIIII", ncgr, idx + 4)
    assert fmt == 3 and tiled == 0, f"Unsupported NCGR fmt={fmt}, tiled={tiled}"
    data_off = idx + 8 + data_rel
    raw = ncgr[data_off : data_off + data_sz]
    return raw4bpp_to_grid(raw, tw, th), tw, th, data_off, data_sz


def encode_ncgr_4bpp(orig_ncgr: bytes, grid: list[list[int]], tw: int, th: int, data_off: int, data_sz: int) -> bytes:
    """Write a modified grid back into a 4bpp NCGR buffer."""
    buf = bytearray(orig_ncgr)
    buf[data_off : data_off + data_sz] = grid_to_raw4bpp(grid, tw, th, data_sz)
    return bytes(buf)


# ---------------------------------------------------------------------------
# 1. sys/newtitle.pk ("NOVO JOGO" / "CARREGAR")
# ---------------------------------------------------------------------------

# 10x5 wide sci-fi glyphs matching native NEW GAME / LOAD GAME styling
NEWTITLE_GLYPHS_10x5 = {
    "N": [
        "##......##",
        "###.....##",
        "##.##...##",
        "##...##.##",
        "##....####",
    ],
    "O": [
        "##########",
        "##......##",
        "##......##",
        "##......##",
        "##########",
    ],
    "V": [
        "##......##",
        "##......##",
        ".##....##.",
        "..##..##..",
        "...####...",
    ],
    "J": [
        "........##",
        "........##",
        "........##",
        "##......##",
        "##########",
    ],
    "G": [
        "##########",
        "##........",
        "##..######",
        "##......##",
        "##########",
    ],
    "C": [
        "##########",
        "##........",
        "##........",
        "##........",
        "##########",
    ],
    "A": [
        "##########",
        "##......##",
        "##########",
        "##......##",
        "##......##",
    ],
    "R": [
        "#########.",
        "##......##",
        "#########.",
        "##....##..",
        "##.....###",
    ],
    "E": [
        "##########",
        "##........",
        "##########",
        "##........",
        "##########",
    ],
}


def _draw_newtitle_label(grid: list[list[int]], x_start: int, x_end: int, text: str) -> None:
    """Restore clean button plate in x_start..x_end, y=12..19 and draw styled sci-fi text."""
    # Restore repeating 8x8 tile pattern across y=12..19 from clean rows above/below
    # Rows y=6..11 have clean pattern for y=14..19; rows y=20..21 have clean pattern for y=12..13
    src_row_map = {12: 20, 13: 21, 14: 6, 15: 7, 16: 8, 17: 9, 18: 10, 19: 11}
    for y, sy in src_row_map.items():
        for x in range(x_start, x_end + 1):
            grid[y][x] = grid[sy][24 + (x % 8)]

    # Measure total width (10px per letter, 1px gap, 4px space)
    total_w = 0
    for i, ch in enumerate(text):
        if ch == " ":
            total_w += 4
        else:
            total_w += 10
            if i + 1 < len(text) and text[i + 1] != " ":
                total_w += 1

    cx = x_start + ((x_end - x_start + 1) - total_w) // 2
    mask = [[False] * len(grid[0]) for _ in range(5)]

    x = cx
    for i, ch in enumerate(text):
        if ch == " ":
            x += 4
            continue
        bmp = NEWTITLE_GLYPHS_10x5[ch]
        for r in range(5):
            for c in range(10):
                if bmp[r][c] == "#":
                    mask[r][x + c] = True
        x += 10
        if i + 1 < len(text) and text[i + 1] != " ":
            x += 1

    # Pass 1: 1px 8-neighbor outline (index 4) within y=13..19
    for r in range(5):
        gy = 14 + r
        for gx in range(x_start, x_end + 1):
            if mask[r][gx]:
                continue
            has_nb = False
            for dr in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    rr, xx = r + dr, gx + dx
                    if 0 <= rr < 5 and x_start <= xx <= x_end and mask[rr][xx]:
                        has_nb = True
                        break
                if has_nb:
                    break
            if has_nb:
                grid[gy][gx] = 4

    # Pass 2: styled metallic vertical gradient fill matching native NEW GAME / LOAD GAME
    # Rows 0,1,2 -> 7 (rightmost pixel of each run -> 8)
    # Row 3      -> 9 (rightmost pixel of each run -> a)
    # Row 4      -> 8 (rightmost pixel of each run -> 9)
    fill_base = [7, 7, 7, 9, 8]
    fill_edge = [8, 8, 8, 0xA, 9]
    for r in range(5):
        gy = 14 + r
        for gx in range(x_start, x_end + 1):
            if mask[r][gx]:
                is_right_edge = (gx + 1 > x_end) or (not mask[r][gx + 1])
                grid[gy][gx] = fill_edge[r] if is_right_edge else fill_base[r]


def patch_newtitle(raw_pk: bytes) -> bytes:
    """Replace NEW GAME / LOAD GAME buttons in sys/newtitle.pk with NOVO JOGO / CARREGAR."""
    subs, orig_dec = unpack_pk(raw_pk)
    grid, tw, th, data_off, data_sz = parse_ncgr_4bpp(subs[1])
    _draw_newtitle_label(grid, 14, 113, "NOVO JOGO")
    _draw_newtitle_label(grid, 142, 241, "CARREGAR")
    new_ncgr = encode_ncgr_4bpp(subs[1], grid, tw, th, data_off, data_sz)
    return repack_pk(orig_dec, {1: new_ncgr})


# ---------------------------------------------------------------------------
# 2. sys/sysfont.pk (9 playable party HUD character names, 48x8 each)
# ---------------------------------------------------------------------------

# 7px-tall uppercase bitmap matching native KOS-MOS in sysfont.pk (rows 0..6, row 7 = 0)
SYSFONT_7PX = {
    "A": [
        "..##...",
        ".#..#..",
        "#....#.",
        "######.",
        "#....#.",
        "#....#.",
        "#....#.",
    ],
    "C": [
        ".####..",
        "#....#.",
        "#......",
        "#......",
        "#......",
        "#....#.",
        ".####..",
    ],
    "D": [
        "####...",
        "#...#..",
        "#...#..",
        "#...#..",
        "#...#..",
        "#...#..",
        "####...",
    ],
    "E": [
        "#####..",
        "#......",
        "#......",
        "####...",
        "#......",
        "#......",
        "#####..",
    ],
    "G": [
        ".####..",
        "#....#.",
        "#......",
        "#..###.",
        "#....#.",
        "#....#.",
        ".####..",
    ],
    "H": [
        "#....#.",
        "#....#.",
        "#....#.",
        "######.",
        "#....#.",
        "#....#.",
        "#....#.",
    ],
    "I": [
        "###....",
        ".#.....",
        ".#.....",
        ".#.....",
        ".#.....",
        ".#.....",
        "###....",
    ],
    "J": [
        "..###..",
        "...#...",
        "...#...",
        "...#...",
        "#..#...",
        "#..#...",
        ".##....",
    ],
    "K": [
        "#...#..",
        "#..#...",
        "#.#....",
        "##.....",
        "#.#....",
        "#..#...",
        "#...#..",
    ],
    "L": [
        "#......",
        "#......",
        "#......",
        "#......",
        "#......",
        "#......",
        "#####..",
    ],
    "M": [
        "#...#..",
        "##.##..",
        "#.#.#..",
        "#...#..",
        "#...#..",
        "#...#..",
        "#...#..",
    ],
    "N": [
        "#....#.",
        "##...#.",
        "#.#..#.",
        "#..#.#.",
        "#...##.",
        "#....#.",
        "#....#.",
    ],
    "O": [
        ".####..",
        "#....#.",
        "#....#.",
        "#....#.",
        "#....#.",
        "#....#.",
        ".####..",
    ],
    "R": [
        "####...",
        "#...#..",
        "#...#..",
        "####...",
        "#.#....",
        "#..#...",
        "#...#..",
    ],
    "S": [
        ".####..",
        "#....#.",
        "#......",
        ".####..",
        ".....#.",
        "#....#.",
        ".####..",
    ],
    "U": [
        "#....#.",
        "#....#.",
        "#....#.",
        "#....#.",
        "#....#.",
        "#....#.",
        ".####..",
    ],
    "X": [
        "#...#..",
        "#...#..",
        ".#.#...",
        "..#....",
        ".#.#...",
        "#...#..",
        "#...#..",
    ],
    "Y": [
        "#...#..",
        "#...#..",
        ".#.#...",
        "..#....",
        "..#....",
        "..#....",
        "..#....",
    ],
    "Z": [
        "#####..",
        "....#..",
        "...#...",
        "..#....",
        ".#.....",
        "#......",
        "#####..",
    ],
}

_SYSFONT_WIDTHS = {
    "I": 3,
    "J": 5,
    "K": 5,
    "L": 5,
    "M": 5,
    "E": 5,
    "R": 5,
    "D": 5,
    "X": 5,
    "Y": 5,
    "Z": 5,
}


def _draw_sysfont_name(grid: list[list[int]], x0: int, y0: int, name: str) -> None:
    """Draw a 48x8 party name in sysfont.pk style (fg=0xF, right drop-shadow=0xD)."""
    for y in range(y0, y0 + 8):
        for x in range(x0, x0 + 48):
            grid[y][x] = 0

    mask = [[False] * 48 for _ in range(7)]
    cx = 0
    for ch in name:
        w = _SYSFONT_WIDTHS.get(ch, 6)
        bmp = SYSFONT_7PX[ch]
        for r in range(7):
            for c in range(w):
                if bmp[r][c] == "#":
                    if cx + c < 48:
                        mask[r][cx + c] = True
        cx += w + 2

    for r in range(7):
        for x in range(48):
            if mask[r][x]:
                grid[y0 + r][x0 + x] = 0xF
                if x + 1 < 48 and not mask[r][x + 1]:
                    grid[y0 + r][x0 + x + 1] = 0xD


SYSFONT_SLOTS = [
    (0, 48, "ALEDY"),
    (0, 56, "NEIGE"),
    (0, 64, "HAKEN"),
    (0, 72, "KAGUYA"),
    (0, 80, "ASCHEN"),
    (0, 88, "SUZUKA"),
    (48, 48, "REIJI"),
    (48, 56, "XIAOMU"),
    # (48, 64) is already KOS-MOS
    (48, 72, "AXEL"),
]


def patch_sysfont(raw_pk: bytes) -> bytes:
    """Replace 9 Japanese party HUD name sprites in sys/sysfont.pk (keeping KOS-MOS)."""
    subs, orig_dec = unpack_pk(raw_pk)
    grid, tw, th, data_off, data_sz = parse_ncgr_4bpp(subs[0])
    for x0, y0, name in SYSFONT_SLOTS:
        _draw_sysfont_name(grid, x0, y0, name)
    new_ncgr = encode_ncgr_4bpp(subs[0], grid, tw, th, data_off, data_sz)
    return repack_pk(orig_dec, {0: new_ncgr})


# ---------------------------------------------------------------------------
# 3. battle/sys/mengra.pk (6 battle command tabs + 9 battle character names)
# ---------------------------------------------------------------------------

# 9px-tall condensed uppercase font for 40x16 battle tabs (y_local=2..10, accent at y_local=1)
TAB_FONT_9PX = {
    "A": (4, [
        ".##.",
        "#..#",
        "#..#",
        "#..#",
        "####",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
    ]),
    "C": (4, [
        ".##.",
        "#..#",
        "#...",
        "#...",
        "#...",
        "#...",
        "#...",
        "#..#",
        ".##.",
    ]),
    "E": (4, [
        "####",
        "#...",
        "#...",
        "#...",
        "###.",
        "#...",
        "#...",
        "#...",
        "####",
    ]),
    "F": (4, [
        "####",
        "#...",
        "#...",
        "#...",
        "###.",
        "#...",
        "#...",
        "#...",
        "#...",
    ]),
    "G": (4, [
        ".##.",
        "#..#",
        "#...",
        "#...",
        "#.##",
        "#..#",
        "#..#",
        "#..#",
        ".##.",
    ]),
    "I": (3, [
        "###",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        "###",
    ]),
    "Í": (3, [
        "###",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        ".#.",
        "###",
    ]),
    "L": (4, [
        "#...",
        "#...",
        "#...",
        "#...",
        "#...",
        "#...",
        "#...",
        "#...",
        "####",
    ]),
    "N": (4, [
        "#..#",
        "#..#",
        "##.#",
        "##.#",
        "#.##",
        "#.##",
        "#..#",
        "#..#",
        "#..#",
    ]),
    "O": (4, [
        ".##.",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        ".##.",
    ]),
    "P": (4, [
        "###.",
        "#..#",
        "#..#",
        "#..#",
        "###.",
        "#...",
        "#...",
        "#...",
        "#...",
    ]),
    "R": (4, [
        "###.",
        "#..#",
        "#..#",
        "#..#",
        "###.",
        "#.#.",
        "#..#",
        "#..#",
        "#..#",
    ]),
    "S": (4, [
        ".##.",
        "#..#",
        "#...",
        "#...",
        ".##.",
        "...#",
        "...#",
        "#..#",
        ".##.",
    ]),
    "T": (4, [
        "####",
        ".#..",
        ".#..",
        ".#..",
        ".#..",
        ".#..",
        ".#..",
        ".#..",
        ".#..",
    ]),
    "U": (4, [
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        "#..#",
        ".##.",
    ]),
    ".": (2, [
        "..",
        "..",
        "..",
        "..",
        "..",
        "..",
        "..",
        "##",
        "##",
    ]),
}

# Clean metallic background rows for battle tabs (y=49..60 -> offsets 1..12)
_TAB_EDGE_COL = [6, 5, 1, 5, 6, 6, 7, 6, 7, 7, 7, 8]
_TAB_INNER_COL = [7, 6, 5, 6, 7, 7, 8, 7, 8, 8, 8, 9]

MENGRA_TABS = [
    "ESPÍR.",
    "GOLPES",
    "ITENS",
    "STATUS",
    "TROCA",
    "FUGIR",
]


def _draw_mengra_tab(grid: list[list[int]], tab_idx: int, label: str) -> None:
    x0 = tab_idx * 40
    y0 = 48
    # Restore clean metallic background inside x_local=4..35, y_local=1..12
    for dy in range(12):
        gy = y0 + 1 + dy
        grid[gy][x0 + 4] = _TAB_EDGE_COL[dy]
        grid[gy][x0 + 35] = _TAB_EDGE_COL[dy]
        val = _TAB_INNER_COL[dy]
        for lx in range(5, 35):
            grid[gy][x0 + lx] = val

    # Measure width
    total_w = sum(TAB_FONT_9PX[ch][0] for ch in label) + (len(label) - 1)
    # Center inside x_local=4..35 (32px)
    cx = 4 + (32 - total_w) // 2

    mask = [[False] * 40 for _ in range(16)]
    x = cx
    for ch in label:
        w, bmp = TAB_FONT_9PX[ch]
        if ch == "Í":
            # Acute accent at y_local=1 (x+1, x+2 -> actually y_local=1: x+2, y_local=1? Keep clean above I)
            mask[1][x + 1] = True
            mask[1][x + 2] = True
            # Shift I down slightly by erasing top bar at y=2? Better: keep accent at y=1 and leave row 2 clear or draw I from r=1..8
            for r in range(1, 9):
                for c in range(w):
                    if bmp[r][c] == "#":
                        mask[2 + r][x + c] = True
        else:
            for r in range(9):
                for c in range(w):
                    if bmp[r][c] == "#":
                        mask[2 + r][x + c] = True
        x += w + 1

    # Drop shadow (index 4) at (x+1, y), (x, y+1), (x+1, y+1)
    for ly in range(1, 13):
        for lx in range(4, 36):
            if mask[ly][lx]:
                continue
            if (mask[ly][lx - 1] or mask[ly - 1][lx] or mask[ly - 1][lx - 1]):
                grid[y0 + ly][x0 + lx] = 4

    # Text foreground (index 0xC)
    for ly in range(1, 13):
        for lx in range(4, 36):
            if mask[ly][lx]:
                grid[y0 + ly][x0 + lx] = 0xC


# 9px-tall bold uppercase font for 48x16 battle character names (y_local=3..11, outline y_local=2..12)
MENGRA_NAME_9PX = {
    "A": (5, [
        ".###.",
        "##.##",
        "##.##",
        "##.##",
        "#####",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
    ]),
    "C": (5, [
        ".####",
        "##...",
        "##...",
        "##...",
        "##...",
        "##...",
        "##...",
        "##...",
        ".####",
    ]),
    "D": (5, [
        "####.",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "####.",
    ]),
    "E": (5, [
        "#####",
        "##...",
        "##...",
        "##...",
        "####.",
        "##...",
        "##...",
        "##...",
        "#####",
    ]),
    "G": (5, [
        ".####",
        "##...",
        "##...",
        "##...",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        ".####",
    ]),
    "H": (5, [
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "#####",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
    ]),
    "I": (4, [
        "####",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        "####",
    ]),
    "J": (5, [
        "...##",
        "...##",
        "...##",
        "...##",
        "...##",
        "##.##",
        "##.##",
        "##.##",
        ".###.",
    ]),
    "K": (5, [
        "##..#",
        "##.#.",
        "###..",
        "##...",
        "###..",
        "##.#.",
        "##..#",
        "##..#",
        "##..#",
    ]),
    "L": (4, [
        "##..",
        "##..",
        "##..",
        "##..",
        "##..",
        "##..",
        "##..",
        "##..",
        "####",
    ]),
    "M": (6, [
        "##..##",
        "######",
        "######",
        "##..##",
        "##..##",
        "##..##",
        "##..##",
        "##..##",
        "##..##",
    ]),
    "N": (5, [
        "##..#",
        "###.#",
        "###.#",
        "#####",
        "#.###",
        "#.###",
        "#..##",
        "#..##",
        "#..##",
    ]),
    "O": (5, [
        ".###.",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        ".###.",
    ]),
    "R": (5, [
        "####.",
        "##.##",
        "##.##",
        "##.##",
        "####.",
        "###..",
        "##.##",
        "##.##",
        "##.##",
    ]),
    "S": (5, [
        ".####",
        "##...",
        "##...",
        "##...",
        ".###.",
        "...##",
        "...##",
        "...##",
        "####.",
    ]),
    "U": (5, [
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
        ".###.",
    ]),
    "X": (5, [
        "##.##",
        "##.##",
        ".###.",
        "..#..",
        ".###.",
        "##.##",
        "##.##",
        "##.##",
        "##.##",
    ]),
    "Y": (5, [
        "##.##",
        "##.##",
        "##.##",
        ".###.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ]),
    "Z": (5, [
        "#####",
        "...##",
        "..##.",
        "..##.",
        ".##..",
        ".##..",
        "##...",
        "##...",
        "#####",
    ]),
}


def _draw_mengra_name(grid: list[list[int]], x0: int, y0: int, name: str) -> None:
    """Draw right-aligned bold battle name inside 48x16 box, preserving bottom bar & corner marker."""
    # Clear y_local=0..12
    for ly in range(13):
        for lx in range(48):
            grid[y0 + ly][x0 + lx] = 0

    # Restore bottom-left corner marker at y_local=11..12 (matching native boxes)
    grid[y0 + 11][x0 + 2] = 0xD
    grid[y0 + 12][x0 + 1] = 0xD
    grid[y0 + 12][x0 + 2] = 0xB
    grid[y0 + 12][x0 + 3] = 0xD

    total_w = sum(MENGRA_NAME_9PX[ch][0] for ch in name) + (len(name) - 1)
    # Right-aligned ending at x_local=46 (leaving x_local=47 for 1px outline)
    cx = 47 - total_w
    assert cx >= 5, f"Name {name!r} too wide ({total_w}px)"

    mask = [[False] * 48 for _ in range(13)]
    x = cx
    for ch in name:
        w, bmp = MENGRA_NAME_9PX[ch]
        for r in range(9):
            for c in range(w):
                if bmp[r][c] == "#":
                    mask[3 + r][x + c] = True
        x += w + 1

    # 1px 8-neighbor outline (index 0xD) in y_local=2..12
    for ly in range(2, 13):
        for lx in range(4, 48):
            if mask[ly][lx]:
                continue
            has_nb = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = ly + dy, lx + dx
                    if 0 <= yy < 13 and 0 <= xx < 48 and mask[yy][xx]:
                        has_nb = True
                        break
                if has_nb:
                    break
            if has_nb:
                grid[y0 + ly][x0 + lx] = 0xD

    # Foreground (index 0xB)
    for ly in range(3, 12):
        for lx in range(4, 48):
            if mask[ly][lx]:
                grid[y0 + ly][x0 + lx] = 0xB


MENGRA_NAME_SLOTS = [
    (0, 64, "ALEDY"),
    (0, 80, "NEIGE"),
    (0, 96, "HAKEN"),
    (0, 112, "KAGUYA"),
    (0, 128, "ASCHEN"),
    (48, 64, "SUZUKA"),
    (48, 80, "REIJI"),
    (48, 96, "XIAOMU"),
    # (48, 112) is already KOS-MOS
    (48, 128, "AXEL"),
]


def patch_mengra(raw_pk: bytes) -> bytes:
    """Replace 6 battle tabs and 9 Japanese battle names in battle/sys/mengra.pk."""
    subs, orig_dec = unpack_pk(raw_pk)
    raw = subs[0]
    nt = len(raw) // 32
    tw = 32
    th = (nt + tw - 1) // tw
    grid = raw4bpp_to_grid(raw, tw, th)

    for idx, label in enumerate(MENGRA_TABS):
        _draw_mengra_tab(grid, idx, label)
    for x0, y0, name in MENGRA_NAME_SLOTS:
        _draw_mengra_name(grid, x0, y0, name)

    new_raw = grid_to_raw4bpp(grid, tw, th, len(raw))
    return repack_pk(orig_dec, {0: new_raw})


# ---------------------------------------------------------------------------
# Preview generator when run directly
# ---------------------------------------------------------------------------


def _parse_nclr_colors(nclr: bytes) -> list[tuple[int, int, int]]:
    idx = nclr.find(b"TTPL")
    pal_off = idx + 24
    cols = []
    for i in range(pal_off, len(nclr) - 1, 2):
        c = struct.unpack_from("<H", nclr, i)[0]
        cols.append((((c >> 0) & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31))
    return cols


def _save_preview(grid: list[list[int]], colors: list[tuple[int, int, int]], out_path: str, scale: int = 3, pal_idx: int = 0):
    from PIL import Image

    h = len(grid)
    w = len(grid[0])
    img = Image.new("RGB", (w * scale, h * scale))
    px = img.load()
    for y in range(h):
        for x in range(w):
            ci = grid[y][x] + pal_idx * 16
            col = colors[ci] if ci < len(colors) else (255, 0, 255)
            for dy in range(scale):
                for dx in range(scale):
                    px[x * scale + dx, y * scale + dy] = col
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


if __name__ == "__main__":
    import ndspy.rom

    OUT_DIR = "work/gfx_preview"
    outer = ndspy.rom.NintendoDSRom.fromFile("Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds")
    inner = ndspy.rom.NintendoDSRom(outer.getFileByName("data.srl"))
    gray16 = [(i * 17, i * 17, i * 17) for i in range(16)]

    # 1. newtitle.pk previews (grayscale + pal 0 + pal 3)
    nt_patched = patch_newtitle(inner.getFileByName("sys/newtitle.pk"))
    nt_subs, _ = unpack_pk(nt_patched)
    nt_grid, _, _, _, _ = parse_ncgr_4bpp(nt_subs[1])
    nt_cols = _parse_nclr_colors(nt_subs[2])
    _save_preview(nt_grid[:32], gray16, os.path.join(OUT_DIR, "preview_newtitle_gray.png"), scale=3)
    _save_preview(nt_grid[:32], nt_cols, os.path.join(OUT_DIR, "preview_newtitle_p0.png"), scale=3, pal_idx=0)
    # Also render with realistic dark/selected button palettes from Menu.png (idx 7..a dark grey vs bright white)
    menu_unsel = [(0, 120, 0)] * 16
    menu_unsel[4] = (8, 12, 16)
    menu_unsel[7] = (75, 85, 95)
    menu_unsel[8] = (55, 65, 75)
    menu_unsel[9] = (65, 75, 85)
    menu_unsel[10] = (45, 55, 65)
    menu_unsel[13] = (20, 24, 28)
    menu_unsel[14] = (12, 16, 20)
    menu_unsel[15] = (4, 8, 12)
    menu_sel = list(menu_unsel)
    menu_sel[7] = (235, 245, 255)
    menu_sel[8] = (180, 200, 220)
    menu_sel[9] = (200, 220, 235)
    menu_sel[10] = (140, 165, 190)
    _save_preview(nt_grid[:32], menu_unsel, os.path.join(OUT_DIR, "preview_newtitle_unsel.png"), scale=3)
    _save_preview(nt_grid[:32], menu_sel, os.path.join(OUT_DIR, "preview_newtitle_sel.png"), scale=3)

    # 2. sysfont.pk preview
    sf_patched = patch_sysfont(inner.getFileByName("sys/sysfont.pk"))
    sf_subs, _ = unpack_pk(sf_patched)
    sf_grid, _, _, _, _ = parse_ncgr_4bpp(sf_subs[0])
    sf_hud_pal = [(16, 24, 36)] * 16
    sf_hud_pal[0xD] = (0, 0, 0)
    sf_hud_pal[0xF] = (245, 245, 250)
    _save_preview([row[:112] for row in sf_grid[44:96]], sf_hud_pal, os.path.join(OUT_DIR, "preview_sysfont.png"), scale=4)

    # 3. mengra.pk preview (tabs + names)
    mg_patched = patch_mengra(inner.getFileByName("battle/sys/mengra.pk"))
    mg_subs, _ = unpack_pk(mg_patched)
    mg_raw = mg_subs[0]
    mg_grid = raw4bpp_to_grid(mg_raw, 32, (len(mg_raw) // 32 + 31) // 32)
    _save_preview(mg_grid[48:144], gray16, os.path.join(OUT_DIR, "preview_mengra_gray.png"), scale=3)

    print("Saved all graphic previews to", OUT_DIR)
