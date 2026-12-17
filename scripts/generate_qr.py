#!/usr/bin/env python3
"""
Package extractor & QR code exporter for ThroughTheMountains v0.1.

1. Extracts the T-Rex 3 Pro 48mm .zpk from the latest dist/*.zab built by `zeus build`
   into stable versioned release artifacts:
     - dist/ThroughTheMountains-v0.1.zab
     - dist/ThroughTheMountains-v0.1.zpk
2. Generates a high-contrast, scannable PNG QR code (docs/install-qr-v0.1.png) with
   a clean 4-module white quiet zone encoding the Zepp App Developer Mode `zpkd1://` URL.

Usage:
  python3 scripts/generate_qr.py
  python3 scripts/generate_qr.py --url zpkd1://raw.githubusercontent.com/itsAlan07/ThroughTheMountains/v0.1/dist/ThroughTheMountains-v0.1.zpk
"""

import argparse
import glob
import shutil
import zipfile
from pathlib import Path
import qrcode

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"

DEFAULT_VERSION = "v0.1"
DEFAULT_OWNER = "itsAlan07"
DEFAULT_REPO = "ThroughTheMountains"


def extract_release_packages(version: str) -> tuple[Path, Path]:
    zabs = sorted(
        [Path(p) for p in glob.glob(str(DIST_DIR / "*.zab")) if f"-{version}." not in Path(p).name],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    target_zab = DIST_DIR / f"ThroughTheMountains-{version}.zab"
    target_zpk = DIST_DIR / f"ThroughTheMountains-{version}.zpk"

    source_zab = zabs[0] if zabs else target_zab
    if not source_zab.exists():
        raise FileNotFoundError(
            f"No .zab build artifact found in {DIST_DIR}. Run `zeus build --target \"Amazfit T-Rex 3 Pro (48mm)\"` first."
        )

    if source_zab.resolve() != target_zab.resolve():
        shutil.copy2(source_zab, target_zab)

    with zipfile.ZipFile(target_zab, "r") as zf:
        zpk_entries = [n for n in zf.namelist() if n.endswith(".zpk")]
        if not zpk_entries:
            raise RuntimeError(f"No .zpk entry found inside {target_zab}")
        target_zpk.write_bytes(zf.read(zpk_entries[0]))

    print(f"Exported ZAB: {target_zab} ({target_zab.stat().st_size:,} bytes)")
    print(f"Exported ZPK: {target_zpk} ({target_zpk.stat().st_size:,} bytes)")
    return target_zab, target_zpk


def render_qr_png(payload: str, out_path: Path):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,  # Clean 4-module pure white quiet zone
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#000000", back_color="#FFFFFF").convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, optimize=True)
    print(f"Saved scannable QR PNG: {out_path} ({img.width}x{img.height})")
    print(f"Encoded URL: {payload}")


def main():
    parser = argparse.ArgumentParser(description="Extract .zpk and generate Zepp Developer Mode QR code.")
    parser.add_argument("--version", default=DEFAULT_VERSION, help="Release version tag (default: v0.1)")
    parser.add_argument(
        "--url",
        default=None,
        help="Override zpkd1:// payload URL encoded into the QR code",
    )
    args = parser.parse_args()

    _, target_zpk = extract_release_packages(args.version)
    url = args.url or (
        f"zpkd1://raw.githubusercontent.com/{DEFAULT_OWNER}/{DEFAULT_REPO}/{args.version}/dist/{target_zpk.name}"
    )
    out_png = DOCS_DIR / f"install-qr-{args.version}.png"
    render_qr_png(url, out_png)


if __name__ == "__main__":
    main()
