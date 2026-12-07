"""Validate translated pt-BR batches against encoding, byte limits, tags, and line width."""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptbr_codec import encode_ptbr, visible_len

BATCH_DIR = "work/batches"
TRANS_DIR = "work/translated"

JP_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uFF66-\uFF9F]")
FMT_RE = re.compile(r"<%s>|%\d*[sd]")
CTRL_TAG_RE = re.compile(r"<(?:c\d+|cf|s|f\d+)>")


def validate_batch(batch_name: str, strict_line_warn: bool = False) -> tuple[list[str], list[str]]:
    bpath = os.path.join(BATCH_DIR, f"{batch_name}.json")
    tpath = os.path.join(TRANS_DIR, f"{batch_name}.json")
    errors = []
    warnings = []

    if not os.path.exists(bpath):
        return [f"Missing batch file {bpath}"], []
    if not os.path.exists(tpath):
        return [f"Missing translation file {tpath}"], []

    batch = json.load(open(bpath, encoding="utf-8"))
    try:
        trans = json.load(open(tpath, encoding="utf-8"))
    except Exception as e:
        return [f"Invalid JSON in {tpath}: {e}"], []

    if not isinstance(trans, dict):
        return [f"{tpath} must be a JSON object mapping id -> string"], []

    for item in batch["items"]:
        iid = item["id"]
        jp = item["jp"]
        max_bytes = item.get("max_bytes")
        max_line = item.get("max_line_chars")

        if iid not in trans:
            errors.append(f"{iid}: missing translation")
            continue
        pt = trans[iid]
        if not isinstance(pt, str):
            errors.append(f"{iid}: translation must be string")
            continue
        if jp.strip() and not pt.strip():
            errors.append(f"{iid}: empty translation")
            continue

        # 1. No remaining Japanese characters
        m_jp = JP_RE.search(pt)
        if m_jp:
            errors.append(f"{iid}: contains Japanese char {m_jp.group(0)!r} in {pt!r}")

        # 2. Valid pt-BR encoding
        try:
            enc = encode_ptbr(pt)
        except ValueError as e:
            errors.append(f"{iid}: {e}")
            continue

        # 3. Strict max_bytes
        if max_bytes is not None and len(enc) > max_bytes:
            errors.append(f"{iid}: byte len {len(enc)} > max_bytes {max_bytes} ({pt!r})")

        # 4. Exact format placeholders (%s, %d, %02d, <%s>)
        jp_fmt = FMT_RE.findall(jp)
        pt_fmt = FMT_RE.findall(pt)
        if jp_fmt != pt_fmt:
            errors.append(f"{iid}: format specifiers mismatch jp={jp_fmt} vs pt={pt_fmt}")

        # 5. Control tags (<s>, <c1>, <c2>, <c7>, <cf>, <f...>)
        jp_ctrl = CTRL_TAG_RE.findall(jp)
        pt_ctrl = CTRL_TAG_RE.findall(pt)
        if sorted(jp_ctrl) != sorted(pt_ctrl):
            errors.append(f"{iid}: control tags mismatch jp={jp_ctrl} vs pt={pt_ctrl}")

        # 6. <w> preservation: if jp ends with <w> or has <w>, pt should also have <w>
        if "<w>" in jp and "<w>" not in pt:
            errors.append(f"{iid}: missing <w> tag present in jp")
        if "<w>" not in jp and "<w>" in pt:
            errors.append(f"{iid}: unexpected <w> tag not in jp")

        # 7. Line width check
        if max_line is not None:
            # Split by <n>, <w>, <s>, \n
            lines = re.split(r"<n>|<w>|<s>|\n", pt)
            for ln in lines:
                vlen = visible_len(ln)
                hard_limit = 40 if iid.startswith("tev_") else max(42, max_line + 2)
                if vlen > hard_limit:
                    errors.append(f"{iid}: line width {vlen} exceeds hard limit ({hard_limit}): {ln!r}")
                elif strict_line_warn and vlen > max_line:
                    warnings.append(f"{iid}: line width {vlen} > {max_line}: {ln!r}")

    return errors, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", help="Validate single batch name")
    ap.add_argument("--warnings", action="store_true", help="Show line-width warnings")
    args = ap.parse_args()

    if args.batch:
        batches = [args.batch]
    else:
        manifest = json.load(open(os.path.join(BATCH_DIR, "_manifest.json"), encoding="utf-8"))
        batches = [m["batch"] for m in manifest]

    total_errors = 0
    total_warnings = 0
    missing_batches = 0
    for b in batches:
        errs, warns = validate_batch(b, strict_line_warn=args.warnings)
        if errs:
            if len(errs) == 1 and errs[0].startswith("Missing translation file"):
                missing_batches += 1
            else:
                print(f"[FAIL] {b}: {len(errs)} error(s)")
                for e in errs[:20]:
                    print(f"  - {e}")
                if len(errs) > 20:
                    print(f"  ... ({len(errs)-20} more)")
            total_errors += len(errs)
        if warns:
            total_warnings += len(warns)
            for w in warns[:5]:
                print(f"[WARN] {b}: {w}")

    if missing_batches:
        print(f"Missing translation files: {missing_batches} batches")
    print(f"Validation summary: {len(batches)} batches checked, {total_errors} errors, {total_warnings} warnings.")
    sys.exit(1 if total_errors > 0 else 0)


if __name__ == "__main__":
    main()
