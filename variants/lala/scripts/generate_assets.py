#!/usr/bin/env python3
"""
Asset generator for Lala v0.1 (Zepp OS Watchface).
Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED).
Visual style: Tactical Crimson HUD + Dual-Ring Compass Bezel + Topographic Isoipse

Generates:
  - assets/trex3pro-48mm/bg.png         (480x480 dual-ring bezel, fine degree scale, topographic contours, stepped HUD frame)
  - assets/trex3pro-48mm/icon.png       (324x324 watchface picker preview)
  - assets/trex3pro-48mm/clock/         (94px heavy geometric HH:MM digits + white colon)
  - assets/trex3pro-48mm/clock_aod/     (94px hollow AOD digits + dimmed colon, OPR verified <= 10%)
  - assets/trex3pro-48mm/digits_md/     (26px bold white digits for current temp & Hybrid Charge)
  - assets/trex3pro-48mm/digits_sm/     (18px gray digits for min/max temp)
  - assets/trex3pro-48mm/digits_sm_hi/  (19px white digits for sunrise & sunset)
  - assets/trex3pro-48mm/digits_dist/   (20px white digits for native distance km/mi)
  - assets/trex3pro-48mm/icons/         (shared neutral icons)
  - assets/trex3pro-48mm/themes/<key>/  (6 selectable color themes: corners, lubber, compass N & ticks, seconds, icons, 21 hybrid frames)
  - watchface/metrics.generated.js      (optical kerning widths & glyph metadata)
  - docs/preview-normal.png             (480x480 simulated normal display preview)
  - docs/preview-themes.png             (6-theme grid preview)
  - docs/preview-aod.png                (480x480 simulated AOD display preview)
"""

import json
import math
import os
import shutil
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
C_BEZEL_BG = (12, 12, 12, 255)        # #0C0C0C outer bezel channel
C_ISOIPSE_MINOR = (40, 31, 29, 255)   # subtle warm dark contour lines
C_ISOIPSE_MAJOR = (54, 41, 38, 255)   # index contour lines
C_WHITE = (255, 255, 255, 255)        # #FFFFFF primary high-contrast text
C_LIGHT_GRAY = (216, 216, 216, 255)   # #D8D8D8 secondary crisp text
C_MID_GRAY = (156, 156, 156, 255)     # #9C9C9C labels & muted weather min/max
C_AOD_STROKE = (180, 180, 180, 255)   # #B4B4B4 AOD hollow stroke (>153 legibility rule)

# 6 selectable on-watch accent color themes (must match THEMES in watchface/theme.js)
# Balanced Stealth Red (#C8352F) is default (#1), faithful to the tactical crimson aesthetic without neon glare.
THEMES = [
    {"key": "stealth",  "name": "Stealth Red",    "rgba": (200, 53, 47, 255),   "track": (70, 24, 22, 255),   "aod": (162, 44, 40, 255)},
    {"key": "magma",    "name": "Magma Orange",   "rgba": (224, 90, 43, 255),   "track": (74, 35, 20, 255),   "aod": (184, 74, 36, 255)},
    {"key": "tactical", "name": "Tactical Green", "rgba": (122, 168, 79, 255),  "track": (36, 53, 25, 255),   "aod": (98, 136, 64, 255)},
    {"key": "arctic",   "name": "Arctic Cyan",    "rgba": (0, 184, 212, 255),   "track": (13, 56, 64, 255),   "aod": (0, 148, 172, 255)},
    {"key": "solar",    "name": "Solar Amber",    "rgba": (245, 166, 35, 255),  "track": (74, 50, 14, 255),   "aod": (196, 132, 28, 255)},
    {"key": "ice",      "name": "Ice White",      "rgba": (204, 204, 204, 255), "track": (50, 50, 50, 255),   "aod": (164, 164, 164, 255)},
]


