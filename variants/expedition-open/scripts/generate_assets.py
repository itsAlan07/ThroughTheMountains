#!/usr/bin/env python3
"""
Asset generator for Expedition Open (Variante C) v0.1 (Zepp OS Watchface).
Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED).
Visual style: Open Matte Black Topographic + Segmented Stress/Hybrid Arcs + Perimeter Compass Bezel

Generates:
  - assets/trex3pro-48mm/bg.png         (480x480 open #050505 + sparse light-gray isoipse + 6° perimeter bezel)
  - assets/trex3pro-48mm/icon.png       (324x324 watchface picker preview)
  - assets/trex3pro-48mm/clock/         (98px heavy bold HH:MM digits + white colon)
  - assets/trex3pro-48mm/clock_aod/     (98px hollow AOD digits + dimmed colon, OPR verified <= 10%)
  - assets/trex3pro-48mm/digits_md/     (28px bold white digits for current temp & Hybrid Charge)
  - assets/trex3pro-48mm/digits_sm/     (19px light-gray digits for min/max temp)
  - assets/trex3pro-48mm/digits_sm_hi/  (19px pure white digits for sunrise & sunset)
  - assets/trex3pro-48mm/digits_dist/   (21px white digits for native distance km/mi)
  - assets/trex3pro-48mm/icons/         (shared neutral icons)
  - assets/trex3pro-48mm/labels/        (curved STRESS & HYBRID CHARGE labels)
  - assets/trex3pro-48mm/themes/<key>/  (6 selectable color themes: compass N & ticks, seconds, icons, 21 stress frames, 21 hybrid frames)
  - watchface/metrics.generated.js      (optical kerning widths & glyph metadata)
  - docs/preview-normal.png             (480x480 simulated normal display preview)
  - docs/preview-themes.png             (6-theme grid preview)
  - docs/preview-aod.png                (480x480 simulated AOD display preview)
"""

import json
import math
import os
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "trex3pro-48mm"
DOCS_DIR = ROOT / "docs"
METRICS_OUT = ROOT / "watchface" / "metrics.generated.js"

W = 480
H = 480
CX = W // 2
CY = H // 2
SCREEN_R = 238  # 2px safe area margin inside 240px circular radius

# Palette tokens (neutral grays keep R == G == B for RGB565 fidelity on AMOLED)
C_BG = (5, 5, 5, 255)                 # #050505 deep matte dial black
C_BEZEL_BG = (12, 12, 12, 255)        # #0C0C0C outer compass bezel channel
C_ISOIPSE_MINOR = (44, 44, 44, 255)   # subtle thin light-gray topographic contours
C_ISOIPSE_MAJOR = (64, 64, 64, 255)   # index contour lines
C_WHITE = (255, 255, 255, 255)        # #FFFFFF primary high-contrast text
C_LIGHT_GRAY = (212, 212, 212, 255)   # #D4D4D4 secondary crisp text
C_MID_GRAY = (164, 164, 164, 255)     # #A4A4A4 curved arc labels
C_AOD_STROKE = (180, 180, 180, 255)   # #B4B4B4 AOD hollow stroke (>153 legibility rule)

# 6 selectable on-watch accent color themes (must match THEMES in watchface/theme.js)
# Default (#1): Stealth Red (#D93025)
THEMES = [
    {"key": "stealth",  "name": "Stealth Red",    "rgba": (217, 48, 37, 255),   "track": (84, 24, 20, 255),   "aod": (176, 38, 30, 255)},
    {"key": "magma",    "name": "Magma Orange",   "rgba": (224, 90, 43, 255),   "track": (82, 36, 18, 255),   "aod": (184, 74, 36, 255)},
    {"key": "tactical", "name": "Tactical Green", "rgba": (122, 168, 79, 255),  "track": (40, 58, 26, 255),   "aod": (98, 136, 64, 255)},
    {"key": "arctic",   "name": "Arctic Cyan",    "rgba": (0, 184, 212, 255),   "track": (14, 60, 70, 255),   "aod": (0, 148, 172, 255)},
    {"key": "solar",    "name": "Solar Amber",    "rgba": (245, 166, 35, 255),  "track": (80, 54, 14, 255),   "aod": (196, 132, 28, 255)},
    {"key": "ice",      "name": "Ice White",      "rgba": (204, 204, 204, 255), "track": (56, 56, 56, 255),   "aod": (164, 164, 164, 255)},
]


def _pick_font(*candidates: str) -> str:
    for path in candidates:
        if os.path.exists(path):
            return path
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


