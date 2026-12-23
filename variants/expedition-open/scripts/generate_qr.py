#!/usr/bin/env python3
"""
Export the latest Zeus CLI .zab/.zpk for variant `expedition-open` and generate a scannable
Zepp App Developer Mode QR code pointing to GitHub raw (`main/variants/expedition-open/dist/`).
"""

import os
import shutil
import zipfile
from pathlib import Path
import qrcode

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"
SLUG = "expedition-open"
VERSION = "v0.1"
RAW_URL = f"https://raw.githubusercontent.com/itsAlan07/ThroughTheMountains/main/variants/{SLUG}/dist/{SLUG}-{VERSION}.zpk"
ZPK_QR_URI = RAW_URL.replace("https://", "zpkd1://", 1)


def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # Pick latest Zeus-generated timestamped .zab (excluding our stable output name)
    stable_zab = DIST_DIR / f"{SLUG}-{VERSION}.zab"
    stable_zpk = DIST_DIR / f"{SLUG}-{VERSION}.zpk"
    candidates = sorted(
        [p for p in DIST_DIR.glob("*.zab") if p.name != stable_zab.name],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"No Zeus-built .zab found in {DIST_DIR}. Run zeus build first.")

    src_zab = candidates[0]
    shutil.copy2(src_zab, stable_zab)
    print(f"Exported ZAB: {stable_zab} ({stable_zab.stat().st_size:,} bytes)")

    with zipfile.ZipFile(stable_zab, "r") as zf:
        zpk_members = [m for m in zf.namelist() if m.endswith(".zpk")]
        if not zpk_members:
            raise RuntimeError(f"No .zpk entry inside {stable_zab}")
        with zf.open(zpk_members[0]) as src, open(stable_zpk, "wb") as dst:
            shutil.copyfileobj(src, dst)
    print(f"Exported ZPK: {stable_zpk} ({stable_zpk.stat().st_size:,} bytes)")

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(ZPK_QR_URI)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    qr_out = DOCS_DIR / f"install-qr-{VERSION}.png"
    img.save(qr_out)
    print(f"Saved scannable QR PNG: {qr_out}")
    print(f"Encoded URL: {ZPK_QR_URI}")


if __name__ == "__main__":
    main()
