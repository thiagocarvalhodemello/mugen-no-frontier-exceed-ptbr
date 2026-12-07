"""Brazilian Portuguese (pt-BR) Shift-JIS / NFTR codec and text utilities."""

import re

# Single-byte custom mappings onto unused half-width katakana codepoints 0xA6..0xC3
PTBR_CHAR_TO_BYTE = {
    "á": 0xA6,
    "à": 0xA7,
    "â": 0xA8,
    "ã": 0xA9,
    "é": 0xAA,
    "ê": 0xAB,
    "í": 0xAC,
    "ó": 0xAD,
    "ô": 0xAE,
    "õ": 0xAF,
    "ú": 0xB0,
    "ü": 0xB1,
    "ç": 0xB2,
    "Á": 0xB3,
    "À": 0xB4,
    "Â": 0xB5,
    "Ã": 0xB6,
    "É": 0xB7,
    "Ê": 0xB8,
    "Í": 0xB9,
    "Ó": 0xBA,
    "Ô": 0xBB,
    "Õ": 0xBC,
    "Ú": 0xBD,
    "Ü": 0xBE,
    "Ç": 0xBF,
    "º": 0xC0,
    "ª": 0xC1,
    "—": 0xC2,
    "…": 0xC3,
}

BYTE_TO_PTBR_CHAR = {v: k for k, v in PTBR_CHAR_TO_BYTE.items()}

# Allowed native cp932 symbols that exist in sys/kanji.NFTR
ALLOWED_CP932_SYMBOLS = {
    "♪": b"\x81\xf4",
    "★": b"\x81\x9a",
    "☆": b"\x81\x99",
    "･": b"\xa5",
    "・": b"\xa5",
    "×": b"\x81\x7e",
    "÷": b"\x81\x80",
    "→": b"\x81\xa8",
    "←": b"\x81\xa9",
    "↑": b"\x81\xaa",
    "↓": b"\x81\xab",
    "＋": b"+",
    "－": b"-",
    "／": b"/",
    "％": b"%",
    "＆": b"&",
}

CP932_TO_SYMBOL = {
    b"\x81\xf4": "♪",
    b"\x81\x9a": "★",
    b"\x81\x99": "☆",
    b"\x81\x7e": "×",
    b"\x81\x80": "÷",
    b"\x81\xa8": "→",
    b"\x81\xa9": "←",
    b"\x81\xaa": "↑",
    b"\x81\xab": "↓",
}

# Normalization map for common punctuation / fullwidth ASCII
_NORMALIZE_MAP = str.maketrans({
    "“": '"',
    "”": '"',
    "„": '"',
    "«": '"',
    "»": '"',
    "「": '"',
    "」": '"',
    "『": '"',
    "』": '"',
    "‘": "'",
    "’": "'",
    "´": "'",
    "`": "'",
    "–": "-",
    "―": "—",
    "−": "-",
    "°": "º",
    "\u3000": " ",
    "\xa0": " ",
    "、": ",",
    "。": ".",
    "！": "!",
    "？": "?",
    "：": ":",
    "；": ";",
    "（": "(",
    "）": ")",
    "［": "[",
    "］": "]",
    "＜": "<",
    "＞": ">",
    "～": "~",
})


def normalize_ptbr(text: str) -> str:
    """Normalize typographic/fullwidth characters to supported ASCII/pt-BR equivalents."""
    text = text.translate(_NORMALIZE_MAP)
    out = []
    for ch in text:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


def encode_ptbr(text: str) -> bytes:
    """Encode a pt-BR string into ROM Shift-JIS + custom 0xA6..0xC3 bytes."""
    text = normalize_ptbr(text)
    buf = bytearray()
    for ch in text:
        o = ord(ch)
        if ch in ("\n", "\r", "\t") or (0x20 <= o <= 0x7E):
            buf.append(o)
        elif ch in PTBR_CHAR_TO_BYTE:
            buf.append(PTBR_CHAR_TO_BYTE[ch])
        elif ch in ALLOWED_CP932_SYMBOLS:
            buf.extend(ALLOWED_CP932_SYMBOLS[ch])
        else:
            raise ValueError(f"Unmapped character {ch!r} (U+{o:04X}) in {text!r}")
    return bytes(buf)


def decode_ptbr(data: bytes) -> str:
    """Decode ROM bytes encoded with encode_ptbr back to Unicode string."""
    out = []
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        if b in (0x0A, 0x0D, 0x09) or (0x20 <= b <= 0x7E):
            out.append(chr(b))
            i += 1
        elif b == 0xA5:
            out.append("･")
            i += 1
        elif b in BYTE_TO_PTBR_CHAR:
            out.append(BYTE_TO_PTBR_CHAR[b])
            i += 1
        elif (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < n:
            pair = data[i : i + 2]
            if pair in CP932_TO_SYMBOL:
                out.append(CP932_TO_SYMBOL[pair])
            else:
                out.append(pair.decode("cp932", errors="replace"))
            i += 2
        else:
            raise ValueError(f"Invalid byte {b:#04x} at offset {i}")
    return "".join(out)


_TAG_RE = re.compile(r"(<(?:n|w|s|cf|c\d+|f\d+|%s)>|%[sd])")


def visible_len(text: str) -> int:
    """Return rendered half-width character count (1 per ASCII/pt-BR char, 2 per full-width symbol)."""
    clean = _TAG_RE.sub("", text)
    w = 0
    for ch in clean:
        if ch in ALLOWED_CP932_SYMBOLS and len(ALLOWED_CP932_SYMBOLS[ch]) == 2:
            w += 2
        else:
            w += 1
    return w


def wrap_ptbr(text: str, max_line_chars: int = 38, sep: str = "<n>") -> str:
    """Word-wrap text on spaces while preserving control tags like <c1>, <cf>, <w>, <s>."""
    if sep == "<n>" and "<w>" in text:
        parts = text.split("<w>")
        wrapped = [_wrap_segment(p, max_line_chars, sep) if p else "" for p in parts]
        return "<w>".join(wrapped)
    return _wrap_segment(text, max_line_chars, sep)


def _wrap_segment(seg: str, max_chars: int, sep: str) -> str:
    tokens = seg.replace(sep, " ").split(" ")
    lines = []
    cur = ""
    for tok in tokens:
        if not tok:
            continue
        if not cur:
            cur = tok
        elif visible_len(cur) + 1 + visible_len(tok) <= max_chars:
            cur = cur + " " + tok
        else:
            lines.append(cur)
            cur = tok
    if cur:
        lines.append(cur)
    return sep.join(lines)