FONT_CLOCK = _pick_font(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
FONT_BOLD = _pick_font(
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_REG = _pick_font(
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def ensure_dirs():
    dirs = [
        ASSETS_DIR,
        ASSETS_DIR / "clock",
        ASSETS_DIR / "clock_aod",
        ASSETS_DIR / "compass",
        ASSETS_DIR / "digits_md",
        ASSETS_DIR / "digits_sm",
        ASSETS_DIR / "digits_sm_hi",
        ASSETS_DIR / "digits_dist",
        ASSETS_DIR / "icons",
        ASSETS_DIR / "labels",
        ASSETS_DIR / "editor",
        DOCS_DIR,
        METRICS_OUT.parent,
    ]
    for t in THEMES:
        base = ASSETS_DIR / "themes" / t["key"]
        dirs.extend([base, base / "sec", base / "icons", base / "stress", base / "hybrid"])
    for sub in dirs:
        sub.mkdir(parents=True, exist_ok=True)


def elevation_field(nx: float, ny: float) -> float:
    """
    Sparse, low-complexity alpine elevation field on normalized [-1, 1]^2.
    Produces clean, readable topographic contour lines without visual clutter.
    """
    p1 = 1.15 * math.exp(-((nx + 0.44) ** 2 / 0.28 + (ny + 0.36) ** 2 / 0.24))
    p2 = 1.05 * math.exp(-((nx - 0.46) ** 2 / 0.26 + (ny - 0.38) ** 2 / 0.26))
    p3 = 0.65 * math.exp(-((nx + 0.04) ** 2 / 0.44 + (ny + 0.56) ** 2 / 0.18))
    p4 = 0.60 * math.exp(-((nx - 0.50) ** 2 / 0.22 + (ny + 0.40) ** 2 / 0.22))
    v1 = -0.45 * math.exp(-((nx + 0.38) ** 2 / 0.22 + (ny - 0.44) ** 2 / 0.24))
    wave = (
        0.12 * math.sin(2.5 * nx + 1.4 * ny + 0.4)
        + 0.08 * math.cos(3.1 * ny - 1.9 * nx - 0.3)
    )
    return p1 + p2 + p3 + p4 + v1 + wave


def generate_background() -> Image.Image:
    """
    Render 480x480 shared theme-neutral background:
      - Pure matte black (#050505) inner dial with sparse thin light-gray isoipse (no divider lines)
      - Dark perimeter compass ring (r = 207..237) with crisp outer/inner rim and regular 6° ticks
    """
    ss = 2
    sw, sh = W * ss, H * ss
    scx, scy = CX * ss, CY * ss
    sr = SCREEN_R * ss

    bg_1x = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px1 = bg_1x.load()

    step = 0.205  # sparse, low-complexity topographic spacing

    for y in range(H):
        dy = y - CY
        ny = dy / float(SCREEN_R)
        for x in range(W):
            dx = x - CX
            dist_sq = dx * dx + dy * dy
            if dist_sq > SCREEN_R * SCREEN_R:
                continue

            dist = math.sqrt(dist_sq)
            edge_alpha = max(0.0, min(1.0, (SCREEN_R - dist) * 1.2 + 0.5))
            if edge_alpha <= 0.0:
                continue

            # Outer compass bezel channel (r >= 207.5)
            if dist >= 207.5:
                r_c, g_c, b_c = C_BEZEL_BG[0], C_BEZEL_BG[1], C_BEZEL_BG[2]
                px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))
                continue

            r_c, g_c, b_c = C_BG[0], C_BG[1], C_BG[2]

            # Sparse thin white/light-gray contour lines inside inner dial (r < 206.5)
            if dist < 206.5:
                nx = dx / float(SCREEN_R)
                z = elevation_field(nx, ny)
                zx = (elevation_field(nx + 1.0 / SCREEN_R, ny) - elevation_field(nx - 1.0 / SCREEN_R, ny)) * 0.5
                zy = (elevation_field(nx, ny + 1.0 / SCREEN_R) - elevation_field(nx, ny - 1.0 / SCREEN_R)) * 0.5
                grad = math.hypot(zx, zy) + 1e-6

                idx_f = z / step
                nearest = round(idx_f)
                dist_val = abs(idx_f - nearest) * step
                dist_px = dist_val / grad

                is_major = (int(nearest) % 4 == 0)
                half_w = 0.60 if is_major else 0.44

                if dist_px < half_w + 0.80:
                    cov = max(0.0, min(1.0, (half_w + 0.80 - dist_px) / 0.90))

                    # Subtle feather behind main clock so bold white digits stay maximally legible
                    ell_clock = ((x - CX) / 155.0) ** 2 + ((y - 244.0) / 56.0) ** 2
                    feather_clock = 0.22 + 0.78 * (1.0 - math.exp(-ell_clock * 1.7))
                    cov *= feather_clock

                    # Soft fade right before inner bezel ring
                    if dist > 201.5:
                        cov *= max(0.0, (206.5 - dist) / 5.0)

                    line_col = C_ISOIPSE_MAJOR if is_major else C_ISOIPSE_MINOR
                    r_c = int(round(r_c + (line_col[0] - r_c) * cov))
                    g_c = int(round(g_c + (line_col[1] - g_c) * cov))
                    b_c = int(round(b_c + (line_col[2] - b_c) * cov))

            px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))

    # 2. Crisp 2x supersampled perimeter compass bezel (outer ring, inner ring, 6° regular ticks)
    overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Regular 6° ticks around the perimeter ring (60 ticks total; dynamic cardinals & 30° accent ticks sit cleanly over them)
    for deg in range(0, 360, 6):
        rad = math.radians(deg - 90.0)
        ca, sa = math.cos(rad), math.sin(rad)
        r0, r1 = 216.5, 228.5
        x0, y0 = scx + ca * r0 * ss, scy + sa * r0 * ss
        x1, y1 = scx + ca * r1 * ss, scy + sa * r1 * ss
        draw.line([x0, y0, x1, y1], fill=(168, 168, 168, 255), width=max(1, int(round(1.9 * ss))))

    # Outer bezel ring (r = 236.5)
    r_out = 236.5 * ss
    draw.ellipse(
        [scx - r_out, scy - r_out, scx + r_out, scy + r_out],
        outline=(104, 104, 104, 255),
        width=int(round(2.0 * ss)),
    )

    # Inner bezel ring (r = 207.0)
    r_in = 207.0 * ss
    draw.ellipse(
        [scx - r_in, scy - r_in, scx + r_in, scy + r_in],
        outline=(86, 86, 86, 255),
        width=int(round(1.6 * ss)),
    )

    overlay_1x = overlay.resize((W, H), Image.Resampling.LANCZOS)
    final_bg = Image.alpha_composite(bg_1x, overlay_1x)

    # Enforce strict circular alpha mask (transparent outside SCREEN_R)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).ellipse([scx - sr, scy - sr, scx + sr, scy + sr], fill=255)
    mask_1x = mask.resize((W, H), Image.Resampling.LANCZOS)
    r, g, b, a = final_bg.split()
    a = ImageChops.darker(a, mask_1x)
    final_bg = Image.merge("RGBA", (r, g, b, a))

    final_bg.save(ASSETS_DIR / "bg.png", optimize=True)
    return final_bg


