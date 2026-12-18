#!/usr/bin/env python3
"""
Asset generator for ThroughTheMountains v0.1 (Zepp OS Watchface).
Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED).
Visual style: @isoipse_minimal_nero

Generates:
  - assets/trex3pro-48mm/bg.png         (480x480 topographic contours + technical bezel, transparent corners)
  - assets/trex3pro-48mm/icon.png       (324x324 watchface picker preview)
  - assets/trex3pro-48mm/clock/         (82px bold HH:MM digits + colon + 28px seconds digits)
  - assets/trex3pro-48mm/clock_aod/     (82px hollow AOD digits, OPR verified < 10%)
  - assets/trex3pro-48mm/digits_md/     (26px digits for current temp & Hybrid Charge)
  - assets/trex3pro-48mm/digits_sm/     (19px digits for min/max temp & sunrise/sunset)
  - assets/trex3pro-48mm/digits_sm_hi/  (19px bright white digits for sunrise & max temp)
  - assets/trex3pro-48mm/icons/         (minimal vector-rendered icons)
  - watchface/metrics.generated.js      (optical kerning widths & glyph metadata)
  - docs/preview-normal.png             (480x480 simulated normal display preview)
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

# @isoipse_minimal_nero Palette (neutral grays keep R == G == B for RGB565 fidelity)
C_BG = (5, 5, 5, 255)                 # #050505 deep matte black
C_ISOIPSE_MINOR = (30, 32, 34, 255)   # #1E2022 fine topographic contours
C_ISOIPSE_MAJOR = (40, 42, 45, 255)   # #282A2D index contours
C_ACCENT = (224, 90, 43, 255)         # #E05A2B orange-red technical accent
C_ACCENT_AOD = (184, 74, 36, 255)     # dimmed accent for AOD colon
C_WHITE = (255, 255, 255, 255)        # #FFFFFF primary high-contrast text
C_LIGHT_GRAY = (212, 212, 212, 255)   # #D4D4D4 secondary crisp text
C_MID_GRAY = (142, 142, 142, 255)     # #8E8E8E labels & muted icons
C_TICK_MINOR = (58, 58, 58, 255)      # #3A3A3A 1-min ticks
C_TICK_MAJOR = (110, 110, 110, 255)   # #6E6E6E 5-min ticks
C_HAIRLINE = (36, 36, 36, 255)        # #242424 structural lines & arc track
C_AOD_STROKE = (180, 180, 180, 255)   # #B4B4B4 AOD hollow stroke (>153 legibility rule)

# 6 selectable on-watch accent color themes (must match THEMES in watchface/theme.js)
THEMES = [
    {"key": "magma",    "name": "Magma Orange",   "rgba": (224, 90, 43, 255),   "aod": (184, 74, 36, 255)},
    {"key": "tactical", "name": "Tactical Green", "rgba": (122, 168, 79, 255),  "aod": (98, 136, 64, 255)},
    {"key": "arctic",   "name": "Arctic Cyan",    "rgba": (0, 184, 212, 255),   "aod": (0, 148, 172, 255)},
    {"key": "solar",    "name": "Solar Amber",    "rgba": (245, 166, 35, 255),  "aod": (196, 132, 28, 255)},
    {"key": "stealth",  "name": "Stealth Red",    "rgba": (217, 48, 37, 255),   "aod": (176, 38, 30, 255)},
    {"key": "ice",      "name": "Ice White",      "rgba": (204, 204, 204, 255), "aod": (164, 164, 164, 255)},
]


def _pick_font(primary: str, fallback: str) -> str:
    return primary if os.path.exists(primary) else fallback


# Space Grotesk Bold (700) for clock, seconds, date, and upright compass cardinals;
# JetBrains Mono Medium (500) for telemetry/data digits.
FONT_BOLD = _pick_font(
    "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_REG = _pick_font(
    "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Medium.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
FONT_SANS_BOLD = _pick_font(
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
FONT_SANS_REG = _pick_font(
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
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
        ASSETS_DIR / "editor",
        DOCS_DIR,
        METRICS_OUT.parent,
    ]
    for t in THEMES:
        base = ASSETS_DIR / "themes" / t["key"]
        dirs.extend([base, base / "sec", base / "icons", base / "hybrid"])
    for sub in dirs:
        sub.mkdir(parents=True, exist_ok=True)


def elevation_field(nx: float, ny: float) -> float:
    """
    Smooth procedural alpine terrain elevation field on normalized [-1, 1]^2.
    Produces organic, realistic topographic mountain contour rings (isoipse).
    """
    # Primary alpine summit (upper-left ridge)
    p1 = 1.25 * math.exp(-((nx + 0.42) ** 2 / 0.24 + (ny + 0.34) ** 2 / 0.19))
    # Secondary peak (lower-right massif)
    p2 = 1.15 * math.exp(-((nx - 0.48) ** 2 / 0.22 + (ny - 0.38) ** 2 / 0.26))
    # Ridge saddle connecting across the dial
    p3 = 0.72 * math.exp(-((nx + 0.05) ** 2 / 0.42 + (ny - 0.06) ** 2 / 0.14))
    # Flanking spur (upper-right)
    p4 = 0.65 * math.exp(-((nx - 0.52) ** 2 / 0.16 + (ny + 0.46) ** 2 / 0.18))
    # Lower-left valley depression
    v1 = -0.52 * math.exp(-((nx + 0.46) ** 2 / 0.18 + (ny - 0.48) ** 2 / 0.20))
    # Gentle organic ridge undulation
    wave = (
        0.14 * math.sin(2.9 * nx + 1.4 * ny + 0.6)
        + 0.09 * math.cos(3.7 * ny - 2.1 * nx - 0.3)
        + 0.05 * math.sin(5.4 * nx - 4.2 * ny)
    )
    return p1 + p2 + p3 + p4 + v1 + wave


def generate_background() -> Image.Image:
    """
    Render 480x480 background with procedural topographic contour lines (#1E2022)
    on #050505 matte black, plus technical perimeter bezel with cardinal #E05A2B accents.
    Corners outside SCREEN_R remain fully transparent (alpha 0).
    """
    ss = 2
    sw, sh = W * ss, H * ss
    scx, scy = CX * ss, CY * ss
    sr = SCREEN_R * ss

    # 1. Compute topographic contour layer at 1x+smooth (supersampled 2x via grid)
    # Using analytic gradient magnitude |grad z| so contour lines have uniform stroke thickness!
    bg = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    px = bg.load()

    step = 0.165  # elevation interval between isoipse lines
    eps = 2.0 / sw
    r_inner_sq = (216 * ss) ** 2
    r_outer_sq = sr * sr

    # Pre-evaluate elevation on a slightly coarser grid? 960x960 is ~921k pts;
    # let's evaluate at 480x480 with analytic distance-to-contour anti-aliasing for super crisp fast output!
    bg_1x = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px1 = bg_1x.load()

    for y in range(H):
        dy = y - CY
        ny = dy / float(SCREEN_R)
        for x in range(W):
            dx = x - CX
            dist_sq = dx * dx + dy * dy
            if dist_sq > SCREEN_R * SCREEN_R:
                continue

            # Soft anti-aliased outer circular edge
            dist = math.sqrt(dist_sq)
            edge_alpha = max(0.0, min(1.0, (SCREEN_R - dist) * 1.2 + 0.5))
            if edge_alpha <= 0.0:
                continue

            r_c, g_c, b_c = C_BG[0], C_BG[1], C_BG[2]

            # Draw contour lines strictly inside the inner dial (r < 212.5) so the outer
            # compass band (r = 213..238) remains pure #050505 matte black with zero overlap.
            if dist < 212.5:
                nx = dx / float(SCREEN_R)
                z = elevation_field(nx, ny)
                # Finite difference gradient in pixel units
                zx = (elevation_field(nx + 1.0 / SCREEN_R, ny) - elevation_field(nx - 1.0 / SCREEN_R, ny)) * 0.5
                zy = (elevation_field(nx, ny + 1.0 / SCREEN_R) - elevation_field(nx, ny - 1.0 / SCREEN_R)) * 0.5
                grad = math.hypot(zx, zy) + 1e-6

                # Distance in pixels to nearest contour line
                idx_f = z / step
                nearest = round(idx_f)
                dist_val = abs(idx_f - nearest) * step
                dist_px = dist_val / grad

                is_major = (int(nearest) % 4 == 0)
                half_w = 0.78 if is_major else 0.58

                # Smooth line coverage
                if dist_px < half_w + 0.85:
                    cov = max(0.0, min(1.0, (half_w + 0.85 - dist_px) / 0.95))
                    # Smooth elliptical feather behind central clock band so time pops cleanly with no visible seam
                    ell = ((x - CX) / 170.0) ** 2 + ((y - 246.0) / 62.0) ** 2
                    feather = 0.45 + 0.55 * (1.0 - math.exp(-ell * 1.4))
                    cov *= feather
                    # Fade gracefully before the dedicated #050505 outer compass band
                    if dist > 207.5:
                        cov *= max(0.0, (212.5 - dist) / 5.0)

                    line_col = C_ISOIPSE_MAJOR if is_major else C_ISOIPSE_MINOR
                    r_c = int(round(r_c + (line_col[0] - r_c) * cov))
                    g_c = int(round(g_c + (line_col[1] - g_c) * cov))
                    b_c = int(round(b_c + (line_col[2] - b_c) * cov))

            px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))

    # 2. Draw crisp 2x supersampled technical bezel & structural hairlines on overlay
    overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Outer thin bezel ring (r = 237)
    r_ring_out = 237 * ss
    draw.ellipse(
        [scx - r_ring_out, scy - r_ring_out, scx + r_ring_out, scy + r_ring_out],
        outline=(28, 28, 28, 255),
        width=2,
    )

    # Inner divider ring (r = 213) framing the dedicated pure-#050505 outer compass band
    r_ring_in = 213 * ss
    draw.ellipse(
        [scx - r_ring_in, scy - r_ring_in, scx + r_ring_in, scy + r_ring_in],
        outline=(36, 36, 36, 255),
        width=2,
    )

    # Symmetrical interrupted horizontal framing hairlines around central clock band:
    # Top (y = 172) is broken cleanly by the Date; Bottom (y = 308) is broken cleanly by Altitude.
    # NOTE: Accent end-ticks, vertical crosshair dots, and the 12 o'clock lubber triangle are
    # rendered dynamically in the active theme color so bg.png stays 100% shared across all 6 themes.
    for y_line in (172, 308):
        yl = y_line * ss
        draw.line([68 * ss, yl, 162 * ss, yl], fill=(38, 38, 38, 255), width=2)
        draw.line([318 * ss, yl, 412 * ss, yl], fill=(38, 38, 38, 255), width=2)

    # Subtle vertical quadrant divider hairlines (upper & lower data blocks)
    draw.line([scx, 108 * ss, scx, 162 * ss], fill=(34, 34, 34, 255), width=2)
    draw.line([scx, 318 * ss, scx, 372 * ss], fill=(34, 34, 34, 255), width=2)

    # Downsample overlay smoothly and composite onto bg_1x
    overlay_1x = overlay.resize((W, H), Image.Resampling.LANCZOS)
    final_bg = Image.alpha_composite(bg_1x, overlay_1x)

    # Enforce strict circular alpha mask (transparent outside SCREEN_R)
    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([scx - sr, scy - sr, scx + sr, scy + sr], fill=255)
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
    fixed_width: int = None,
) -> Image.Image:
    """Render a supersampled anti-aliased glyph PNG with optional horizontal condensation or hollow AOD stroke."""
    ss = 3
    font = ImageFont.truetype(font_path, int(font_size * ss))

    # Measure text bbox
    tmp = Image.new("RGBA", (font_size * ss * 4, font_size * ss * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0])
    th = max(1, bbox[3] - bbox[1])

    # Render tight glyph onto canvas with uniform baseline based on '0'
    ref_bbox = td.textbbox((0, 0), "0", font=font)
    ref_h = max(1, ref_bbox[3] - ref_bbox[1])

    canvas_w = tw + pad_x * 2 * ss + 12 * ss
    canvas_h = int(ref_h * 1.25)
    img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Center horizontally and align vertically to reference cap-height
    ox = (canvas_w - tw) // 2 - bbox[0]
    oy = (canvas_h - ref_h) // 2 - ref_bbox[1]
    d.text((ox, oy), text, font=font, fill=color)

    if hollow:
        # Morphological inner erosion on alpha channel to create crisp uniform hollow stroke
        alpha = img.split()[3]
        k = max(3, int(stroke_px * ss) * 2 + 1)
        if k % 2 == 0:
            k += 1
        eroded = alpha.filter(ImageFilter.MinFilter(k))
        ring_alpha = ImageChops.subtract(alpha, eroded)
        solid = Image.new("RGBA", img.size, (color[0], color[1], color[2], 255))
        solid.putalpha(ring_alpha)
        img = solid

    # Crop horizontally to non-empty alpha + pad_x
    alpha_box = img.split()[3].getbbox()
    if alpha_box:
        left = max(0, alpha_box[0] - pad_x * ss)
        right = min(canvas_w, alpha_box[2] + pad_x * ss)
        img = img.crop((left, 0, right, canvas_h))

    # Scale to target_h with optional condensation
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


def render_colon_glyph(target_h: int, color: tuple, width: int = 18, dot_r: int = 4) -> Image.Image:
    """Render a crisp geometric technical colon (two rounded square dots)."""
    ss = 3
    img = Image.new("RGBA", (width * ss, target_h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = (width * ss) // 2
    y1 = int(target_h * 0.34 * ss)
    y2 = int(target_h * 0.68 * ss)
    r = dot_r * ss
    d.rounded_rectangle([cx - r, y1 - r, cx + r, y1 + r], radius=int(r * 0.35), fill=color)
    d.rounded_rectangle([cx - r, y2 - r, cx + r, y2 + r], radius=int(r * 0.35), fill=color)
    return img.resize((width, target_h), Image.Resampling.LANCZOS)


def generate_glyphs() -> dict:
    """Generate all clock, AOD, and metric bitmap fonts and return optical kerning metrics."""
    metrics = {
        "clock": {},
        "clockAod": {},
        "seconds": {},
    }

    # 1. Main Digital Clock HH:MM (106px height, Space Grotesk Bold 700, pure white)
    clock_h = 106
    for ch in "0123456789":
        im = render_glyph(
            ch,
            FONT_BOLD,
            font_size=98,
            target_h=clock_h,
            color=C_WHITE,
            condense=0.85,
            pad_x=2,
        )
        im.save(ASSETS_DIR / "clock" / f"{ch}.png", optimize=True)
        metrics["clock"][ch] = {
            "src": f"clock/{ch}.png",
            "w": im.width,
            "h": im.height,
        }

        # Matching AOD hollow glyph with identical width so Normal -> AOD never jumps!
        im_aod = render_glyph(
            ch,
            FONT_BOLD,
            font_size=98,
            target_h=clock_h,
            color=C_AOD_STROKE,
            condense=0.85,
            pad_x=2,
            hollow=True,
            stroke_px=3,
            fixed_width=im.width,
        )
        im_aod.save(ASSETS_DIR / "clock_aod" / f"{ch}.png", optimize=True)
        metrics["clockAod"][ch] = {
            "src": f"clock_aod/{ch}.png",
            "w": im_aod.width,
            "h": im_aod.height,
        }

    metrics["clock"][":"] = {"src": "themes/magma/colon.png", "w": 20, "h": clock_h}
    metrics["clockAod"][":"] = {"src": "themes/magma/colon_aod.png", "w": 20, "h": clock_h}

    # 2. Seconds SS metrics (actual 0..9 sprites are generated per theme in themes/<key>/sec/)
    sec_h = 36
    for ch in "0123456789":
        metrics["seconds"][ch] = {"src": f"themes/magma/sec/{ch}.png", "w": 21, "h": sec_h}

    # 3. Medium TEXT_IMG digits (26px height, crisp white) — Current Temp & Hybrid Charge
    md_h = 26
    for ch in "0123456789":
        im = render_glyph(ch, FONT_BOLD, 24, md_h, C_WHITE, condense=0.90, pad_x=1, fixed_width=16)
        im.save(ASSETS_DIR / "digits_md" / f"{ch}.png", optimize=True)
    render_glyph("-", FONT_BOLD, 24, md_h, C_WHITE, condense=0.90, pad_x=1, fixed_width=10).save(
        ASSETS_DIR / "digits_md" / "minus.png", optimize=True
    )
    render_glyph("--", FONT_BOLD, 22, md_h, C_MID_GRAY, condense=0.90, pad_x=1, fixed_width=24).save(
        ASSETS_DIR / "digits_md" / "dash.png", optimize=True
    )

    # 4. Small TEXT_IMG digits (19px height) — Min/Max temp & Sunrise/Sunset
    sm_h = 19
    for folder, col in [("digits_sm", C_LIGHT_GRAY), ("digits_sm_hi", C_WHITE)]:
        for ch in "0123456789":
            im = render_glyph(ch, FONT_SANS_BOLD, 17, sm_h, col, condense=0.92, pad_x=1, fixed_width=11)
            im.save(ASSETS_DIR / folder / f"{ch}.png", optimize=True)
        render_glyph("-", FONT_SANS_BOLD, 17, sm_h, col, condense=0.92, pad_x=1, fixed_width=7).save(
            ASSETS_DIR / folder / "minus.png", optimize=True
        )
        render_glyph("°", FONT_SANS_BOLD, 17, sm_h, col, condense=1.0, pad_x=0, fixed_width=7).save(
            ASSETS_DIR / folder / "deg.png", optimize=True
        )
        render_colon_glyph(sm_h, col, width=6, dot_r=1.5).save(
            ASSETS_DIR / folder / "colon.png", optimize=True
        )
        render_glyph("--", FONT_SANS_BOLD, 16, sm_h, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=18).save(
            ASSETS_DIR / folder / "dash.png", optimize=True
        )
        render_glyph("--:--", FONT_SANS_BOLD, 16, sm_h, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=40).save(
            ASSETS_DIR / folder / "dash_time.png", optimize=True
        )

    # 5. Distance TEXT_IMG digits (20px crisp white, dot, km/mi units, dash fallback)
    dh = 20
    for ch in "0123456789":
        render_glyph(ch, FONT_SANS_BOLD, 19, dh, C_WHITE, condense=0.94, pad_x=1, fixed_width=12).save(
            ASSETS_DIR / "digits_dist" / f"{ch}.png", optimize=True
        )
    render_glyph(".", FONT_SANS_BOLD, 19, dh, C_WHITE, condense=1.0, pad_x=0, fixed_width=6).save(
        ASSETS_DIR / "digits_dist" / "dot.png", optimize=True
    )
    km_raw = render_glyph("km", FONT_SANS_BOLD, 18, dh, C_WHITE, condense=0.95, pad_x=1)
    km_img = Image.new("RGBA", (km_raw.width + 5, dh), (0, 0, 0, 0))
    km_img.alpha_composite(km_raw, (5, 0))
    km_img.save(ASSETS_DIR / "digits_dist" / "km.png", optimize=True)

    mi_raw = render_glyph("mi", FONT_SANS_BOLD, 18, dh, C_WHITE, condense=0.95, pad_x=1)
    mi_img = Image.new("RGBA", (mi_raw.width + 5, dh), (0, 0, 0, 0))
    mi_img.alpha_composite(mi_raw, (5, 0))
    mi_img.save(ASSETS_DIR / "digits_dist" / "mi.png", optimize=True)

    render_glyph("-- km", FONT_SANS_BOLD, 18, dh, C_MID_GRAY, condense=0.94, pad_x=1).save(
        ASSETS_DIR / "digits_dist" / "dash.png", optimize=True
    )

    # Write JS metrics module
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
    """Generate theme-independent neutral gray icons (shared across all 6 color themes)."""
    out = ASSETS_DIR / "icons"

    def draw_arrow_down(d, s):
        d.line([5 * s, 2.5 * s, 5 * s, 10.5 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([2.2 * s, 7.8 * s, 5 * s, 11 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([7.8 * s, 7.8 * s, 5 * s, 11 * s], fill=C_MID_GRAY, width=int(1.6 * s))

    _make_icon_img(10, 14, draw_arrow_down).save(out / "temp_min.png", optimize=True)

    def draw_sunset(d, s):
        d.line([2 * s, 14.5 * s, 18 * s, 14.5 * s], fill=C_MID_GRAY, width=int(1.7 * s))
        d.arc([5 * s, 9.5 * s, 15 * s, 19.5 * s], start=180, end=360, fill=C_MID_GRAY, width=int(1.7 * s))
        d.line([10 * s, 2.0 * s, 10 * s, 7.5 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([7.2 * s, 4.8 * s, 10 * s, 7.8 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([12.8 * s, 4.8 * s, 10 * s, 7.8 * s], fill=C_MID_GRAY, width=int(1.6 * s))

    _make_icon_img(20, 18, draw_sunset).save(out / "sunset.png", optimize=True)

    def draw_steps(d, s):
        d.ellipse([3.2 * s, 3.0 * s, 7.8 * s, 10.5 * s], fill=C_MID_GRAY)
        d.ellipse([4.2 * s, 11.5 * s, 7.4 * s, 14.5 * s], fill=C_MID_GRAY)
        d.ellipse([10.2 * s, 5.5 * s, 14.8 * s, 13.0 * s], fill=C_MID_GRAY)
        d.ellipse([10.8 * s, 14.0 * s, 14.0 * s, 17.0 * s], fill=C_MID_GRAY)

    _make_icon_img(18, 18, draw_steps).save(out / "steps.png", optimize=True)

    def draw_batt_normal(d, s):
        d.rounded_rectangle([1.5 * s, 4.5 * s, 14.5 * s, 13.5 * s], radius=2.0 * s, outline=C_MID_GRAY, width=int(1.6 * s))
        d.rectangle([15.2 * s, 7.2 * s, 17.0 * s, 10.8 * s], fill=C_MID_GRAY)
        d.rectangle([3.8 * s, 6.8 * s, 7.0 * s, 11.2 * s], fill=C_MID_GRAY)
        d.rectangle([8.2 * s, 6.8 * s, 11.4 * s, 11.2 * s], fill=C_MID_GRAY)

    _make_icon_img(18, 18, draw_batt_normal).save(out / "battery.png", optimize=True)

    for legacy in ("thermo.png", "temp_max.png", "sunrise.png", "altitude.png", "distance.png", "heart.png", "battery_low.png"):
        lp = out / legacy
        if lp.exists():
            lp.unlink()


def draw_zepp_arc(
    img: Image.Image,
    cx: int,
    cy: int,
    radius: int,
    start_clock_deg: float,
    end_clock_deg: float,
    level: float,
    line_width: int,
    color: tuple,
):
    ss = 2
    overlay = Image.new("RGBA", (img.width * ss, img.height * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    frac = max(0.0, min(1.0, level / 100.0))
    cur_end = start_clock_deg + (end_clock_deg - start_clock_deg) * frac

    a0 = start_clock_deg - 90.0
    a1 = cur_end - 90.0
    if a1 < a0:
        a0, a1 = a1, a0

    r = radius * ss
    scx, scy = cx * ss, cy * ss
    d.arc([scx - r, scy - r, scx + r, scy + r], start=a0, end=a1, fill=color, width=line_width * ss)
    for ang_deg in (start_clock_deg, cur_end):
        rad = math.radians(ang_deg - 90.0)
        ex = scx + math.cos(rad) * (r - (line_width * ss) / 2.0)
        ey = scy + math.sin(rad) * (r - (line_width * ss) / 2.0)
        cr = (line_width * ss) / 2.0
        d.ellipse([ex - cr, ey - cr, ex + cr, ey + cr], fill=color)

    img.alpha_composite(overlay.resize(img.size, Image.Resampling.LANCZOS))


HYBRID_BOX = (100, 386, 280, 64)
HYBRID_FRAMES = 21
COMPASS_LABEL_RADIUS = 225.5
COMPASS_TICK_RADIUS = 226.5
COMPASS_CARDINAL_SPECS = [
    ("N", 0.0, "n.png", 24, 24, 19),
    ("E", 90.0, "e.png", 20, 20, 15),
    ("S", 180.0, "s.png", 20, 20, 15),
    ("W", 270.0, "w.png", 20, 20, 15),
]


def _render_cardinal_sprite(letter: str, cw: int, ch: int, font_sz: int, col: tuple) -> Image.Image:
    ss = 3
    hi = Image.new("RGBA", (cw * ss, ch * ss), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    font = ImageFont.truetype(FONT_BOLD, font_sz * ss)
    bbox = font.getbbox(letter)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (cw * ss - tw) / 2.0 - bbox[0]
    ty = (ch * ss - th) / 2.0 - bbox[1]
    hd.text((tx, ty), letter, font=font, fill=col)
    return hi.resize((cw, ch), Image.Resampling.LANCZOS)


def generate_shared_compass_assets() -> tuple:
    """Generate theme-neutral compass tick (20x20) and upright white E, S, W sprites."""
    ss = 3
    card_dir = ASSETS_DIR / "compass"
    card_dir.mkdir(parents=True, exist_ok=True)

    for legacy in (ASSETS_DIR / "compass_ring.png", card_dir / "n.png"):
        if legacy.exists():
            legacy.unlink()

    tw_px, th_px = 20, 20
    tick_hi = Image.new("RGBA", (tw_px * ss, th_px * ss), (0, 0, 0, 0))
    td = ImageDraw.Draw(tick_hi)
    tick_col = (186, 186, 186, 255)
    cx_t, cy_t = (tw_px * ss) / 2.0, (th_px * ss) / 2.0
    td.rounded_rectangle(
        [cx_t - 1.5 * ss, cy_t - 7.0 * ss, cx_t + 1.5 * ss, cy_t + 7.0 * ss],
        radius=1.0 * ss,
        fill=tick_col,
    )
    tick_img = tick_hi.resize((tw_px, th_px), Image.Resampling.LANCZOS)
    tick_img.save(card_dir / "tick.png", optimize=True)

    white_cards = {}
    for letter, _offset, fname, cw, ch, font_sz in COMPASS_CARDINAL_SPECS:
        if letter == "N":
            continue
        sp = _render_cardinal_sprite(letter, cw, ch, font_sz, C_WHITE)
        sp.save(card_dir / fname, optimize=True)
        white_cards[letter] = sp

    return tick_img, white_cards


def generate_theme_assets():
    """Generate lightweight tinted accent sprites for all 6 selectable watchface color themes."""
    import shutil
    for legacy_dir in (ASSETS_DIR / "hybrid", ASSETS_DIR / "clock" / "sec"):
        if legacy_dir.exists():
            shutil.rmtree(legacy_dir)
    for legacy_file in (
        ASSETS_DIR / "clock" / "colon.png",
        ASSETS_DIR / "clock_aod" / "colon.png",
        ASSETS_DIR / "digits_md" / "deg.png",
        ASSETS_DIR / "digits_sm_hi" / "deg.png",
    ):
        if legacy_file.exists():
            legacy_file.unlink()

    bx, by, bw, bh = HYBRID_BOX
    for t in THEMES:
        col = t["rgba"]
        aod_col = t["aod"]
        tdir = ASSETS_DIR / "themes" / t["key"]

        # 1. 12 o'clock lubber triangle (16x12 placed at x=232, y=23)
        def draw_lubber(d, s, c=col):
            d.polygon([(8 * s, 1 * s), (1 * s, 10 * s), (15 * s, 10 * s)], fill=c)

        _make_icon_img(16, 12, draw_lubber).save(tdir / "lubber.png", optimize=True)

        # 2. Upright compass 'N' (24x24)
        _render_cardinal_sprite("N", 24, 24, 19, col).save(tdir / "n.png", optimize=True)

        # 3. Clock colon (Normal + dimmed AOD)
        render_colon_glyph(106, col, width=20, dot_r=5).save(tdir / "colon.png", optimize=True)
        render_colon_glyph(106, aod_col, width=20, dot_r=4).save(tdir / "colon_aod.png", optimize=True)

        # 4. Degree symbols (temp current + temp max)
        render_glyph("°", FONT_BOLD, 24, 26, col, condense=1.0, pad_x=0, fixed_width=10).save(
            tdir / "deg_md.png", optimize=True
        )
        render_glyph("°", FONT_SANS_BOLD, 17, 19, col, condense=1.0, pad_x=0, fixed_width=7).save(
            tdir / "deg_sm.png", optimize=True
        )

        # 5. Seconds 0..9 (36px tall)
        for ch in "0123456789":
            render_glyph(
                ch, FONT_BOLD, font_size=34, target_h=36, color=col, condense=0.86, pad_x=1, fixed_width=21
            ).save(tdir / "sec" / f"{ch}.png", optimize=True)

        # 6. Accent Icons (thermo, temp_max, sunrise, altitude, distance, heart, battery_low)
        idir = tdir / "icons"

        def draw_thermo(d, s, c=col):
            d.rounded_rectangle([6.5 * s, 1.5 * s, 11.5 * s, 12.5 * s], radius=2.5 * s, outline=c, width=int(1.6 * s))
            d.ellipse([4.5 * s, 10.5 * s, 13.5 * s, 17.0 * s], fill=c)
            d.line([9 * s, 5.5 * s, 9 * s, 13 * s], fill=c, width=int(2.0 * s))

        _make_icon_img(18, 18, draw_thermo).save(idir / "thermo.png", optimize=True)

        def draw_arrow_up(d, s, c=col):
            d.line([5 * s, 3.5 * s, 5 * s, 11.5 * s], fill=c, width=int(1.6 * s))
            d.line([2.2 * s, 6.2 * s, 5 * s, 3.0 * s], fill=c, width=int(1.6 * s))
            d.line([7.8 * s, 6.2 * s, 5 * s, 3.0 * s], fill=c, width=int(1.6 * s))

        _make_icon_img(10, 14, draw_arrow_up).save(idir / "temp_max.png", optimize=True)

        def draw_sunrise(d, s, c=col):
            d.line([2 * s, 14.5 * s, 18 * s, 14.5 * s], fill=c, width=int(1.7 * s))
            d.arc([5 * s, 9.5 * s, 15 * s, 19.5 * s], start=180, end=360, fill=c, width=int(1.7 * s))
            d.line([10 * s, 2.2 * s, 10 * s, 7.8 * s], fill=c, width=int(1.6 * s))
            d.line([7.2 * s, 4.8 * s, 10 * s, 2.0 * s], fill=c, width=int(1.6 * s))
            d.line([12.8 * s, 4.8 * s, 10 * s, 2.0 * s], fill=c, width=int(1.6 * s))

        _make_icon_img(20, 18, draw_sunrise).save(idir / "sunrise.png", optimize=True)

        def draw_distance(d, s, c=col):
            d.ellipse([2 * s, 11.5 * s, 6 * s, 15.5 * s], fill=c)
            d.ellipse([12 * s, 2.5 * s, 16 * s, 6.5 * s], outline=c, width=int(1.7 * s))
            d.line(
                [(4.5 * s, 12.2 * s), (7.5 * s, 7.5 * s), (10.5 * s, 10.5 * s), (13.2 * s, 5.8 * s)],
                fill=c, width=int(1.8 * s), joint="curve",
            )

        _make_icon_img(18, 18, draw_distance).save(idir / "distance.png", optimize=True)

        def draw_heart(d, s, c=col):
            pts = [
                (9 * s, 15.6 * s), (2.4 * s, 9.2 * s), (2.2 * s, 5.8 * s), (4.5 * s, 3.4 * s),
                (7.4 * s, 3.6 * s), (9 * s, 5.8 * s), (10.6 * s, 3.6 * s), (13.5 * s, 3.4 * s),
                (15.8 * s, 5.8 * s), (15.6 * s, 9.2 * s),
            ]
            d.polygon(pts, fill=c)

        _make_icon_img(18, 18, draw_heart).save(idir / "heart.png", optimize=True)

        def draw_batt_low(d, s, c=col):
            d.rounded_rectangle([1.5 * s, 4.5 * s, 14.5 * s, 13.5 * s], radius=2.0 * s, outline=c, width=int(1.6 * s))
            d.rectangle([15.2 * s, 7.2 * s, 17.0 * s, 10.8 * s], fill=c)
            d.rectangle([3.8 * s, 6.8 * s, 7.0 * s, 11.2 * s], fill=c)
            d.rectangle([8.2 * s, 6.8 * s, 11.4 * s, 11.2 * s], fill=c)

        _make_icon_img(18, 18, draw_batt_low).save(idir / "battery_low.png", optimize=True)

        def draw_altitude(d, s, c=col):
            d.line([(1 * s, 13 * s), (6.5 * s, 3 * s), (11.5 * s, 13 * s)], fill=c, width=int(2.1 * s), joint="curve")
            d.line([(9.5 * s, 9.5 * s), (12.8 * s, 5.2 * s), (17 * s, 13 * s)], fill=c, width=int(2.0 * s), joint="curve")
            d.line([(1 * s, 13.5 * s), (17 * s, 13.5 * s)], fill=c, width=int(1.6 * s))

        _make_icon_img(18, 16, draw_altitude).save(idir / "altitude.png", optimize=True)

        # 7. Hybrid Charge IMG_LEVEL 21 frames (0..100% in 5% steps)
        hdir = tdir / "hybrid"
        for i in range(HYBRID_FRAMES):
            level = i * 100.0 / (HYBRID_FRAMES - 1)
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if i > 0:
                draw_zepp_arc(full, CX, CY, 201, 218, 142, level, 6, col)
            full.crop((bx, by, bx + bw, by + bh)).save(hdir / f"{i}.png", optimize=True)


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


def render_clock_into(canvas: Image.Image, metrics: dict, time_str: str, sec_str: str, is_aod: bool, theme_key: str = "magma"):
    gset = metrics["clockAod"] if is_aod else metrics["clock"]
    chars = list(time_str)
    gap = 4
    hhmm_w = sum(gset[c]["w"] for c in chars) + gap * (len(chars) - 1)

    if is_aod:
        start_x = round((W - hhmm_w) / 2)
    else:
        sec_w = metrics["seconds"][sec_str[0]]["w"] + metrics["seconds"][sec_str[1]]["w"] + 1
        total_w = hhmm_w + 9 + sec_w
        start_x = round((W - total_w) / 2)

    cur_x = start_x
    clock_y = 188
    for c in chars:
        if c == ":":
            src_rel = f"themes/{theme_key}/{'colon_aod.png' if is_aod else 'colon.png'}"
        else:
            src_rel = gset[c]["src"]
        im = Image.open(ASSETS_DIR / src_rel).convert("RGBA")
        canvas.alpha_composite(im, (cur_x, clock_y))
        cur_x += gset[c]["w"] + gap

    if not is_aod and sec_str:
        sx = cur_x - gap + 9
        sy = 250
        for sc in sec_str:
            im = Image.open(ASSETS_DIR / "themes" / theme_key / "sec" / f"{sc}.png").convert("RGBA")
            canvas.alpha_composite(im, (sx, sy))
            sx += metrics["seconds"][sc]["w"] + 1


def render_normal_frame(
    bg: Image.Image,
    metrics: dict,
    tick_img: Image.Image,
    white_cards: dict,
    theme: dict,
    preview_heading: float = 330.0,
) -> Image.Image:
    tkey = theme["key"]
    col = theme["rgba"]
    tdir = ASSETS_DIR / "themes" / tkey
    idir = tdir / "icons"

    f_date = ImageFont.truetype(FONT_BOLD, 18)
    f_alt = ImageFont.truetype(FONT_SANS_BOLD, 18)
    f_label = ImageFont.truetype(FONT_SANS_BOLD, 12)
    f_metric = ImageFont.truetype(FONT_SANS_BOLD, 19)
    f_stress = ImageFont.truetype(FONT_BOLD, 22)

    normal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    normal.alpha_composite(bg)

    d = ImageDraw.Draw(normal)
    for y_line in (172, 308):
        d.rectangle([68, y_line - 1, 76, y_line], fill=col)
        d.rectangle([404, y_line - 1, 412, y_line], fill=col)
    for y_dot in (135, 345):
        d.ellipse([CX - 2, y_dot - 2, CX + 2, y_dot + 2], fill=col)
    normal.alpha_composite(Image.open(tdir / "lubber.png").convert("RGBA"), (232, 23))

    for offset_deg in (45.0, 135.0, 225.0, 315.0):
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        rot = tick_img.rotate(-screen_deg, resample=Image.Resampling.BICUBIC)
        px = int(round(CX + math.cos(rad) * COMPASS_TICK_RADIUS - rot.width / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_TICK_RADIUS - rot.height / 2.0))
        normal.alpha_composite(rot, (px, py))

    n_img = Image.open(tdir / "n.png").convert("RGBA")
    for letter, offset_deg, _fname, cw, ch, _fs in COMPASS_CARDINAL_SPECS:
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        px = int(round(CX + math.cos(rad) * COMPASS_LABEL_RADIUS - cw / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_LABEL_RADIUS - ch / 2.0))
        normal.alpha_composite(n_img if letter == "N" else white_cards[letter], (px, py))

    d = ImageDraw.Draw(normal)

    draw_zepp_arc(normal, CX, CY, 201, -38, 38, 100, 6, C_HAIRLINE)
    draw_zepp_arc(normal, CX, CY, 201, -38, 38, 32, 6, col)
    d.text((CX, 50), "STRESS", font=f_label, fill=C_MID_GRAY, anchor="mt")
    d.text((CX, 65), "32", font=f_stress, fill=C_WHITE, anchor="mt")

    normal.alpha_composite(Image.open(idir / "thermo.png"), (78, 111))
    paste_digit_string(normal, ASSETS_DIR / "digits_md", "14°", 102, 107, space=1, deg_path=tdir / "deg_md.png")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_min.png"), (78, 142))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "7°", 91, 139, space=1)
    d.text((120, 140), "/", font=ImageFont.truetype(FONT_SANS_REG, 16), fill=C_MID_GRAY)
    normal.alpha_composite(Image.open(idir / "temp_max.png"), (131, 142))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "19°", 144, 139, space=1, deg_path=tdir / "deg_sm.png")

    normal.alpha_composite(Image.open(idir / "sunrise.png"), (284, 111))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "07:38", 310, 110, space=1)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "sunset.png"), (284, 140))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "16:45", 310, 139, space=1)

    d.text((CX, 172), "GIO 17 DIC", font=f_date, fill=C_LIGHT_GRAY, anchor="mm")
    render_clock_into(normal, metrics, "10:09", "36", is_aod=False, theme_key=tkey)
    normal.alpha_composite(Image.open(idir / "altitude.png"), (190, 300))
    d.text((213, 308), "1,240 m", font=f_alt, fill=C_WHITE, anchor="lm")

    normal.alpha_composite(Image.open(idir / "distance.png"), (76, 326))
    d.text((100, 324), "6.8 km", font=f_metric, fill=C_WHITE)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "steps.png"), (76, 355))
    d.text((100, 353), "8,940", font=f_metric, fill=C_LIGHT_GRAY)

    normal.alpha_composite(Image.open(idir / "heart.png"), (284, 326))
    d.text((308, 324), "64 bpm", font=f_metric, fill=C_WHITE)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "battery.png"), (284, 355))
    d.text((308, 353), "86%", font=f_metric, fill=C_LIGHT_GRAY)

    paste_digit_string(normal, ASSETS_DIR / "digits_md", "82", CX, 385, space=1, align="center")
    d.text((CX, 415), "HYBRID CHARGE", font=f_label, fill=C_MID_GRAY, anchor="mt")
    draw_zepp_arc(normal, CX, CY, 201, 218, 142, 100, 6, C_HAIRLINE)
    draw_zepp_arc(normal, CX, CY, 201, 218, 142, 82, 6, col)

    return normal


def generate_editor_and_previews(bg: Image.Image, metrics: dict, tick_img: Image.Image, white_cards: dict):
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
        frame = render_normal_frame(bg, metrics, tick_img, white_cards, t, preview_heading=330.0)
        theme_frames[t["key"]] = frame
        frame.resize((sel_sz, sel_sz), Image.Resampling.LANCZOS).save(edir / f"theme_{t['key']}.png", optimize=True)

    magma_frame = theme_frames["magma"]
    magma_frame.save(DOCS_DIR / "preview-normal.png", optimize=True)
    magma_frame.resize((324, 324), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icon.png", optimize=True)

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

    f_date = ImageFont.truetype(FONT_BOLD, 18)

    def build_aod_frame(t_str: str) -> Image.Image:
        aod = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        ad = ImageDraw.Draw(aod)
        ad.text((CX, 172), "GIO 17 DIC", font=f_date, fill=(154, 154, 154, 255), anchor="mm")
        render_clock_into(aod, metrics, t_str, "", is_aod=True, theme_key="magma")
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
    print("Generating theme-neutral topographic @isoipse_minimal_nero background...")
    bg = generate_background()
    print("Generating bitmap clock (106px), AOD, and metric glyphs...")
    metrics = generate_glyphs()
    print("Generating shared neutral icons & compass sprites...")
    generate_neutral_icons()
    tick_img, white_cards = generate_shared_compass_assets()
    print(f"Generating accent sprite packs for {len(THEMES)} selectable color themes...")
    generate_theme_assets()
    print("Generating Watchface Edit UI assets, 6-theme previews, AOD preview & icon.png...")
    generate_editor_and_previews(bg, metrics, tick_img, white_cards)
    print("All assets generated successfully!")


if __name__ == "__main__":
    main()