def _pick_font(*candidates: str) -> str:
    for path in candidates:
        if os.path.exists(path):
            return path
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# Heavy geometric industrial sans for clock & seconds; crisp modern sans for telemetry & labels
FONT_CLOCK = _pick_font(
    "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf",
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Black.ttf",
    "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Bold.ttf",
)
FONT_BOLD = _pick_font(
    "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Bold.ttf",
    "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Bold.ttf",
)
FONT_SEMIBOLD = _pick_font(
    "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf",
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Medium.ttf",
    "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Medium.ttf",
)
FONT_REG = _pick_font(
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Regular.ttf",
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
    Produces dense, organic topographic mountain contour rings (isoipse) with visible
    ridge structure in the upper & lower hemispheres and flanking left/right shoulders.
    """
    p1 = 1.30 * math.exp(-((nx + 0.36) ** 2 / 0.22 + (ny + 0.42) ** 2 / 0.16))
    p2 = 1.20 * math.exp(-((nx - 0.42) ** 2 / 0.20 + (ny - 0.44) ** 2 / 0.20))
    p3 = 0.85 * math.exp(-((nx + 0.02) ** 2 / 0.38 + (ny + 0.62) ** 2 / 0.14))
    p4 = 0.82 * math.exp(-((nx - 0.06) ** 2 / 0.36 + (ny - 0.60) ** 2 / 0.15))
    p5 = 0.78 * math.exp(-((nx - 0.78) ** 2 / 0.12 + (ny - 0.02) ** 2 / 0.14))
    p6 = 0.75 * math.exp(-((nx + 0.78) ** 2 / 0.12 + (ny + 0.04) ** 2 / 0.14))
    v1 = -0.48 * math.exp(-((nx + 0.38) ** 2 / 0.16 + (ny - 0.44) ** 2 / 0.18))
    wave = (
        0.16 * math.sin(3.3 * nx + 1.8 * ny + 0.5)
        + 0.11 * math.cos(4.1 * ny - 2.4 * nx - 0.4)
        + 0.06 * math.sin(6.2 * nx - 4.8 * ny + 0.9)
    )
    return p1 + p2 + p3 + p4 + p5 + p6 + v1 + wave


def _rounded_polyline(points: list, radius: float, segs: int = 8) -> list:
    """Subdivide corners of a polyline with smooth circular-style quadratic fillets."""
    if len(points) < 3:
        return points
    out = [points[0]]
    for i in range(1, len(points) - 1):
        p0, p1, p2 = points[i - 1], points[i], points[i + 1]
        v1x, v1y = p0[0] - p1[0], p0[1] - p1[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        l1 = math.hypot(v1x, v1y)
        l2 = math.hypot(v2x, v2y)
        r = min(radius, l1 * 0.45, l2 * 0.45)
        a = (p1[0] + v1x / l1 * r, p1[1] + v1y / l1 * r)
        b = (p1[0] + v2x / l2 * r, p1[1] + v2y / l2 * r)
        for s in range(segs + 1):
            t = s / float(segs)
            u = 1.0 - t
            qx = u * u * a[0] + 2.0 * u * t * p1[0] + t * t * b[0]
            qy = u * u * a[1] + 2.0 * u * t * p1[1] + t * t * b[1]
            out.append((qx, qy))
    out.append(points[-1])
    return out


def generate_background() -> Image.Image:
    """
    Render 480x480 shared theme-neutral background:
      - Dense warm-dark topographic contours inside r < 210
      - Recessed dark central time band with subtle flanking contours
      - Signature stepped/chamfered HUD frame framing Date (top notch) & Altitude (bottom notch)
      - Outer tactical dual-ring bezel (r = 210..238) with fine 3°/15°/30° graduation ticks
    """
    ss = 2
    sw, sh = W * ss, H * ss
    scx, scy = CX * ss, CY * ss
    sr = SCREEN_R * ss

    bg_1x = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px1 = bg_1x.load()

    step = 0.132  # dense crisp topographic isoipse spacing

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

            # Outer bezel channel (r >= 210.5) uses slightly elevated charcoal #0C0C0C
            if dist >= 210.5:
                r_c, g_c, b_c = C_BEZEL_BG[0], C_BEZEL_BG[1], C_BEZEL_BG[2]
                px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))
                continue

            r_c, g_c, b_c = C_BG[0], C_BG[1], C_BG[2]

            # Topographic contours inside inner dial (r < 209.5)
            if dist < 209.5:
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
                half_w = 0.72 if is_major else 0.52

                if dist_px < half_w + 0.85:
                    cov = max(0.0, min(1.0, (half_w + 0.85 - dist_px) / 0.95))

                    # Deepen contrast behind central clock digits while keeping contours visible on left/right shoulders
                    ell_clock = ((x - CX) / 146.0) ** 2 + ((y - CY) / 52.0) ** 2
                    feather_clock = 0.16 + 0.84 * (1.0 - math.exp(-ell_clock * 1.85))
                    cov *= feather_clock

                    # Subtle feather behind date & altitude tabs
                    ell_date = ((x - CX) / 72.0) ** 2 + ((y - 174.0) / 18.0) ** 2
                    ell_alt = ((x - CX) / 72.0) ** 2 + ((y - 306.0) / 18.0) ** 2
                    cov *= 0.25 + 0.75 * (1.0 - math.exp(-ell_date * 1.8))
                    cov *= 0.25 + 0.75 * (1.0 - math.exp(-ell_alt * 1.8))

                    # Soft fade right before inner bezel ring
                    if dist > 204.5:
                        cov *= max(0.0, (209.5 - dist) / 5.0)

                    line_col = C_ISOIPSE_MAJOR if is_major else C_ISOIPSE_MINOR
                    r_c = int(round(r_c + (line_col[0] - r_c) * cov))
                    g_c = int(round(g_c + (line_col[1] - g_c) * cov))
                    b_c = int(round(b_c + (line_col[2] - b_c) * cov))

            px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))

    # 2. Crisp 2x supersampled dual-ring bezel, fine degree scale, and stepped central HUD frame
    overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Fine bezel graduation ticks (every 3°; medium every 15°; major every 30°; skip 12 o'clock lubber zone)
    for deg in range(0, 360, 3):
        if deg <= 5 or deg >= 355:
            continue
        rad = math.radians(deg - 90.0)
        ca, sa = math.cos(rad), math.sin(rad)
        if deg % 30 == 0:
            r0, r1, w_px, col = 215.0, 231.0, 2.3, (150, 150, 150, 255)
        elif deg % 15 == 0:
            r0, r1, w_px, col = 216.5, 227.5, 1.6, (124, 124, 124, 255)
        else:
            r0, r1, w_px, col = 218.0, 224.0, 1.1, (82, 82, 82, 255)
        x0, y0 = scx + ca * r0 * ss, scy + sa * r0 * ss
        x1, y1 = scx + ca * r1 * ss, scy + sa * r1 * ss
        draw.line([x0, y0, x1, y1], fill=col, width=max(1, int(round(w_px * ss))))

    # Outer metallic rim ring (r = 236.5) & subtle outer dark bevel
    r_out = 236.5 * ss
    draw.ellipse([scx - r_out, scy - r_out, scx + r_out, scy + r_out], outline=(104, 104, 104, 255), width=int(2.2 * ss))

    # Inner metallic rim ring separating dial from compass bezel (r = 210.5)
    r_in = 210.5 * ss
    draw.ellipse([scx - r_in, scy - r_in, scx + r_in, scy + r_in], outline=(90, 90, 90, 255), width=int(2.0 * ss))

    # Signature Stepped Central HUD Dividers (upper date plateau + lower mirrored altitude valley)
    # Compute exact x where horizontal wings y = 186 / y = 294 meet the inner bezel ring r = 208.5
    dy_wing = 240.0 - 186.0  # 54px
    dx_wing = math.sqrt(208.5 ** 2 - dy_wing ** 2)  # ~201.4px
    x_left_edge = CX - dx_wing
    x_right_edge = CX + dx_wing

    upper_pts = [
        (x_left_edge * ss, 186 * ss),
        (158 * ss, 186 * ss),
        (174 * ss, 158 * ss),
        (306 * ss, 158 * ss),
        (322 * ss, 186 * ss),
        (x_right_edge * ss, 186 * ss),
    ]
    lower_pts = [
        (x_left_edge * ss, 294 * ss),
        (158 * ss, 294 * ss),
        (174 * ss, 322 * ss),
        (306 * ss, 322 * ss),
        (322 * ss, 294 * ss),
        (x_right_edge * ss, 294 * ss),
    ]

    for pts in (upper_pts, lower_pts):
        smooth = _rounded_polyline(pts, radius=11.0 * ss, segs=10)
        # Soft dark drop-shadow behind the divider line so it separates crisply from isoipse
        draw.line(smooth, fill=(0, 0, 0, 210), width=int(5.0 * ss), joint="curve")
        # Crisp machined steel divider stroke
        draw.line(smooth, fill=(84, 84, 84, 255), width=int(2.0 * ss), joint="curve")

    # Subtle inner hairline glow along the central HUD wings for tactile depth
    draw.line([(x_left_edge + 2) * ss, 189 * ss, 154 * ss, 189 * ss], fill=(24, 24, 24, 220), width=int(1.2 * ss))
    draw.line([326 * ss, 189 * ss, (x_right_edge - 2) * ss, 189 * ss], fill=(24, 24, 24, 220), width=int(1.2 * ss))
    draw.line([(x_left_edge + 2) * ss, 291 * ss, 154 * ss, 291 * ss], fill=(24, 24, 24, 220), width=int(1.2 * ss))
    draw.line([326 * ss, 291 * ss, (x_right_edge - 2) * ss, 291 * ss], fill=(24, 24, 24, 220), width=int(1.2 * ss))

    overlay_1x = overlay.resize((W, H), Image.Resampling.LANCZOS)
    final_bg = Image.alpha_composite(bg_1x, overlay_1x)

    # Strict circular alpha mask (transparent outside SCREEN_R)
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
    fixed_width: int = None,
) -> Image.Image:
    """Render a supersampled anti-aliased glyph PNG with optional condensation or hollow AOD stroke."""
    ss = 3
    font = ImageFont.truetype(font_path, int(font_size * ss))

    tmp = Image.new("RGBA", (font_size * ss * 4, font_size * ss * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0])

    ref_bbox = td.textbbox((0, 0), "0", font=font)
    ref_h = max(1, ref_bbox[3] - ref_bbox[1])

    canvas_w = tw + pad_x * 2 * ss + 14 * ss
    canvas_h = int(ref_h * 1.24)
    img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    ox = (canvas_w - tw) // 2 - bbox[0]
    oy = (canvas_h - ref_h) // 2 - ref_bbox[1]
    d.text((ox, oy), text, font=font, fill=color)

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


def render_colon_glyph(target_h: int, color: tuple, width: int = 20, dot_r: float = 5.5, hollow: bool = False) -> Image.Image:
    """Render a bold geometric square-rounded colon matching the chunky industrial clock digits."""
    ss = 3
    img = Image.new("RGBA", (width * ss, target_h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = (width * ss) // 2
    y1 = int(target_h * 0.34 * ss)
    y2 = int(target_h * 0.67 * ss)
    r = dot_r * ss
    if hollow:
        d.rounded_rectangle([cx - r, y1 - r, cx + r, y1 + r], radius=r * 0.25, outline=color, width=int(2.4 * ss))
        d.rounded_rectangle([cx - r, y2 - r, cx + r, y2 + r], radius=r * 0.25, outline=color, width=int(2.4 * ss))
    else:
        d.rounded_rectangle([cx - r, y1 - r, cx + r, y1 + r], radius=r * 0.25, fill=color)
        d.rounded_rectangle([cx - r, y2 - r, cx + r, y2 + r], radius=r * 0.25, fill=color)
    return img.resize((width, target_h), Image.Resampling.LANCZOS)


def generate_glyphs() -> dict:
    """Generate all clock, AOD, and metric bitmap fonts and write metrics.generated.js."""
    metrics = {
        "clock": {},
        "clockAod": {},
        "seconds": {},
    }

    # 1. Main Digital Clock HH:MM (96px height, heavy industrial geometric black sans, pure white)
    clock_h = 96
    for ch in "0123456789":
        im = render_glyph(
            ch,
            FONT_CLOCK,
            font_size=90,
            target_h=clock_h,
            color=C_WHITE,
            condense=0.86,
            pad_x=2,
        )
        im.save(ASSETS_DIR / "clock" / f"{ch}.png", optimize=True)
        metrics["clock"][ch] = {
            "src": f"clock/{ch}.png",
            "w": im.width,
            "h": im.height,
        }

        # Matching hollow AOD glyph with identical width (Normal <-> AOD zero layout shift)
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
            fixed_width=im.width,
        )
        im_aod.save(ASSETS_DIR / "clock_aod" / f"{ch}.png", optimize=True)
        metrics["clockAod"][ch] = {
            "src": f"clock_aod/{ch}.png",
            "w": im_aod.width,
            "h": im_aod.height,
        }

    # Crisp pure-white colon in Normal mode (faithful to reference image) & hollow-matched gray in AOD
    colon_w = 22
    render_colon_glyph(clock_h, C_WHITE, width=colon_w, dot_r=6.2, hollow=False).save(
        ASSETS_DIR / "clock" / "colon.png", optimize=True
    )
    render_colon_glyph(clock_h, C_AOD_STROKE, width=colon_w, dot_r=5.8, hollow=True).save(
        ASSETS_DIR / "clock_aod" / "colon.png", optimize=True
    )
    metrics["clock"][":"] = {"src": "clock/colon.png", "w": colon_w, "h": clock_h}
    metrics["clockAod"][":"] = {"src": "clock_aod/colon.png", "w": colon_w, "h": clock_h}

    # 2. Seconds SS metrics (44px tall bold industrial digits, generated per theme in themes/<key>/sec/)
    sec_h = 44
    sec_w = 25
    for ch in "0123456789":
        metrics["seconds"][ch] = {"src": f"themes/stealth/sec/{ch}.png", "w": sec_w, "h": sec_h}

    # 3. Medium TEXT_IMG digits (27px height, crisp bold white) — Current Temp & Hybrid Charge
    md_h = 27
    for ch in "0123456789":
        render_glyph(ch, FONT_BOLD, 26, md_h, C_WHITE, condense=0.94, pad_x=1, fixed_width=17).save(
            ASSETS_DIR / "digits_md" / f"{ch}.png", optimize=True
        )
    render_glyph("-", FONT_BOLD, 26, md_h, C_WHITE, condense=0.94, pad_x=1, fixed_width=10).save(
        ASSETS_DIR / "digits_md" / "minus.png", optimize=True
    )
    render_glyph("°", FONT_BOLD, 26, md_h, C_WHITE, condense=1.0, pad_x=0, fixed_width=11).save(
        ASSETS_DIR / "digits_md" / "deg.png", optimize=True
    )
    render_glyph("--", FONT_BOLD, 22, md_h, C_MID_GRAY, condense=0.92, pad_x=1, fixed_width=24).save(
        ASSETS_DIR / "digits_md" / "dash.png", optimize=True
    )

    # 4. Small TEXT_IMG digits:
    #    - digits_sm (18px light gray) for Min/Max temp
    #    - digits_sm_hi (19px bold white) for Sunrise & Sunset
    for folder, col, th, fw in [
        ("digits_sm", C_MID_GRAY, 19, 11),
        ("digits_sm_hi", C_WHITE, 19, 12),
    ]:
        f_use = FONT_SEMIBOLD if folder == "digits_sm" else FONT_BOLD
        for ch in "0123456789":
            render_glyph(ch, f_use, 18, th, col, condense=0.94, pad_x=1, fixed_width=fw).save(
                ASSETS_DIR / folder / f"{ch}.png", optimize=True
            )
        render_glyph("-", f_use, 18, th, col, condense=0.94, pad_x=1, fixed_width=7).save(
            ASSETS_DIR / folder / "minus.png", optimize=True
        )
        render_glyph("°", f_use, 18, th, col, condense=1.0, pad_x=0, fixed_width=8).save(
            ASSETS_DIR / folder / "deg.png", optimize=True
        )
        render_colon_glyph(th, col, width=6, dot_r=1.6).save(
            ASSETS_DIR / folder / "colon.png", optimize=True
        )
        render_glyph("--", f_use, 16, th, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=18).save(
            ASSETS_DIR / folder / "dash.png", optimize=True
        )
        render_glyph("--:--", f_use, 16, th, C_MID_GRAY, condense=0.9, pad_x=1, fixed_width=42).save(
            ASSETS_DIR / folder / "dash_time.png", optimize=True
        )

    # 5. Distance TEXT_IMG digits (21px bold white, dot, km/mi units, dash fallback)
    dh = 21
    for ch in "0123456789":
        render_glyph(ch, FONT_BOLD, 20, dh, C_WHITE, condense=0.94, pad_x=1, fixed_width=12).save(
            ASSETS_DIR / "digits_dist" / f"{ch}.png", optimize=True
        )
    render_glyph(".", FONT_BOLD, 20, dh, C_WHITE, condense=1.0, pad_x=0, fixed_width=6).save(
        ASSETS_DIR / "digits_dist" / "dot.png", optimize=True
    )
    for unit_name in ("km", "mi"):
        u_raw = render_glyph(unit_name, FONT_BOLD, 19, dh, C_WHITE, condense=0.96, pad_x=1)
        u_img = Image.new("RGBA", (u_raw.width + 5, dh), (0, 0, 0, 0))
        u_img.alpha_composite(u_raw, (5, 0))
        u_img.save(ASSETS_DIR / "digits_dist" / f"{unit_name}.png", optimize=True)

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


def _make_icon_img(w: int, h: int, draw_fn) -> Image.Image:
    ss = 4
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_fn(d, ss)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def generate_neutral_icons():
    """Generate theme-independent neutral gray arrows (↓ / ↑) shared across all 6 themes."""
    out = ASSETS_DIR / "icons"

    def draw_arrow_down(d, s):
        d.line([5 * s, 2.2 * s, 5 * s, 11.0 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([2.0 * s, 8.0 * s, 5 * s, 11.4 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([8.0 * s, 8.0 * s, 5 * s, 11.4 * s], fill=C_MID_GRAY, width=int(1.6 * s))

    _make_icon_img(10, 14, draw_arrow_down).save(out / "temp_min.png", optimize=True)

    def draw_arrow_up(d, s):
        d.line([5 * s, 2.8 * s, 5 * s, 11.6 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([2.0 * s, 5.8 * s, 5 * s, 2.4 * s], fill=C_MID_GRAY, width=int(1.6 * s))
        d.line([8.0 * s, 5.8 * s, 5 * s, 2.4 * s], fill=C_MID_GRAY, width=int(1.6 * s))

    _make_icon_img(10, 14, draw_arrow_up).save(out / "temp_max.png", optimize=True)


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


HYBRID_BOX = (112, 382, 256, 64)
HYBRID_FRAMES = 21
COMPASS_LABEL_RADIUS = 223.5
COMPASS_TICK_RADIUS = 223.5
COMPASS_CARDINAL_SPECS = [
    ("N", 0.0, "n.png", 26, 26, 17),
    ("E", 90.0, "e.png", 24, 24, 16),
    ("S", 180.0, "s.png", 24, 24, 16),
    ("W", 270.0, "w.png", 24, 24, 16),
]


def _render_cardinal_sprite(letter: str, cw: int, ch: int, font_sz: int, col: tuple) -> Image.Image:
    """
    Render upright cardinal letter over a #0C0C0C circular bezel backing disc so it
    cleanly covers static bezel ticks underneath as it orbits at 50 FPS.
    """
    ss = 3
    hi = Image.new("RGBA", (cw * ss, ch * ss), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    pad = 1.5 * ss
    hd.ellipse([pad, pad, cw * ss - pad, ch * ss - pad], fill=(12, 12, 12, 245))
    font = ImageFont.truetype(FONT_BOLD, font_sz * ss)
    bbox = font.getbbox(letter)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (cw * ss - tw) / 2.0 - bbox[0]
    ty = (ch * ss - th) / 2.0 - bbox[1]
    hd.text((tx, ty), letter, font=font, fill=col)
    return hi.resize((cw, ch), Image.Resampling.LANCZOS)


def _render_tick_sprite(col: tuple) -> Image.Image:
    """Render a crisp 20x20 theme-accent radial bezel tick with subtle dark backing."""
    ss = 3
    tw_px, th_px = 20, 20
    tick_hi = Image.new("RGBA", (tw_px * ss, th_px * ss), (0, 0, 0, 0))
    td = ImageDraw.Draw(tick_hi)
    cx_t, cy_t = (tw_px * ss) / 2.0, (th_px * ss) / 2.0
    # Dark channel halo so moving tick cleanly sits above static ticks
    td.rounded_rectangle(
        [cx_t - 3.2 * ss, cy_t - 8.2 * ss, cx_t + 3.2 * ss, cy_t + 8.2 * ss],
        radius=1.8 * ss,
        fill=(12, 12, 12, 235),
    )
    td.rounded_rectangle(
        [cx_t - 1.6 * ss, cy_t - 7.4 * ss, cx_t + 1.6 * ss, cy_t + 7.4 * ss],
        radius=1.0 * ss,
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


def _render_corner_bracket(corner: str, col: tuple) -> Image.Image:
    """
    Render one of the 4 curved accent corner brackets nestled in the bends of the stepped HUD frame.
    Size: 26x24px. Uses 4x supersampled smooth diagonal-fillet curve with rounded end caps.
    """
    w, h = 26, 24
    ss = 4
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Canonical TL curve (sits right inside the lower-right concavity of the top-left HUD bend):
    # horizontal left tail curving smoothly upward-right along the 60° HUD ramp
    pts = [
        (4.0 * ss, 18.5 * ss),
        (12.0 * ss, 17.8 * ss),
        (16.8 * ss, 13.8 * ss),
        (20.5 * ss, 5.5 * ss),
    ]
    smooth = _rounded_polyline(pts, radius=6.0 * ss, segs=10)
    sw = int(3.2 * ss)
    d.line(smooth, fill=col, width=sw, joint="curve")
    # Rounded end caps
    r_cap = sw / 2.0
    for ep in (smooth[0], smooth[-1]):
        d.ellipse([ep[0] - r_cap, ep[1] - r_cap, ep[0] + r_cap, ep[1] + r_cap], fill=col)

    out = im.resize((w, h), Image.Resampling.LANCZOS)
    if corner == "TR":
        return out.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if corner == "BL":
        return out.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if corner == "BR":
        return out.transpose(Image.Transpose.FLIP_LEFT_RIGHT).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return out


def _darken_rgba(col: tuple, factor: float) -> tuple:
    return (
        max(0, int(round(col[0] * factor))),
        max(0, int(round(col[1] * factor))),
        max(0, int(round(col[2] * factor))),
        col[3],
    )


def generate_theme_assets():
    """Generate lightweight tinted accent sprites for all 6 selectable watchface color themes."""
    bx, by, bw, bh = HYBRID_BOX
    for t in THEMES:
        col = t["rgba"]
        col_dim = _darken_rgba(col, 0.72)
        tdir = ASSETS_DIR / "themes" / t["key"]

        # 1. 12 o'clock lubber triangle (22x18 placed at x=229, y=11 inside top bezel)
        def draw_lubber(d, s, c=col):
            d.polygon([(11 * s, 1.5 * s), (1.8 * s, 15.8 * s), (20.2 * s, 15.8 * s)], fill=c)

        _make_icon_img(22, 18, draw_lubber).save(tdir / "lubber.png", optimize=True)

        # 2. Upright compass 'N' (26x26) + theme-accent orbiting radial tick (20x20)
        _render_cardinal_sprite("N", 26, 26, 17, col).save(tdir / "n.png", optimize=True)
        _render_tick_sprite(col).save(tdir / "tick.png", optimize=True)

        # 3. 4 curved HUD corner brackets
        for c_code, fname in [("TL", "corner_tl.png"), ("TR", "corner_tr.png"), ("BL", "corner_bl.png"), ("BR", "corner_br.png")]:
            _render_corner_bracket(c_code, col).save(tdir / fname, optimize=True)

        # 4. Bold Seconds 0..9 (44px tall, fixed_width=25)
        for ch in "0123456789":
            render_glyph(
                ch, FONT_CLOCK, font_size=40, target_h=44, color=col, condense=0.86, pad_x=1, fixed_width=25
            ).save(tdir / "sec" / f"{ch}.png", optimize=True)

        # 5. Theme-tinted Tactical Icons
        idir = tdir / "icons"

        # 5a. Thermometer (20x24): crisp outlined tube + scale ticks + mercury bulb
        def draw_thermo(d, s, c=col):
            d.rounded_rectangle([6.5 * s, 1.5 * s, 12.5 * s, 15.5 * s], radius=3.0 * s, outline=c, width=int(1.6 * s))
            d.ellipse([4.5 * s, 13.5 * s, 14.5 * s, 22.8 * s], outline=c, width=int(1.6 * s), fill=(10, 10, 10, 255))
            d.ellipse([6.8 * s, 15.8 * s, 12.2 * s, 20.6 * s], fill=c)
            d.line([9.5 * s, 7.5 * s, 9.5 * s, 18.0 * s], fill=c, width=int(2.0 * s))
            for ty in (5.0, 8.2, 11.4):
                d.line([14.2 * s, ty * s, 17.0 * s, ty * s], fill=c, width=int(1.3 * s))

        _make_icon_img(20, 24, draw_thermo).save(idir / "thermo.png", optimize=True)

        # 5b. Sunrise (24x20): double horizon + rising half sun + rays + upward arrow
        def draw_sunrise(d, s, c=col):
            d.line([2.0 * s, 14.6 * s, 22.0 * s, 14.6 * s], fill=c, width=int(1.6 * s))
            d.line([5.0 * s, 17.6 * s, 19.0 * s, 17.6 * s], fill=c, width=int(1.3 * s))
            d.pieslice([6.8 * s, 9.6 * s, 17.2 * s, 20.0 * s], start=180, end=360, fill=c)
            # Rays
            for ang in (-150, -120, -60, -30):
                rad = math.radians(ang)
                x0 = 12.0 * s + math.cos(rad) * 6.5 * s
                y0 = 14.5 * s + math.sin(rad) * 6.5 * s
                x1 = 12.0 * s + math.cos(rad) * 9.0 * s
                y1 = 14.5 * s + math.sin(rad) * 9.0 * s
                d.line([x0, y0, x1, y1], fill=c, width=int(1.4 * s))
            # Up arrow
            d.line([12.0 * s, 2.0 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))
            d.line([9.5 * s, 4.4 * s, 12.0 * s, 1.8 * s], fill=c, width=int(1.5 * s))
            d.line([14.5 * s, 4.4 * s, 12.0 * s, 1.8 * s], fill=c, width=int(1.5 * s))

        _make_icon_img(24, 20, draw_sunrise).save(idir / "sunrise.png", optimize=True)

        # 5c. Sunset (24x20): double horizon + setting half sun + rays + downward arrow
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
            # Down arrow
            d.line([12.0 * s, 1.8 * s, 12.0 * s, 7.6 * s], fill=c, width=int(1.5 * s))
            d.line([9.5 * s, 5.2 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))
            d.line([14.5 * s, 5.2 * s, 12.0 * s, 7.8 * s], fill=c, width=int(1.5 * s))

        _make_icon_img(24, 20, draw_sunset).save(idir / "sunset.png", optimize=True)

        # 5d. Twin-peak solid mountain (24x18) — left smaller shaded peak + right main bright peak
        def draw_altitude(d, s, c=col, cd=col_dim):
            d.polygon([(1.5 * s, 16.0 * s), (7.6 * s, 6.2 * s), (13.6 * s, 16.0 * s)], fill=cd)
            d.polygon([(7.8 * s, 16.0 * s), (15.0 * s, 2.2 * s), (22.5 * s, 16.0 * s)], fill=c)

        _make_icon_img(24, 18, draw_altitude).save(idir / "altitude.png", optimize=True)

        # 5e. Distance route pins + dashed trail (22x22)
        def draw_distance(d, s, c=col):
            # Bottom-left teardrop pin
            d.ellipse([1.8 * s, 7.2 * s, 9.2 * s, 14.6 * s], fill=c)
            d.polygon([(2.6 * s, 12.2 * s), (8.4 * s, 12.2 * s), (5.5 * s, 18.2 * s)], fill=c)
            d.ellipse([4.0 * s, 9.4 * s, 7.0 * s, 12.4 * s], fill=(10, 10, 10, 255))
            # Top-right teardrop pin
            d.ellipse([12.8 * s, 1.6 * s, 20.2 * s, 9.0 * s], fill=c)
            d.polygon([(13.6 * s, 6.6 * s), (19.4 * s, 6.6 * s), (16.5 * s, 12.4 * s)], fill=c)
            d.ellipse([15.0 * s, 3.8 * s, 18.0 * s, 6.8 * s], fill=(10, 10, 10, 255))
            # Dashed connecting route trail
            for px, py in [(8.5, 17.8), (11.5, 16.4), (13.8, 14.2)]:
                d.ellipse([(px - 1.1) * s, (py - 1.1) * s, (px + 1.1) * s, (py + 1.1) * s], fill=c)

        _make_icon_img(22, 22, draw_distance).save(idir / "distance.png", optimize=True)

        # 5f. Steps footprints (20x20, theme accent matching reference)
        def draw_steps(d, s, c=col):
            # Left footprint (higher)
            d.ellipse([3.0 * s, 2.2 * s, 8.6 * s, 10.6 * s], fill=c)
            d.ellipse([4.2 * s, 11.4 * s, 8.0 * s, 15.0 * s], fill=c)
            # Right footprint (lower)
            d.ellipse([11.2 * s, 5.2 * s, 16.8 * s, 13.6 * s], fill=c)
            d.ellipse([11.8 * s, 14.4 * s, 15.6 * s, 18.0 * s], fill=c)

        _make_icon_img(20, 20, draw_steps).save(idir / "steps.png", optimize=True)

        # 5g. Smooth classic solid heart (20x20)
        def draw_heart(d, s, c=col):
            pts = []
            for k in range(64):
                theta = (k / 64.0) * 2.0 * math.pi
                hx = 16.0 * (math.sin(theta) ** 3)
                hy = -(13.0 * math.cos(theta) - 5.0 * math.cos(2 * theta) - 2.0 * math.cos(3 * theta) - math.cos(4 * theta))
                px = (10.0 + hx * 0.48) * s
                py = (9.4 + hy * 0.48) * s
                pts.append((px, py))
            d.polygon(pts, fill=c)

        _make_icon_img(20, 20, draw_heart).save(idir / "heart.png", optimize=True)

        # 5h. Horizontal battery with steel frame + theme-accent charge fill bar (24x16)
        def draw_batt_normal(d, s, c=col):
            frame_col = (146, 146, 146, 255)
            d.rounded_rectangle([1.2 * s, 2.2 * s, 20.2 * s, 13.8 * s], radius=2.2 * s, outline=frame_col, width=int(1.6 * s))
            d.rounded_rectangle([20.6 * s, 5.4 * s, 22.8 * s, 10.6 * s], radius=1.0 * s, fill=frame_col)
            d.rounded_rectangle([3.6 * s, 4.5 * s, 16.6 * s, 11.5 * s], radius=1.0 * s, fill=c)

        _make_icon_img(24, 16, draw_batt_normal).save(idir / "battery.png", optimize=True)

        # 5i. Low battery (<=20%): theme-accent frame + single low bar (24x16)
        def draw_batt_low(d, s, c=col):
            d.rounded_rectangle([1.2 * s, 2.2 * s, 20.2 * s, 13.8 * s], radius=2.2 * s, outline=c, width=int(1.6 * s))
            d.rounded_rectangle([20.6 * s, 5.4 * s, 22.8 * s, 10.6 * s], radius=1.0 * s, fill=c)
            d.rounded_rectangle([3.6 * s, 4.5 * s, 7.6 * s, 11.5 * s], radius=1.0 * s, fill=c)

        _make_icon_img(24, 16, draw_batt_low).save(idir / "battery_low.png", optimize=True)

        # 6. Hybrid Charge IMG_LEVEL 21 frames (0..100% in 5% steps, bold 9px rounded bottom arc)
        hdir = tdir / "hybrid"
        for i in range(HYBRID_FRAMES):
            level = i * 100.0 / (HYBRID_FRAMES - 1)
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if i > 0:
                draw_zepp_arc(full, CX, CY, 194, 214, 146, level, 9, col)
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
        elif ch == ".":
            p = folder / "dot.png"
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
        total_w = hhmm_w + 12 + sec_w
        start_x = round((W - total_w) / 2)

    cur_x = start_x
    clock_y = 192
    for c in chars:
        src_rel = gset[c]["src"]
        im = Image.open(ASSETS_DIR / src_rel).convert("RGBA")
        canvas.alpha_composite(im, (cur_x, clock_y))
        cur_x += gset[c]["w"] + gap

    if not is_aod and sec_str:
        sx = cur_x - gap + 12
        sy = 219
        for sc in sec_str:
            im = Image.open(ASSETS_DIR / "themes" / theme_key / "sec" / f"{sc}.png").convert("RGBA")
            canvas.alpha_composite(im, (sx, sy))
            sx += metrics["seconds"][sc]["w"] + 1


def render_normal_frame(
    bg: Image.Image,
    metrics: dict,
    white_cards: dict,
    theme: dict,
    preview_heading: float = 330.0,
) -> Image.Image:
    tkey = theme["key"]
    col = theme["rgba"]
    track_col = theme["track"]
    tdir = ASSETS_DIR / "themes" / tkey
    idir = tdir / "icons"

    f_date = ImageFont.truetype(FONT_BOLD, 20)
    f_alt = ImageFont.truetype(FONT_BOLD, 19)
    f_label = ImageFont.truetype(FONT_SEMIBOLD, 13)
    f_stress_lbl = ImageFont.truetype(FONT_SEMIBOLD, 14)
    f_metric = ImageFont.truetype(FONT_BOLD, 20)
    f_stress = ImageFont.truetype(FONT_BOLD, 28)

    normal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    normal.alpha_composite(bg)

    # 4 curved HUD corner brackets cleanly outside the stepped HUD frame + 12 o'clock lubber triangle
    for fname, (cx_p, cy_p) in [
        ("corner_tl.png", (141, 158)),
        ("corner_tr.png", (313, 158)),
        ("corner_bl.png", (141, 298)),
        ("corner_br.png", (313, 298)),
    ]:
        normal.alpha_composite(Image.open(tdir / fname).convert("RGBA"), (cx_p, cy_p))
    normal.alpha_composite(Image.open(tdir / "lubber.png").convert("RGBA"), (229, 11))

    # 4 lightweight orbiting accent compass ticks (45/135/225/315°)
    tick_img = Image.open(tdir / "tick.png").convert("RGBA")
    for offset_deg in (45.0, 135.0, 225.0, 315.0):
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        rot = tick_img.rotate(-screen_deg, resample=Image.Resampling.BICUBIC)
        px = int(round(CX + math.cos(rad) * COMPASS_TICK_RADIUS - rot.width / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_TICK_RADIUS - rot.height / 2.0))
        normal.alpha_composite(rot, (px, py))

    # 4 upright orbiting cardinal letters (N theme-tinted, E/S/W crisp white)
    n_img = Image.open(tdir / "n.png").convert("RGBA")
    for letter, offset_deg, _fname, cw, ch, _fs in COMPASS_CARDINAL_SPECS:
        screen_deg = (offset_deg - preview_heading + 360.0) % 360.0
        rad = math.radians(screen_deg - 90.0)
        px = int(round(CX + math.cos(rad) * COMPASS_LABEL_RADIUS - cw / 2.0))
        py = int(round(CY + math.sin(rad) * COMPASS_LABEL_RADIUS - ch / 2.0))
        normal.alpha_composite(n_img if letter == "N" else white_cards[letter], (px, py))

    d = ImageDraw.Draw(normal)

    # Top Stress arc + label + bold value
    draw_zepp_arc(normal, CX, CY, 194, -34, 34, 100, 9, track_col)
    draw_zepp_arc(normal, CX, CY, 194, -34, 34, 32, 9, col)
    d.text((CX, 62), "STRESS", font=f_stress_lbl, fill=C_MID_GRAY, anchor="mt")
    d.text((CX, 80), "32", font=f_stress, fill=C_WHITE, anchor="mt")

    # Upper-Left Weather
    normal.alpha_composite(Image.open(idir / "thermo.png"), (82, 111))
    paste_digit_string(normal, ASSETS_DIR / "digits_md", "14°", 106, 110, space=1)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_min.png"), (74, 143))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "7°", 86, 141, space=1)
    d.text((120, 149), "/", font=ImageFont.truetype(FONT_SEMIBOLD, 16), fill=C_MID_GRAY, anchor="mm")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_max.png"), (127, 143))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm", "19°", 139, 141, space=1)

    # Upper-Right Sunrise & Sunset (values right-aligned inward, icons outward)
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "07:38", 374, 115, space=1, align="right")
    normal.alpha_composite(Image.open(idir / "sunrise.png"), (378, 112))
    paste_digit_string(normal, ASSETS_DIR / "digits_sm_hi", "16:45", 374, 141, space=1, align="right")
    normal.alpha_composite(Image.open(idir / "sunset.png"), (378, 139))

    # Central Date + Clock + Altitude
    d.text((CX, 175), "GIO 17 DIC", font=f_date, fill=C_WHITE, anchor="mm")
    render_clock_into(normal, metrics, "10:09", "36", is_aod=False, theme_key=tkey)
    normal.alpha_composite(Image.open(idir / "altitude.png"), (184, 299))
    d.text((212, 308), "1,240 m", font=f_alt, fill=C_WHITE, anchor="lm")

    # Lower-Left Distance & Steps
    normal.alpha_composite(Image.open(idir / "distance.png"), (72, 322))
    paste_digit_string(normal, ASSETS_DIR / "digits_dist", "6.8", 98, 323, space=1)
    km_img = Image.open(ASSETS_DIR / "digits_dist" / "km.png").convert("RGBA")
    normal.alpha_composite(km_img, (131, 323))
    normal.alpha_composite(Image.open(idir / "steps.png"), (82, 351))
    d.text((107, 361), "8,940", font=f_metric, fill=C_WHITE, anchor="lm")

    # Lower-Right Heart Rate & Battery (values right-aligned inward, icons outward)
    d.text((384, 333), "64 bpm", font=f_metric, fill=C_WHITE, anchor="rm")
    normal.alpha_composite(Image.open(idir / "heart.png"), (389, 323))
    d.text((374, 361), "86%", font=f_metric, fill=C_WHITE, anchor="rm")
    normal.alpha_composite(Image.open(idir / "battery.png"), (380, 353))

    # Bottom Hybrid Charge value + label + bold bottom arc
    paste_digit_string(normal, ASSETS_DIR / "digits_md", "82", CX, 370, space=1, align="center")
    d.text((CX, 403), "HYBRID CHARGE", font=f_label, fill=C_MID_GRAY, anchor="mt")
    draw_zepp_arc(normal, CX, CY, 194, 214, 146, 100, 9, track_col)
    draw_zepp_arc(normal, CX, CY, 194, 214, 146, 82, 9, col)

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
        frame = render_normal_frame(bg, metrics, white_cards, t, preview_heading=330.0)
        theme_frames[t["key"]] = frame
        frame.resize((sel_sz, sel_sz), Image.Resampling.LANCZOS).save(edir / f"theme_{t['key']}.png", optimize=True)

    default_frame = theme_frames[THEMES[0]["key"]]
    default_frame.save(DOCS_DIR / "preview-normal.png", optimize=True)
    default_frame.resize((324, 324), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icon.png", optimize=True)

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

    f_date = ImageFont.truetype(FONT_BOLD, 20)

    def build_aod_frame(t_str: str) -> Image.Image:
        aod = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        ad = ImageDraw.Draw(aod)
        ad.text((CX, 175), "GIO 17 DIC", font=f_date, fill=(158, 158, 158, 255), anchor="mm")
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
    # Clean any stale assets from template before regenerating
    if ASSETS_DIR.exists():
        shutil.rmtree(ASSETS_DIR)
    ensure_dirs()
    print("Generating Lala dual-ring bezel + topographic isoipse + stepped HUD background...")
    bg = generate_background()
    print("Generating heavy industrial clock (94px), hollow AOD, and metric glyphs...")
    metrics = generate_glyphs()
    print("Generating shared neutral icons & upright compass E/S/W sprites...")
    generate_neutral_icons()
    white_cards = generate_shared_compass_assets()
    print(f"Generating accent sprite packs for {len(THEMES)} selectable color themes...")
    generate_theme_assets()
    print("Generating Watchface Edit UI assets, 6-theme previews, AOD preview & icon.png...")
    generate_editor_and_previews(bg, metrics, white_cards)
    print("All Lala assets generated successfully!")


if __name__ == "__main__":
    main()