def render_glyph(
    text: str,
    font_path: str,
    font_size: int,
    target_h: int,
    color: tuple,
    condense: float = 1.0,
    pad_x: int = 2,
    hollow: bool = False,
    stroke_px: int = 3,
    extra_bold_px: float = 0.0,
    fixed_width: int = None,
) -> Image.Image:
    """Render a supersampled anti-aliased glyph PNG with optional extra-bold weight, condensation, or hollow AOD stroke."""
    ss = 3
    font = ImageFont.truetype(font_path, int(font_size * ss))
    sw = int(round(extra_bold_px * ss))

    tmp = Image.new("RGBA", (font_size * ss * 4, font_size * ss * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox((0, 0), text, font=font, stroke_width=sw)
    tw = max(1, bbox[2] - bbox[0])

    ref_bbox = td.textbbox((0, 0), "0", font=font, stroke_width=sw)
    ref_h = max(1, ref_bbox[3] - ref_bbox[1])

    canvas_w = tw + pad_x * 2 * ss + 14 * ss
    canvas_h = int(ref_h * 1.24)
    img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    ox = (canvas_w - tw) // 2 - bbox[0]
    oy = (canvas_h - ref_h) // 2 - ref_bbox[1]
    d.text((ox, oy), text, font=font, fill=color, stroke_width=sw, stroke_fill=color)

    if hollow:
        alpha = img.split()[3]
        k = max(3, int(stroke_px * ss) * 2 + 1)
        if k % 2 == 0:
            k += 1
        eroded = alpha.filter(ImageFilter.MinFilter(k))
        ring_alpha = ImageChops.subtract(alpha, eroded)
        solid = Image.new("RGBA", img.size, (color[0], color[1], color[2], 255))
        solid.putalpha(ring_alpha)
        img = solid

    alpha_box = img.split()[3].getbbox()
    if alpha_box:
        left = max(0, alpha_box[0] - pad_x * ss)
        right = min(canvas_w, alpha_box[2] + pad_x * ss)
        img = img.crop((left, 0, right, canvas_h))

    scale = target_h / float(canvas_h)
    out_w = max(4, int(round(img.width * scale * condense)))
    out_h = target_h
    resized = img.resize((out_w, out_h), Image.Resampling.LANCZOS)

    if fixed_width is not None:
        boxed = Image.new("RGBA", (fixed_width, out_h), (0, 0, 0, 0))
        bx = (fixed_width - resized.width) // 2
        boxed.alpha_composite(resized, (bx, 0))
        return boxed

    return resized


def render_colon_glyph(target_h: int, color: tuple, width: int = 20, dot_r: float = 5.5) -> Image.Image:
    """Render a crisp bold geometric colon (two squared dots matching the chunky clock digits)."""
    ss = 3
    img = Image.new("RGBA", (width * ss, target_h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = (width * ss) // 2
    y1 = int(target_h * 0.34 * ss)
    y2 = int(target_h * 0.67 * ss)
    r = dot_r * ss
    d.rounded_rectangle([cx - r, y1 - r, cx + r, y1 + r], radius=int(r * 0.25), fill=color)
    d.rounded_rectangle([cx - r, y2 - r, cx + r, y2 + r], radius=int(r * 0.25), fill=color)
    return img.resize((width, target_h), Image.Resampling.LANCZOS)


def generate_glyphs() -> dict:
    """Generate all clock, AOD, and metric bitmap fonts and return optical kerning metrics."""
    metrics = {
        "clock": {},
        "clockAod": {},
        "seconds": {},
    }

    # 1. Main Digital Clock HH:MM (98px height, heavy bold angular pure white)
    clock_h = 98
    for ch in "0123456789":
        im = render_glyph(
            ch,
            FONT_CLOCK,
            font_size=90,
            target_h=clock_h,
            color=C_WHITE,
            condense=0.86,
            pad_x=2,
            extra_bold_px=1.6,
        )
        im.save(ASSETS_DIR / "clock" / f"{ch}.png", optimize=True)
        metrics["clock"][ch] = {
            "src": f"clock/{ch}.png",
            "w": im.width,
            "h": im.height,
        }

        im_aod = render_glyph(
            ch,
            FONT_CLOCK,
            font_size=90,
            target_h=clock_h,
            color=C_AOD_STROKE,
            condense=0.86,
            pad_x=2,
            hollow=True,
            stroke_px=3,
            extra_bold_px=1.6,
            fixed_width=im.width,
        )
        im_aod.save(ASSETS_DIR / "clock_aod" / f"{ch}.png", optimize=True)
        metrics["clockAod"][ch] = {
            "src": f"clock_aod/{ch}.png",
            "w": im_aod.width,
            "h": im_aod.height,
        }

    render_colon_glyph(clock_h, C_WHITE, width=20, dot_r=5.8).save(ASSETS_DIR / "clock" / "colon.png", optimize=True)
    render_colon_glyph(clock_h, C_AOD_STROKE, width=20, dot_r=4.2).save(ASSETS_DIR / "clock_aod" / "colon.png", optimize=True)
    metrics["clock"][":"] = {"src": "clock/colon.png", "w": 20, "h": clock_h}
    metrics["clockAod"][":"] = {"src": "clock_aod/colon.png", "w": 20, "h": clock_h}

    # 2. Seconds SS metrics (actual 0..9 sprites generated per theme in themes/<key>/sec/)
    sec_h = 42
    for ch in "0123456789":
        metrics["seconds"][ch] = {"src": f"themes/stealth/sec/{ch}.png", "w": 24, "h": sec_h}

    # 3. Medium TEXT_IMG digits (28px bold white) — Current Temp & Hybrid Charge
    md_h = 28
    for ch in "0123456789":
        render_glyph(ch, FONT_BOLD, 25, md_h, C_WHITE, condense=0.92, pad_x=1, fixed_width=17).save(
            ASSETS_DIR / "digits_md" / f"{ch}.png", optimize=True
        )
    render_glyph("-", FONT_BOLD, 25, md_h, C_WHITE, condense=0.92, pad_x=1, fixed_width=10).save(
        ASSETS_DIR / "digits_md" / "minus.png", optimize=True
    )
    render_glyph("°", FONT_BOLD, 25, md_h, C_WHITE, condense=1.0, pad_x=0, fixed_width=10).save(
        ASSETS_DIR / "digits_md" / "deg.png", optimize=True
    )
    render_glyph("--", FONT_BOLD, 22, md_h, C_MID_GRAY, condense=0.90, pad_x=1, fixed_width=24).save(
        ASSETS_DIR / "digits_md" / "dash.png", optimize=True
    )

    # 4. Small TEXT_IMG digits (19px) — Min/Max temp (light gray) & Sunrise/Sunset (crisp white)
    sm_h = 19
    for folder, col in [("digits_sm", C_LIGHT_GRAY), ("digits_sm_hi", C_WHITE)]:
        for ch in "0123456789":
            render_glyph(ch, FONT_BOLD, 17, sm_h, col, condense=0.94, pad_x=1, fixed_width=11).save(
                ASSETS_DIR / folder / f"{ch}.png", optimize=True
            )
        render_glyph("-", FONT_BOLD, 17, sm_h, col, condense=0.94, pad_x=1, fixed_width=7).save(
            ASSETS_DIR / folder / "minus.png", optimize=True
        )
        render_glyph("°", FONT_BOLD, 17, sm_h, col, condense=1.0, pad_x=0, fixed_width=7).save(
            ASSETS_DIR / folder / "deg.png", optimize=True
        )
        render_colon_glyph(sm_h, col, width=6, dot_r=1.6).save(
            ASSETS_DIR / folder / "colon.png", optimize=True
        )
        render_glyph("--", FONT_BOLD, 16, sm_h, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=18).save(
            ASSETS_DIR / folder / "dash.png", optimize=True
        )
        render_glyph("--:--", FONT_BOLD, 16, sm_h, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=40).save(
            ASSETS_DIR / folder / "dash_time.png", optimize=True
        )

    # 5. Distance TEXT_IMG digits (21px crisp bold white, dot, km/mi units, dash fallback)
    dh = 21
    for ch in "0123456789":
        render_glyph(ch, FONT_BOLD, 19, dh, C_WHITE, condense=0.95, pad_x=1, fixed_width=12).save(
            ASSETS_DIR / "digits_dist" / f"{ch}.png", optimize=True
        )
    render_glyph(".", FONT_BOLD, 19, dh, C_WHITE, condense=1.0, pad_x=0, fixed_width=6).save(
        ASSETS_DIR / "digits_dist" / "dot.png", optimize=True
    )
    km_raw = render_glyph("km", FONT_BOLD, 18, dh, C_WHITE, condense=0.95, pad_x=1)
    km_img = Image.new("RGBA", (km_raw.width + 4, dh), (0, 0, 0, 0))
    km_img.alpha_composite(km_raw, (4, 0))
    km_img.save(ASSETS_DIR / "digits_dist" / "km.png", optimize=True)

    mi_raw = render_glyph("mi", FONT_BOLD, 18, dh, C_WHITE, condense=0.95, pad_x=1)
    mi_img = Image.new("RGBA", (mi_raw.width + 4, dh), (0, 0, 0, 0))
    mi_img.alpha_composite(mi_raw, (4, 0))
    mi_img.save(ASSETS_DIR / "digits_dist" / "mi.png", optimize=True)

    render_glyph("-- km", FONT_BOLD, 18, dh, C_MID_GRAY, condense=0.94, pad_x=1).save(
        ASSETS_DIR / "digits_dist" / "dash.png", optimize=True
    )

    js_lines = [
        "// Auto-generated by scripts/generate_assets.py — do not edit manually.",
        f"export const GLYPH_METRICS = {json.dumps(metrics, indent=2)}",
        "",
    ]
    METRICS_OUT.write_text("\n".join(js_lines), encoding="utf-8")
    return metrics


def _make_icon_img(w, h, draw_fn) -> Image.Image:
    ss = 4
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_fn(d, ss)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def generate_neutral_icons():
    """Generate theme-independent neutral light-gray min/max weather arrow icons."""
    out = ASSETS_DIR / "icons"

    def draw_arrow_down(d, s):
        d.line([5 * s, 2.5 * s, 5 * s, 10.5 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))
        d.line([2.2 * s, 7.8 * s, 5 * s, 11 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))
        d.line([7.8 * s, 7.8 * s, 5 * s, 11 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))

    _make_icon_img(10, 14, draw_arrow_down).save(out / "temp_min.png", optimize=True)

    def draw_arrow_up(d, s):
        d.line([5 * s, 3.5 * s, 5 * s, 11.5 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))
        d.line([2.2 * s, 6.2 * s, 5 * s, 3.0 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))
        d.line([7.8 * s, 6.2 * s, 5 * s, 3.0 * s], fill=C_LIGHT_GRAY, width=int(1.6 * s))

    _make_icon_img(10, 14, draw_arrow_up).save(out / "temp_max.png", optimize=True)


def render_curved_label(
    text: str,
    radius: float,
    top_arc: bool,
    font_size: int,
    color: tuple,
    crop_box: tuple,
    char_spacing_deg: float = 0.0,
) -> Image.Image:
    """
    Render crisp 3x-supersampled text curving along a circle centered at (CX, CY),
    reading left-to-right on both top (convex) and bottom (concave) arcs.
    """
    ss = 3
    full = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    font = ImageFont.truetype(FONT_BOLD, int(font_size * ss))

    # Measure individual character advance widths
    advances = []
    for ch in text:
        w_adv = font.getlength(ch)
        advances.append(w_adv)

    # Convert pixel advances to angular advances along the arc radius
    rad_px = radius * ss
    ang_advances = [(w / rad_px) * (180.0 / math.pi) + char_spacing_deg for w in advances]
    total_ang = sum(ang_advances)

    cur_ang = -total_ang / 2.0
    for ch, ang_w in zip(text, ang_advances):
        mid_ang = cur_ang + ang_w / 2.0
        cur_ang += ang_w
        if ch == " ":
            continue

        # Render single glyph centered in a scratch tile
        tile_sz = int(font_size * ss * 2.2)
        tile = Image.new("RGBA", (tile_sz, tile_sz), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        bbox = td.textbbox((0, 0), ch, font=font)
        gw = bbox[2] - bbox[0]
        gh = bbox[3] - bbox[1]
        td.text(((tile_sz - gw) / 2.0 - bbox[0], (tile_sz - gh) / 2.0 - bbox[1]), ch, font=font, fill=color)

        if top_arc:
            # 0° is 12 o'clock; mid_ang goes left (-ve) to right (+ve)
            clock_deg = mid_ang
            rot_deg = -mid_ang  # PIL rotate is CCW
        else:
            # 180° is 6 o'clock; reading left-to-right means clock_deg goes 180+half -> 180-half
            clock_deg = 180.0 - mid_ang
            rot_deg = mid_ang

        rot = tile.rotate(rot_deg, resample=Image.Resampling.BICUBIC)
        rad = math.radians(clock_deg - 90.0)
        px = int(round(CX * ss + math.cos(rad) * rad_px - rot.width / 2.0))
        py = int(round(CY * ss + math.sin(rad) * rad_px - rot.height / 2.0))
        full.alpha_composite(rot, (px, py))

    full_1x = full.resize((W, H), Image.Resampling.LANCZOS)
    bx, by, bw, bh = crop_box
    return full_1x.crop((bx, by, bx + bw, by + bh))


def generate_curved_labels():
    """Generate curved neutral-gray STRESS and HYBRID CHARGE label sprites."""
    ldir = ASSETS_DIR / "labels"
    ldir.mkdir(parents=True, exist_ok=True)

    stress_lbl = render_curved_label(
        "STRESS",
        radius=173.0,
        top_arc=True,
        font_size=14,
        color=C_MID_GRAY,
        crop_box=(180, 56, 120, 24),
        char_spacing_deg=0.45,
    )
    stress_lbl.save(ldir / "stress.png", optimize=True)

    hybrid_lbl = render_curved_label(
        "HYBRID CHARGE",
        radius=172.0,
        top_arc=False,
        font_size=13,
        color=C_MID_GRAY,
        crop_box=(150, 394, 180, 30),
        char_spacing_deg=0.35,
    )
    hybrid_lbl.save(ldir / "hybrid_charge.png", optimize=True)


def _darken_rgba(col: tuple, factor: float) -> tuple:
    return (
        max(0, int(round(col[0] * factor))),
        max(0, int(round(col[1] * factor))),
        max(0, int(round(col[2] * factor))),
        col[3],
    )


def _draw_arc_wedge(d: ImageDraw.ImageDraw, scx: float, scy: float, r_in: float, r_out: float, deg0: float, deg1: float, fill: tuple, steps: int = 20):
    """Draw a crisp radial annular arc segment between two clock angles (0° = 12 o'clock)."""
    outer = []
    inner = []
    for k in range(steps + 1):
        t = k / float(steps)
        ang = deg0 + (deg1 - deg0) * t
        rad = math.radians(ang - 90.0)
        ca, sa = math.cos(rad), math.sin(rad)
        outer.append((scx + ca * r_out, scy + sa * r_out))
        inner.append((scx + ca * r_in, scy + sa * r_in))
    poly = outer + list(reversed(inner))
    d.polygon(poly, fill=fill)


def draw_segmented_arc(
    img: Image.Image,
    cx: int,
    cy: int,
    radius: float,
    start_clock_deg: float,
    end_clock_deg: float,
    level: float,
    line_width: float,
    active_col: tuple,
    track_col: tuple,
    num_segments: int = 6,
    gap_deg: float = 2.1,
):
    """
    Render a 3x-supersampled curved segmented progress bar with crisp radial dividers
    and subtle dark shading across empty segments.
    Supports both top arcs (-35° -> +35°) and mirrored bottom arcs (215° -> 145°).
    """
    ss = 3
    overlay = Image.new("RGBA", (img.width * ss, img.height * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    scx, scy = cx * ss, cy * ss
    r_in = (radius - line_width / 2.0) * ss
    r_out = (radius + line_width / 2.0) * ss

    total_span = end_clock_deg - start_clock_deg  # +70 for top, -70 for bottom
    direction = 1.0 if total_span >= 0 else -1.0
    abs_span = abs(total_span)
    seg_span = (abs_span - gap_deg * (num_segments - 1)) / float(num_segments)

    frac = max(0.0, min(1.0, level / 100.0))
    filled_segs = frac * num_segments

    for s in range(num_segments):
        a0 = start_clock_deg + direction * s * (seg_span + gap_deg)
        a1 = a0 + direction * seg_span

        # Subtle shading gradient across empty segments (darker toward far right)
        empty_shade = 1.0 - 0.28 * (s / max(1.0, float(num_segments - 1)))
        seg_track = _darken_rgba(track_col, empty_shade)

        if s + 1 <= filled_segs + 1e-4:
            _draw_arc_wedge(d, scx, scy, r_in, r_out, a0, a1, active_col)
        elif s < filled_segs - 1e-4:
            part = filled_segs - s
            amid = a0 + (a1 - a0) * part
            _draw_arc_wedge(d, scx, scy, r_in, r_out, a0, amid, active_col)
            _draw_arc_wedge(d, scx, scy, r_in, r_out, amid, a1, seg_track)
        else:
            _draw_arc_wedge(d, scx, scy, r_in, r_out, a0, a1, seg_track)

    img.alpha_composite(overlay.resize(img.size, Image.Resampling.LANCZOS))


STRESS_BOX = (114, 36, 252, 62)
HYBRID_BOX = (114, 382, 252, 62)
ARC_FRAMES = 21

COMPASS_LABEL_RADIUS = 222.5
COMPASS_TICK_RADIUS = 222.5
COMPASS_TICK_OFFSETS = (30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0)
COMPASS_CARDINAL_SPECS = [
    ("N", 0.0, "n.png", 26, 26, 19),
    ("E", 90.0, "e.png", 24, 24, 17),
    ("S", 180.0, "s.png", 24, 24, 17),
    ("W", 270.0, "w.png", 24, 24, 17),
]


def _render_cardinal_sprite(letter: str, cw: int, ch: int, font_sz: int, col: tuple) -> Image.Image:
    """
    Render upright cardinal letter over a #0C0C0C circular bezel backing disc so it
    cleanly covers static bezel ticks underneath as it orbits at 50 FPS.
    """
    ss = 3
    hi = Image.new("RGBA", (cw * ss, ch * ss), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    pad = 1.0 * ss
    hd.ellipse([pad, pad, cw * ss - pad, ch * ss - pad], fill=(12, 12, 12, 248))
    font = ImageFont.truetype(FONT_CLOCK, font_sz * ss)
    bbox = font.getbbox(letter)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (cw * ss - tw) / 2.0 - bbox[0]
    ty = (ch * ss - th) / 2.0 - bbox[1]
    hd.text((tx, ty), letter, font=font, fill=col)
    return hi.resize((cw, ch), Image.Resampling.LANCZOS)


def _render_tick_sprite(col: tuple) -> Image.Image:
    """Render a crisp 20x20 theme-accent radial bezel tick with dark backing halo."""
    ss = 3
    tw_px, th_px = 20, 20
    tick_hi = Image.new("RGBA", (tw_px * ss, th_px * ss), (0, 0, 0, 0))
    td = ImageDraw.Draw(tick_hi)
    cx_t, cy_t = (tw_px * ss) / 2.0, (th_px * ss) / 2.0
    td.rounded_rectangle(
        [cx_t - 3.6 * ss, cy_t - 8.4 * ss, cx_t + 3.6 * ss, cy_t + 8.4 * ss],
        radius=1.8 * ss,
        fill=(12, 12, 12, 242),
    )
    td.rounded_rectangle(
        [cx_t - 1.9 * ss, cy_t - 7.6 * ss, cx_t + 1.9 * ss, cy_t + 7.6 * ss],
        radius=0.8 * ss,
        fill=col,
    )
    return tick_hi.resize((tw_px, th_px), Image.Resampling.LANCZOS)


def generate_shared_compass_assets() -> dict:
    """Generate theme-neutral upright white E, S, W compass sprites with dark pill backing."""
    card_dir = ASSETS_DIR / "compass"
    card_dir.mkdir(parents=True, exist_ok=True)

    white_cards = {}
    for letter, _offset, fname, cw, ch, font_sz in COMPASS_CARDINAL_SPECS:
        if letter == "N":
            continue
        sp = _render_cardinal_sprite(letter, cw, ch, font_sz, C_WHITE)
        sp.save(card_dir / fname, optimize=True)
        white_cards[letter] = sp

    return white_cards


def generate_theme_assets():
    """Generate lightweight tinted accent sprites and segmented arc frames for all 6 themes."""
    sx, sy, sw, sh = STRESS_BOX
    hx, hy, hw, hh = HYBRID_BOX

    for t in THEMES:
        col = t["rgba"]
        track_col = t["track"]
        tdir = ASSETS_DIR / "themes" / t["key"]

        # 1. Upright compass 'N' (26x26) + theme-accent orbiting radial tick (20x20)
        _render_cardinal_sprite("N", 26, 26, 19, col).save(tdir / "n.png", optimize=True)
        _render_tick_sprite(col).save(tdir / "tick.png", optimize=True)

        # 2. Bold Seconds 0..9 (42px tall, fixed_width=24)
        for ch in "0123456789":
            render_glyph(
                ch,
                FONT_CLOCK,
                font_size=38,
                target_h=42,
                color=col,
                condense=0.88,
                pad_x=1,
                extra_bold_px=1.0,
                fixed_width=24,
            ).save(tdir / "sec" / f"{ch}.png", optimize=True)

        # 3. Theme-tinted Expedition Icons
        idir = tdir / "icons"

        # 3a. Thermometer (20x24)
        def draw_thermo(d, s, c=col):
            d.rounded_rectangle([6.5 * s, 1.5 * s, 12.5 * s, 15.5 * s], radius=3.0 * s, outline=c, width=int(1.6 * s))
            d.ellipse([4.5 * s, 13.5 * s, 14.5 * s, 22.8 * s], outline=c, width=int(1.6 * s), fill=(10, 10, 10, 255))
            d.ellipse([6.8 * s, 15.8 * s, 12.2 * s, 20.6 * s], fill=c)
            d.line([9.5 * s, 7.5 * s, 9.5 * s, 18.0 * s], fill=c, width=int(2.0 * s))
            for ty in (5.0, 8.2, 11.4):
                d.line([14.2 * s, ty * s, 17.0 * s, ty * s], fill=c, width=int(1.3 * s))

        _make_icon_img(20, 24, draw_thermo).save(idir / "thermo.png", optimize=True)

        # 3b. Sunrise (24x20)
        def draw_sunrise(d, s, c=col):
            d.line([2.0 * s, 14.6 * s, 22.0 * s, 14.6 * s], fill=c, width=int(1.6 * s))
            d.line([5.0 * s, 17.6 * s, 19.0 * s, 17.6 * s], fill=c, width=int(1.3 * s))
            d.pieslice([6.8 * s, 9.6 * s, 17.2 * s, 20.0 * s], start=180, end=360, fill=c)
            for ang in (-150, -120, -60, -30):
                rad = math.radians(ang)
                x0 = 12.0 * s + math.cos(rad) * 6.5 * s
                y0 = 14.5 * s + math.sin(rad) * 6.5 * s
                x1 = 12.0 * s + math.cos(rad) * 9.0 * s
                y1 = 14.5 * s + math.sin(rad) * 9.0 * s
                d.line([x0, y0, x1, y1], fill=c, width=int(1.4 * s))
            d.line([12.0 * s, 2.0 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))
            d.line([9.5 * s, 4.4 * s, 12.0 * s, 1.8 * s], fill=c, width=int(1.5 * s))
            d.line([14.5 * s, 4.4 * s, 12.0 * s, 1.8 * s], fill=c, width=int(1.5 * s))

        _make_icon_img(24, 20, draw_sunrise).save(idir / "sunrise.png", optimize=True)

        # 3c. Sunset (24x20)
        def draw_sunset(d, s, c=col):
            d.line([2.0 * s, 14.6 * s, 22.0 * s, 14.6 * s], fill=c, width=int(1.6 * s))
            d.line([5.0 * s, 17.6 * s, 19.0 * s, 17.6 * s], fill=c, width=int(1.3 * s))
            d.pieslice([6.8 * s, 9.6 * s, 17.2 * s, 20.0 * s], start=180, end=360, fill=c)
            for ang in (-150, -120, -60, -30):
                rad = math.radians(ang)
                x0 = 12.0 * s + math.cos(rad) * 6.5 * s
                y0 = 14.5 * s + math.sin(rad) * 6.5 * s
                x1 = 12.0 * s + math.cos(rad) * 9.0 * s
                y1 = 14.5 * s + math.sin(rad) * 9.0 * s
                d.line([x0, y0, x1, y1], fill=c, width=int(1.4 * s))
            d.line([12.0 * s, 1.8 * s, 12.0 * s, 7.6 * s], fill=c, width=int(1.5 * s))
            d.line([9.5 * s, 5.2 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))
            d.line([14.5 * s, 5.2 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))

        _make_icon_img(24, 20, draw_sunset).save(idir / "sunset.png", optimize=True)

        # 3d. Prominent Alpine Mountain Silhouette (42x24) — centered above altitude value
        def draw_altitude(d, s, c=col):
            # Solid alpine massif silhouette
            d.polygon(
                [
                    (2.0 * s, 22.0 * s),
                    (11.5 * s, 9.5 * s),
                    (15.2 * s, 13.8 * s),
                    (22.0 * s, 2.2 * s),
                    (31.5 * s, 14.2 * s),
                    (34.2 * s, 11.2 * s),
                    (40.0 * s, 22.0 * s),
                ],
                fill=c,
            )
            # Crisp dark alpine ridge shadow cutout inside the main peak (matches reference silhouette)
            d.polygon(
                [
                    (22.0 * s, 6.0 * s),
                    (17.5 * s, 14.2 * s),
                    (20.6 * s, 12.6 * s),
                    (22.6 * s, 15.8 * s),
                    (24.6 * s, 11.4 * s),
                ],
                fill=(6, 6, 6, 255),
            )

        _make_icon_img(42, 24, draw_altitude).save(idir / "altitude.png", optimize=True)

        # 3e. Distance route pins + dashed trail (22x22)
        def draw_distance(d, s, c=col):
            d.ellipse([1.8 * s, 7.2 * s, 9.2 * s, 14.6 * s], fill=c)
            d.polygon([(2.6 * s, 12.2 * s), (8.4 * s, 12.2 * s), (5.5 * s, 18.2 * s)], fill=c)
            d.ellipse([4.0 * s, 9.4 * s, 7.0 * s, 12.4 * s], fill=(8, 8, 8, 255))
            d.ellipse([12.8 * s, 1.6 * s, 20.2 * s, 9.0 * s], fill=c)
            d.polygon([(13.6 * s, 6.6 * s), (19.4 * s, 6.6 * s), (16.5 * s, 12.4 * s)], fill=c)
            d.ellipse([15.0 * s, 3.8 * s, 18.0 * s, 6.8 * s], fill=(8, 8, 8, 255))
            for px, py in [(8.5, 17.8), (11.5, 16.4), (13.8, 14.2)]:
                d.ellipse([(px - 1.1) * s, (py - 1.1) * s, (px + 1.1) * s, (py + 1.1) * s], fill=c)

        _make_icon_img(22, 22, draw_distance).save(idir / "distance.png", optimize=True)

        # 3f. Steps footprints (20x20)
        def draw_steps(d, s, c=col):
            d.ellipse([3.0 * s, 2.2 * s, 8.6 * s, 10.6 * s], fill=c)
            d.ellipse([4.2 * s, 11.4 * s, 8.0 * s, 15.0 * s], fill=c)
            d.ellipse([11.2 * s, 5.2 * s, 16.8 * s, 13.6 * s], fill=c)
            d.ellipse([11.8 * s, 14.4 * s, 15.6 * s, 18.0 * s], fill=c)

        _make_icon_img(20, 20, draw_steps).save(idir / "steps.png", optimize=True)

        # 3g. Solid Heart (20x20)
        def draw_heart(d, s, c=col):
            pts = []
            for k in range(64):
                theta = (k / 64.0) * 2.0 * math.pi
                hx = 16.0 * (math.sin(theta) ** 3)
                hy = -(13.0 * math.cos(theta) - 5.0 * math.cos(2 * theta) - 2.0 * math.cos(3 * theta) - math.cos(4 * theta))
                pts.append(((10.0 + hx * 0.48) * s, (9.4 + hy * 0.48) * s))
            d.polygon(pts, fill=c)

        _make_icon_img(20, 20, draw_heart).save(idir / "heart.png", optimize=True)

        # 3h. Horizontal Battery with steel frame + theme-accent charge fill (24x16)
        def draw_batt_normal(d, s, c=col):
            frame_col = (154, 154, 154, 255)
            d.rounded_rectangle([1.2 * s, 2.2 * s, 20.2 * s, 13.8 * s], radius=2.2 * s, outline=frame_col, width=int(1.6 * s))
            d.rounded_rectangle([20.6 * s, 5.4 * s, 22.8 * s, 10.6 * s], radius=1.0 * s, fill=frame_col)
            d.rounded_rectangle([3.6 * s, 4.5 * s, 16.6 * s, 11.5 * s], radius=1.0 * s, fill=c)

        _make_icon_img(24, 16, draw_batt_normal).save(idir / "battery.png", optimize=True)

        # 3i. Low Battery (<=20%): theme-accent frame + single low bar (24x16)
        def draw_batt_low(d, s, c=col):
            d.rounded_rectangle([1.2 * s, 2.2 * s, 20.2 * s, 13.8 * s], radius=2.2 * s, outline=c, width=int(1.6 * s))
            d.rounded_rectangle([20.6 * s, 5.4 * s, 22.8 * s, 10.6 * s], radius=1.0 * s, fill=c)
            d.rounded_rectangle([3.6 * s, 4.5 * s, 7.6 * s, 11.5 * s], radius=1.0 * s, fill=c)

        _make_icon_img(24, 16, draw_batt_low).save(idir / "battery_low.png", optimize=True)

        # 4. Top Stress 6-segment curved bar: 21 frames (0..100% in 5% steps)
        sdir = tdir / "stress"
        for i in range(ARC_FRAMES):
            level = i * 100.0 / (ARC_FRAMES - 1)
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_segmented_arc(full, CX, CY, 191.0, -35.0, 35.0, level, 9.5, col, track_col, num_segments=6, gap_deg=2.1)
            full.crop((sx, sy, sx + sw, sy + sh)).save(sdir / f"{i}.png", optimize=True)

        # 5. Bottom Hybrid Charge 6-segment curved bar (mirrored): 21 frames (0..100% in 5% steps)
        hdir = tdir / "hybrid"
        for i in range(ARC_FRAMES):
            level = i * 100.0 / (ARC_FRAMES - 1)
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_segmented_arc(full, CX, CY, 191.0, 215.0, 145.0, level, 9.5, col, track_col, num_segments=6, gap_deg=2.1)
            full.crop((hx, hy, hx + hw, hy + hh)).save(hdir / f"{i}.png", optimize=True)


def paste_digit_string(
    canvas: Image.Image,
    folder: Path,
    text: str,
    x: int,
    y: int,
    space: int = 1,
    align: str = "left",
    deg_path: Path = None,
):
    glyphs = []
    for ch in text:
        if ch == "-":
            p = folder / "minus.png"
        elif ch == "°":
            p = deg_path if deg_path is not None else folder / "deg.png"
        elif ch == ":":
            p = folder / "colon.png"
        else:
            p = folder / f"{ch}.png"
        if p.exists():
            glyphs.append(Image.open(p).convert("RGBA"))
    if not glyphs:
        return
    total_w = sum(g.width for g in glyphs) + space * max(0, len(glyphs) - 1)
    cx = x
    if align == "center":
        cx = x - total_w // 2
    elif align == "right":
        cx = x - total_w
    for g in glyphs:
        canvas.alpha_composite(g, (cx, y))
        cx += g.width + space


def measure_aod_opr(canvas: Image.Image) -> float:
    px = canvas.load()
    lit = 0
    total = 0
    r2 = (W // 2) ** 2
    for y in range(H):
        dy = y - CY
        for x in range(W):
            dx = x - CX
            if dx * dx + dy * dy <= r2:
                total += 1
                r, g, b, a = px[x, y]
                if a > 12 and (r > 12 or g > 12 or b > 12):
                    lit += 1
    return (lit / float(total)) * 100.0


def render_clock_into(canvas: Image.Image, metrics: dict, time_str: str, sec_str: str, is_aod: bool, theme_key: str = "stealth"):
    gset = metrics["clockAod"] if is_aod else metrics["clock"]
    chars = list(time_str)
    gap = 4
    hhmm_w = sum(gset[c]["w"] for c in chars) + gap * (len(chars) - 1)

    if is_aod:
        start_x = round((W - hhmm_w) / 2)
    else:
        sec_w = metrics["seconds"][sec_str[0]]["w"] + metrics["seconds"][sec_str[1]]["w"] + 1
        total_w = hhmm_w + 10 + sec_w
        start_x = round((W - total_w) / 2)

    cur_x = start_x
    clock_y = 196
    for c in chars:
        src_rel = gset[c]["src"]
        im = Image.open(ASSETS_DIR / src_rel).convert("RGBA")
        canvas.alpha_composite(im, (cur_x, clock_y))
        cur_x += gset[c]["w"] + gap

    if not is_aod and sec_str:
        sx = cur_x - gap + 10
        sy = 224
        for sc in sec_str:
            im = Image.open(ASSETS_DIR / "themes" / theme_key / "sec" / f"{sc}.png").convert("RGBA")
            canvas.alpha_composite(im, (sx, sy))
            sx += metrics["seconds"][sc]["w"] + 1


def render_normal_frame(
    bg: Image.Image,
    metrics: dict,
    white_cards: dict,
    theme: dict,
    preview_heading: float = 0.0,
) -> Image.Image:
    tkey = theme["key"]
    col = theme["rgba"]
    tdir = ASSETS_DIR / "themes" / tkey
    idir = tdir / "icons"

    f_date = ImageFont.truetype(FONT_BOLD, 19)
    f_alt = ImageFont.truetype(FONT_BOLD, 20)
    f_metric = ImageFont.truetype(FONT_BOLD, 19)
    f_stress = ImageFont.truetype(FONT_BOLD, 28)

    normal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    normal.alpha_composite(bg)

    # Orbiting 8 accent compass ticks
    tick_img = Image.open(tdir / "tick.png").convert("RGBA")
    for offset_deg in COMPASS_TICK_OFFSETS:
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        rot = tick_img.rotate(-screen_deg, resample=Image.Resampling.BICUBIC)
        px = int(round(CX + math.cos(rad) * COMPASS_TICK_RADIUS - rot.width / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_TICK_RADIUS - rot.height / 2.0))
        normal.alpha_composite(rot, (px, py))

    # Orbiting upright N, E, S, W cardinals
    n_img = Image.open(tdir / "n.png").convert("RGBA")
    for letter, offset_deg, _fname, cw, ch, _fs in COMPASS_CARDINAL_SPECS:
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        px = int(round(CX + math.cos(rad) * COMPASS_LABEL_RADIUS - cw / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_LABEL_RADIUS - ch / 2.0))
        normal.alpha_composite(n_img if letter == "N" else white_cards[letter], (px, py))

    d = ImageDraw.Draw(normal)

    # Top Stress segmented arc (frame 6 ~ 30% for preview stress=32) + curved STRESS label + value
    normal.alpha_composite(Image.open(tdir / "stress" / "6.png").convert("RGBA"), (STRESS_BOX[0], STRESS_BOX[1]))
    normal.alpha_composite(Image.open(ASSETS_DIR / "labels" / "stress.png").convert("RGBA"), (180, 56))
    d.text((CX, 94), "32", font=f_stress, fill=C_WHITE, anchor="mm")

    # Upper-Left Weather block
    normal.alpha_composite(Image.open(idir / "thermo.png"), (84, 124))
    paste_digit_string(normal, ASSETS_DIR / "digits_md", "14°", 108, 122, space=1)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_min.png"), (76, 157))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "7°", 88, 155, space=1)
    d.text((123, 164), "/", font=ImageFont.truetype(FONT_REG, 16), fill=C_LIGHT_GRAY, anchor="mm")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_max.png"), (130, 157))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "19°", 142, 155, space=1)

    # Upper-Right Sunrise / Sunset block (values left, icons right)
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "07:38", 374, 127, space=1, align="right")
    normal.alpha_composite(Image.open(idir / "sunrise.png"), (378, 124))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "16:45", 374, 153, space=1, align="right")
    normal.alpha_composite(Image.open(idir / "sunset.png"), (378, 151))

    # Central Date with two flanking accent dots + bold 98px HH:MM + 42px SS
    d.ellipse([174 - 3, 181 - 3, 174 + 3, 181 + 3], fill=col)
    d.ellipse([306 - 3, 181 - 3, 306 + 3, 181 + 3], fill=col)
    d.text((CX, 181), "GIO 17 DIC", font=f_date, fill=C_WHITE, anchor="mm")
    render_clock_into(normal, metrics, "10:09", "36", is_aod=False, theme_key=tkey)

    # Lower-Center Altitude (prominent mountain centered above value)
    normal.alpha_composite(Image.open(idir / "altitude.png"), (219, 299))
    d.text((CX, 338), "1,240 m", font=f_alt, fill=C_WHITE, anchor="mm")

    # Lower-Left Activity (Distance & Steps, icons left)
    normal.alpha_composite(Image.open(idir / "distance.png"), (70, 309))
    d.text((96, 320), "6.8 km", font=f_metric, fill=C_WHITE, anchor="lm")
    normal.alpha_composite(Image.open(idir / "steps.png"), (80, 338))
    d.text((105, 348), "8,940", font=f_metric, fill=C_WHITE, anchor="lm")

    # Lower-Right Health & Battery (values right-aligned left of icons, icons right)
    d.text((382, 320), "64 bpm", font=f_metric, fill=C_WHITE, anchor="rm")
    normal.alpha_composite(Image.open(idir / "heart.png"), (388, 310))
    d.text((372, 348), "86%", font=f_metric, fill=C_WHITE, anchor="rm")
    normal.alpha_composite(Image.open(idir / "battery.png"), (378, 340))

    # Bottom Hybrid Charge (82 value + curved HYBRID CHARGE label + segmented bottom arc frame 16 ~ 80%)
    paste_digit_string(normal, ASSETS_DIR / "digits_md", "82", CX, 368, space=1, align="center")
    normal.alpha_composite(Image.open(ASSETS_DIR / "labels" / "hybrid_charge.png").convert("RGBA"), (150, 394))
    normal.alpha_composite(Image.open(tdir / "hybrid" / "16.png").convert("RGBA"), (HYBRID_BOX[0], HYBRID_BOX[1]))

    return normal


def generate_editor_and_previews(bg: Image.Image, metrics: dict, white_cards: dict):
    edir = ASSETS_DIR / "editor"
    edir.mkdir(parents=True, exist_ok=True)

    mask_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(mask_img).ellipse([2, 2, W - 2, H - 2], fill=(0, 0, 0, 190))
    mask_img.save(edir / "mask.png", optimize=True)

    sel_sz = 260
    for fname, col, wd in [("select.png", (255, 255, 255, 235), 4), ("unselect.png", (110, 110, 110, 160), 2)]:
        fr = Image.new("RGBA", (sel_sz * 2, sel_sz * 2), (0, 0, 0, 0))
        ImageDraw.Draw(fr).ellipse([4, 4, sel_sz * 2 - 4, sel_sz * 2 - 4], outline=col, width=wd * 2)
        fr.resize((sel_sz, sel_sz), Image.Resampling.LANCZOS).save(edir / fname, optimize=True)

    tw, th = 240, 36
    tips = Image.new("RGBA", (tw * 2, th * 2), (0, 0, 0, 0))
    ImageDraw.Draw(tips).rounded_rectangle(
        [2, 2, tw * 2 - 2, th * 2 - 2], radius=34, fill=(18, 18, 18, 230), outline=(72, 72, 72, 255), width=2
    )
    tips.resize((tw, th), Image.Resampling.LANCZOS).save(edir / "tips.png", optimize=True)

    theme_frames = {}
    for t in THEMES:
        frame = render_normal_frame(bg, metrics, white_cards, t, preview_heading=0.0)
        theme_frames[t["key"]] = frame
        frame.resize((sel_sz, sel_sz), Image.Resampling.LANCZOS).save(edir / f"theme_{t['key']}.png", optimize=True)

    default_frame = theme_frames["stealth"]
    default_frame.save(DOCS_DIR / "preview-normal.png", optimize=True)
    default_frame.resize((324, 324), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icon.png", optimize=True)

    # 6-theme grid preview
    cell = 260
    pad = 24
    label_h = 28
    grid_w = pad * 4 + cell * 3
    grid_h = pad * 3 + (cell + label_h) * 2
    grid = Image.new("RGBA", (grid_w, grid_h), (8, 8, 8, 255))
    gd = ImageDraw.Draw(grid)
    f_cap = ImageFont.truetype(FONT_BOLD, 16)
    for idx, t in enumerate(THEMES):
        row, col_i = divmod(idx, 3)
        gx = pad + col_i * (cell + pad)
        gy = pad + row * (cell + label_h + pad)
        mini = theme_frames[t["key"]].resize((cell, cell), Image.Resampling.LANCZOS)
        grid.alpha_composite(mini, (gx, gy))
        gd.text((gx + cell // 2, gy + cell + 6), t["name"], font=f_cap, fill=t["rgba"], anchor="mt")
    grid.save(DOCS_DIR / "preview-themes.png", optimize=True)

    # AOD preview + OPR verification
    f_date = ImageFont.truetype(FONT_BOLD, 19)

    def build_aod_frame(t_str: str) -> Image.Image:
        aod = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        ad = ImageDraw.Draw(aod)
        ad.text((CX, 181), "GIO 17 DIC", font=f_date, fill=(158, 158, 158, 255), anchor="mm")
        render_clock_into(aod, metrics, t_str, "", is_aod=True, theme_key="stealth")
        return aod

    aod_1009 = build_aod_frame("10:09")
    aod_8888 = build_aod_frame("88:88")
    opr_1009 = measure_aod_opr(aod_1009)
    opr_8888 = measure_aod_opr(aod_8888)

    mask = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(mask).ellipse([4, 4, W * 2 - 4, H * 2 - 4], fill=255)
    mask_1x = mask.resize((W, H), Image.Resampling.LANCZOS)
    aod_preview = aod_1009.copy()
    aod_preview.putalpha(mask_1x)
    aod_preview.save(DOCS_DIR / "preview-aod.png", optimize=True)

    print(f"AOD OPR (10:09): {opr_1009:.2f}%  |  Worst-case (88:88): {opr_8888:.2f}%  (Zepp limit <= 10.0%)")
    assert opr_8888 <= 10.0, f"AOD OPR exceeded 10% limit: {opr_8888:.2f}%"


def main():
    ensure_dirs()
    print("Generating Expedition Open matte black + sparse light-gray isoipse background...")
    bg = generate_background()
    print("Generating bold 98px clock, AOD, and metric glyphs...")
    metrics = generate_glyphs()
    print("Generating shared neutral icons, curved labels & compass sprites...")
    generate_neutral_icons()
    generate_curved_labels()
    white_cards = generate_shared_compass_assets()
    print(f"Generating accent sprite packs & segmented arcs for {len(THEMES)} selectable color themes...")
    generate_theme_assets()
    print("Generating Watchface Edit UI assets, 6-theme previews, AOD preview & icon.png...")
    generate_editor_and_previews(bg, metrics, white_cards)
    print("All assets generated successfully!")


if __name__ == "__main__":
    main()
