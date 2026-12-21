#!/usr/bin/env python3
"""
Scaffold a new graphical watchface variant inside `variants/<slug>/` by cloning the
battle-tested ThroughTheMountains engine (sensors, compass 50Hz, barometer, Hybrid Charge,
touch actions, 6-theme native editor) with a fresh appId, appName, and dedicated QR target.

Usage:
  python3 scripts/new_variant.py --slug alpine-hud --name "AlpineHUD" --app-id 1142300
"""

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COPY_FILES = [
    "app.js",
    "package.json",
    "watchface/zos-compat.js",
    "watchface/theme.js",
    "watchface/sensors.js",
    "watchface/actions.js",
    "watchface/index.js",
    "scripts/generate_assets.py",
    "scripts/test_watchface.mjs",
]


def write_variant_qr_script(dest: Path, slug: str, version: str):
    qr_code = f'''#!/usr/bin/env python3
"""
Export the latest Zeus CLI .zab/.zpk for variant `{slug}` and generate a scannable
Zepp App Developer Mode QR code pointing to GitHub raw (`main/variants/{slug}/dist/`).
"""

import os
import shutil
import zipfile
from pathlib import Path
import qrcode

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"
SLUG = "{slug}"
VERSION = "{version}"
RAW_URL = f"https://raw.githubusercontent.com/itsAlan07/ThroughTheMountains/main/variants/{{SLUG}}/dist/{{SLUG}}-{{VERSION}}.zpk"
ZPK_QR_URI = RAW_URL.replace("https://", "zpkd1://", 1)


def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # Pick latest Zeus-generated timestamped .zab (excluding our stable output name)
    stable_zab = DIST_DIR / f"{{SLUG}}-{{VERSION}}.zab"
    stable_zpk = DIST_DIR / f"{{SLUG}}-{{VERSION}}.zpk"
    candidates = sorted(
        [p for p in DIST_DIR.glob("*.zab") if p.name != stable_zab.name],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"No Zeus-built .zab found in {{DIST_DIR}}. Run zeus build first.")

    src_zab = candidates[0]
    shutil.copy2(src_zab, stable_zab)
    print(f"Exported ZAB: {{stable_zab}} ({{stable_zab.stat().st_size:,}} bytes)")

    with zipfile.ZipFile(stable_zab, "r") as zf:
        zpk_members = [m for m in zf.namelist() if m.endswith(".zpk")]
        if not zpk_members:
            raise RuntimeError(f"No .zpk entry inside {{stable_zab}}")
        with zf.open(zpk_members[0]) as src, open(stable_zpk, "wb") as dst:
            shutil.copyfileobj(src, dst)
    print(f"Exported ZPK: {{stable_zpk}} ({{stable_zpk.stat().st_size:,}} bytes)")

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(ZPK_QR_URI)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    qr_out = DOCS_DIR / f"install-qr-{{VERSION}}.png"
    img.save(qr_out)
    print(f"Saved scannable QR PNG: {{qr_out}}")
    print(f"Encoded URL: {{ZPK_QR_URI}}")


if __name__ == "__main__":
    main()
'''
    out = dest / "scripts" / "generate_qr.py"
    out.write_text(qr_code, encoding="utf-8")
    out.chmod(0o755)


def main():
    parser = argparse.ArgumentParser(description="Create a new Zepp OS watchface variant from the base engine.")
    parser.add_argument("--slug", required=True, help="Folder/package slug (lowercase letters, digits, hyphens)")
    parser.add_argument("--name", required=True, help="Watchface display name (appName in app.json)")
    parser.add_argument("--app-id", required=True, type=int, help="Unique Zepp OS appId (must differ from other installed faces)")
    parser.add_argument("--version", default="v0.1", help="Initial release tag/version label (default: v0.1)")
    parser.add_argument("--description", default="", help="Optional description for app.json")
    parser.add_argument("--force", action="store_true", help="Overwrite existing variant folder if present")
    args = parser.parse_args()

    if not re.match(r"^[a-z0-9][a-z0-9_-]{1,40}$", args.slug):
        raise SystemExit("Error: --slug must be lowercase alphanumeric with hyphens/underscores (2-41 chars).")

    dest = ROOT / "variants" / args.slug
    if dest.exists():
        if not args.force:
            raise SystemExit(f"Error: {dest} already exists. Pass --force to overwrite.")
        shutil.rmtree(dest)

    for rel in COPY_FILES:
        src = ROOT / rel
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # Create tailored app.json with unique appId & appName
    app_cfg = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
    app_cfg["app"]["appId"] = args.app_id
    app_cfg["app"]["appName"] = args.name
    app_cfg["app"]["version"] = {"code": 1, "name": "0.1.0"}
    app_cfg["app"]["description"] = (
        args.description
        or f"{args.name} — custom graphical variant of ThroughTheMountains for Amazfit T-Rex 3 Pro 48mm."
    )
    for lang in app_cfg.get("i18n", {}):
        app_cfg["i18n"][lang]["appName"] = args.name
    (dest / "app.json").write_text(json.dumps(app_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update package.json name
    pkg = json.loads((dest / "package.json").read_text(encoding="utf-8"))
    pkg["name"] = args.slug
    (dest / "package.json").write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Write dedicated QR exporter pointing to variants/<slug>/dist/<slug>-<version>.zpk
    write_variant_qr_script(dest, args.slug, args.version)

    print(f"Created watchface variant: {dest}")
    print(f"  appName : {args.name}")
    print(f"  appId   : {args.app_id}")
    print(f"  Next    : customize watchface/theme.js & scripts/generate_assets.py, then run:")
    print(f"            bash scripts/build_variant.sh variants/{args.slug}")


if __name__ == "__main__":
    main()
