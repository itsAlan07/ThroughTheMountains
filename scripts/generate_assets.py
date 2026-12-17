#!/usr/bin/env python3
"""
Asset generator for ThroughTheMountains v0.1 (Zepp OS Watchface).
Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED).
Visual style: @isoipse_minimal_nero (1:1 faithful match to user reference)

Generates:
  - assets/trex3pro-48mm/bg.png         (480x480 topographic isoipse + 120-tick technical bezel,
                                         red cardinal ticks, amber W/E, curved STRESS & HYBRID CHARGE headers)
  - assets/trex3pro-48mm/icon.png       (324x324 watchface picker preview)
  - assets/trex3pro-48mm/clock/         (74px condensed technical HH:MM digits + white square colon + 26px white SS)
  - assets/trex3pro-48mm/clock_aod/     (74px hollow AOD digits, OPR verified < 10%)
  - assets/trex3pro-48mm/digits_temp/   (17px crisp white digits + °C for current temperature)
  - assets/trex3pro-48mm/digits_minmax/ (15px muted silver digits + ° for min/max temperature)
  - assets/trex3pro-48mm/digits_sun/    (16px crisp white digits + : for sunrise/sunset)
  - assets/trex3pro-48mm/icons/         (minimal vector-rendered icons matching exact reference)
  - watchface/metrics.generated.js      (optical kerning widths & glyph metadata)
  - docs/preview-normal.png             (480x480 simulated normal display preview)
  - docs/preview-aod.png                (480x480 simulated AOD display preview)
"""

import json
import math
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

# Exact palette sampled from @isoipse_minimal_nero reference
C_BG = (5, 5, 5, 255)                    # #050505 deep matte black
C_ISOIPSE_MINOR = (29, 31, 33, 255)      # #1D1F21 subtle fine contours
C_ISOIPSE_MAJOR = (38, 41, 44, 255)      # #26292C index contours
C_OUTER_RIM = (38, 40, 42, 255)          # #26282A thin circular outer ring
C_CARDINAL_RED = (221, 62, 59, 255)      # #DD3E3B cardinal 12/3/6/9 ticks
C_CARDINAL_AMBER = (217, 138, 62, 255)   # #D98A3E W / E cardinal letters
C_TICK_MAJOR = (142, 146, 150, 255)      # #8E9296 30° hour ticks
C_TICK_MINOR = (72, 75, 78, 255)         # #484B4E 3° fine ticks (120 total)
C_ARC_TRACK = (48, 50, 53, 255)          # #303235 subtle dark arc track
C_ARC_FILL = (202, 204, 206, 255)        # #CACC CE metallic silver-white progress arc
C_WHITE = (255, 255, 255, 255)           # #FFFFFF primary high-contrast text & clock
C_LABEL_GRAY = (166, 170, 174, 255)      # #A6AAAE STRESS / HYBRID CHARGE / min-max / outline icons
C_ICON_GRAY = (176, 180, 184, 255)       # #B0B4B8 outline icons
C_SUN_AMBER = (238, 149, 49, 255)        # #EE9531 sunrise & sunset icons
C_HEART_RED = (212, 39, 48, 255)         # #D42730 heart icon
C_AOD_STROKE = (182, 182, 182, 255)      # #B6B6B6 AOD hollow digits (R=G=B neutral)
C_AOD_COLON = (158, 158, 158, 255)       # #9E9E9E AOD colon

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def ensure_dirs():
    for sub in [
        ASSETS_DIR,
        ASSETS_DIR / "clock",
        ASSETS_DIR / "clock" / "sec",
        ASSETS_DIR / "clock_aod",
        ASSETS_DIR / "digits_temp",
        ASSETS_DIR / "digits_minmax",
        ASSETS_DIR / "digits_sun",
        ASSETS_DIR / "icons",
        DOCS_DIR,
        METRICS_OUT.parent,
    ]:
        sub.mkdir(parents=True, exist_ok=True)


def elevation_field(nx: float, ny: float) -> float:
    """
    Organic multi-peak alpine elevation field across [-1, 1]^2, extending cleanly
    to the outer rim just like the @isoipse_minimal_nero cartography style.
    """
    p1 = 1.30 * math.exp(-((nx + 0.56) ** 2 / 0.28 + (ny - 0.10) ** 2 / 0.34))
    p2 = 1.25 * math.exp(-((nx - 0.62) ** 2 / 0.25 + (ny - 0.04) ** 2 / 0.30))
    p3 = 0.95 * math.exp(-((nx + 0.08) ** 2 / 0.24 + (ny + 0.62) ** 2 / 0.22))
    p4 = 0.88 * math.exp(-((nx + 0.04) ** 2 / 0.16 + (ny - 0.50) ** 2 / 0.18))
    p5 = 0.62 * math.exp(-((nx - 0.55) ** 2 / 0.18 + (ny + 0.55) ** 2 / 0.20))
    v1 = -0.58 * math.exp(-((nx - 0.18) ** 2 / 0.18 + (ny - 0.16) ** 2 / 0.22))
    wave = (
        0.13 * math.sin(3.1 * nx + 1.6 * ny + 0.4)
        + 0.09 * math.cos(3.4 * ny - 2.3 * nx - 0.5)
        + 0.05 * math.sin(5.2 * nx - 3.8 * ny + 1.1)
    )
    return p1 + p2 + p3 + p4 + p5 + v1 + wave


def draw_curved_text(
    canvas: Image.Image,
    text: str,
    radius: float,
    center_deg: float,
    font_path: str,
    font_size: int,
    color: tuple,
    bottom: bool = False,
    char_pad_px: float = 1.2,
    ss: int = 2,
):
    """
    Draw crisp anti-aliased text following a circular arc.
    - center_deg: clock angle in degrees (0 = 12 o'clock, 180 = 6 o'clock).
    - bottom=False: upright along top arc (left-to-right clockwise).
    - bottom=True: upright along bottom arc (left-to-right counter-clockwise).
    """
    font = ImageFont.truetype(font_path, int(font_size * ss))
    tmp = Image.new("RGBA", (font_size * ss * 3, font_size * ss * 3), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)

    advances = []
    for ch in text:
        if ch == " ":
            advances.append(font_size * ss * 0.36)
        else:
            bb = td.textbbox((0, 0), ch, font=font)
            advances.append((bb[2] - bb[0]) + char_pad_px * ss)

    r_ss = radius * ss
    total_arc = sum(advances)
    total_ang = math.degrees(total_arc / r_ss)

    cur_arc = -total_arc / 2.0
    scx, scy = CX * ss, CY * ss

    for ch, adv in zip(text, advances):
        mid_arc = cur_arc + adv / 2.0
        cur_arc += adv
        if ch == " ":
            continue

        d_ang = math.degrees(mid_arc / r_ss)
        if not bottom:
            clock_deg = center_deg + d_ang
            rot_deg = -clock_deg  # PIL rotate is CCW
        else:
            clock_deg = center_deg - d_ang
            rot_deg = 180.0 - clock_deg

        # Render glyph centered in a small square patch
        patch_sz = int(font_size * ss * 2.2)
        patch = Image.new("RGBA", (patch_sz, patch_sz), (0, 0, 0, 0))
        pd = ImageDraw.Draw(patch)
        bb = pd.textbbox((0, 0), ch, font=font)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        pd.text(((patch_sz - gw) / 2 - bb[0], (patch_sz - gh) / 2 - bb[1]), ch, font=font, fill=color)

        rotated = patch.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
        rad = math.radians(clock_deg - 90.0)
        px = scx + math.cos(rad) * r_ss - rotated.width / 2.0
        py = scy + math.sin(rad) * r_ss - rotated.height / 2.0
        canvas.alpha_composite(rotated, (int(round(px)), int(round(py))))


def draw_rotated_icon_on_arc(
    canvas: Image.Image,
    icon_img: Image.Image,
    radius: float,
    clock_deg: float,
    bottom: bool = False,
    ss: int = 2,
):
    """Place a supersampled icon along a circular arc rotated tangentially."""
    rot_deg = (180.0 - clock_deg) if bottom else (-clock_deg)
    rotated = icon_img.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
    rad = math.radians(clock_deg - 90.0)
    r_ss = radius * ss
    px = CX * ss + math.cos(rad) * r_ss - rotated.width / 2.0
    py = CY * ss + math.sin(rad) * r_ss - rotated.height / 2.0
    canvas.alpha_composite(rotated, (int(round(px)), int(round(py))))


def make_stress_pulse_icon_ss(ss: int = 2) -> Image.Image:
    """Minimal ECG pulse + small '+' icon (like reference beside STRESS)."""
    w, h = 18 * ss, 16 * ss
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(1.4 * ss))
    pts = [
        (1 * ss, 9.5 * ss),
        (4.5 * ss, 9.5 * ss),
        (6.8 * ss, 4.2 * ss),
        (9.5 * ss, 13.8 * ss),
        (11.8 * ss, 8.8 * ss),
        (15.5 * ss, 8.8 * ss),
    ]
    d.line(pts, fill=C_LABEL_GRAY, width=lw, joint="curve")
    # Tiny '+' top-right
    d.line([13.2 * ss, 2.2 * ss, 13.2 * ss, 6.2 * ss], fill=C_LABEL_GRAY, width=max(1, int(1.2 * ss)))
    d.line([11.2 * ss, 4.2 * ss, 15.2 * ss, 4.2 * ss], fill=C_LABEL_GRAY, width=max(1, int(1.2 * ss)))
    return im


def make_hybrid_charge_icon_ss(ss: int = 2) -> Image.Image:
    """Minimal battery+bolt+leaf icon (like reference beside HYBRID CHARGE)."""
    w, h = 18 * ss, 18 * ss
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Battery body (left-center)
    d.rounded_rectangle([3.0 * ss, 3.8 * ss, 11.2 * ss, 15.2 * ss], radius=1.5 * ss, fill=C_ICON_GRAY)
    d.rectangle([5.5 * ss, 2.0 * ss, 8.7 * ss, 3.8 * ss], fill=C_ICON_GRAY)
    # Dark lightning cutout inside battery
    bolt = [
        (7.7 * ss, 5.2 * ss),
        (5.1 * ss, 9.6 * ss),
        (7.2 * ss, 9.6 * ss),
        (6.4 * ss, 13.8 * ss),
        (9.2 * ss, 8.8 * ss),
        (7.1 * ss, 8.8 * ss),
    ]
    d.polygon(bolt, fill=C_BG)
    # Small eco/hybrid leaf tucked on bottom-right
    leaf = [
        (10.5 * ss, 15.0 * ss),
        (11.5 * ss, 10.6 * ss),
        (15.8 * ss, 9.2 * ss),
        (14.8 * ss, 14.0 * ss),
    ]
    d.polygon(leaf, fill=C_ICON_GRAY)
    d.line([10.5 * ss, 15.0 * ss, 14.5 * ss, 10.8 * ss], fill=C_BG, width=max(1, int(0.9 * ss)))
    return im


def generate_background() -> Image.Image:
    """
    Render 480x480 @isoipse_minimal_nero background matching reference 1:1:
      - Matte #050505 with organic topographic contour lines extending to the rim
        (including subtle dashed secondary contours in lower-middle)
      - Open dial (NO horizontal or vertical divider lines)
      - 120 fine 3° ticks, 8 silver 30° hour ticks, 4 bold red-orange cardinal bars (#DD3E3B)
      - Rotated amber W (9h) and E (3h) cardinal labels (#D98A3E)
      - Curved '[pulse+] STRESS' header along top inner arc & '[hybrid icon] HYBRID CHARGE' along bottom inner arc
      - Transparent alpha outside circular radius 238px
    """
    bg_1x = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px1 = bg_1x.load()

    step = 0.112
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

            r_c, g_c, b_c = C_BG[0], C_BG[1], C_BG[2]

            nx = dx / float(SCREEN_R)
            z = elevation_field(nx, ny)
            zx = (elevation_field(nx + 1.0 / SCREEN_R, ny) - elevation_field(nx - 1.0 / SCREEN_R, ny)) * 0.5
            zy = (elevation_field(nx, ny + 1.0 / SCREEN_R) - elevation_field(nx, ny - 1.0 / SCREEN_R)) * 0.5
            grad = math.hypot(zx, zy) + 1e-6

            idx_f = z / step
            nearest = round(idx_f)
            dist_px = (abs(idx_f - nearest) * step) / grad

            is_major = (int(nearest) % 4 == 0)
            is_dashed_contour = (int(nearest) % 5 == 2 and y > 260 and 155 < x < 325)
            half_w = 0.65 if is_major else 0.48

            if dist_px < half_w + 0.8:
                cov = max(0.0, min(1.0, (half_w + 0.8 - dist_px) / 0.95))

                # Subtle dashed contour effect in lower-center valley (matching reference!)
                if is_dashed_contour:
                    dash_phase = math.sin((x * 0.24 + y * 0.19) * 1.1)
                    if dash_phase < 0.05:
                        cov *= 0.0

                # Gentle radial fade right behind the big central HH:MM digits
                ell = ((x - CX) / 148.0) ** 2 + ((y - 238.0) / 52.0) ** 2
                feather = 0.25 + 0.75 * (1.0 - math.exp(-ell * 1.3))
                cov *= feather

                # Slight fade at extreme outer rim
                if dist > 233.0:
                    cov *= max(0.0, (SCREEN_R - dist) / 5.0)

                line_col = C_ISOIPSE_MAJOR if is_major else C_ISOIPSE_MINOR
                r_c = int(round(r_c + (line_col[0] - r_c) * cov))
                g_c = int(round(g_c + (line_col[1] - g_c) * cov))
                b_c = int(round(b_c + (line_col[2] - b_c) * cov))

            px1[x, y] = (r_c, g_c, b_c, int(round(255 * edge_alpha)))

    # 2x supersampled technical bezel + curved STRESS / HYBRID CHARGE headers
    ss = 2
    sw, sh = W * ss, H * ss
    scx, scy = CX * ss, CY * ss
    overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Subtle outer rim hairline (r = 237)
    r_rim = 237 * ss
    draw.ellipse([scx - r_rim, scy - r_rim, scx + r_rim, scy + r_rim], outline=C_OUTER_RIM, width=3)

    # 120 precision ticks around the dial (every 3 degrees)
    for i in range(120):
        deg = i * 3.0  # 0 = 12 o'clock
        rad = math.radians(deg - 90.0)
        cos_a, sin_a = math.cos(rad), math.sin(rad)

        is_cardinal = (i % 30 == 0)  # 0°, 90°, 180°, 270°
        is_hour = (i % 10 == 0)      # every 30°

        if is_cardinal:
            r0, r1 = 207 * ss, 232 * ss
            draw.line(
                [scx + cos_a * r0, scy + sin_a * r0, scx + cos_a * r1, scy + sin_a * r1],
                fill=C_CARDINAL_RED,
                width=6,
            )
        elif is_hour:
            r0, r1 = 207 * ss, 232 * ss
            draw.line(
                [scx + cos_a * r0, scy + sin_a * r0, scx + cos_a * r1, scy + sin_a * r1],
                fill=C_TICK_MAJOR,
                width=5,
            )
        else:
            r0, r1 = 213 * ss, 224 * ss
            draw.line(
                [scx + cos_a * r0, scy + sin_a * r0, scx + cos_a * r1, scy + sin_a * r1],
                fill=C_TICK_MINOR,
                width=2,
            )

    # Rotated amber cardinal letters W (9 o'clock) & E (3 o'clock)
    f_card = ImageFont.truetype(FONT_BOLD, 13 * ss)
    for letter, clock_deg, rot_deg in [("W", 270.0, 90.0), ("E", 90.0, -90.0)]:
        patch = Image.new("RGBA", (32 * ss, 32 * ss), (0, 0, 0, 0))
        pd = ImageDraw.Draw(patch)
        bb = pd.textbbox((0, 0), letter, font=f_card)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        pd.text(((32 * ss - gw) / 2 - bb[0], (32 * ss - gh) / 2 - bb[1]), letter, font=f_card, fill=C_CARDINAL_AMBER)
        rot = patch.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
        rad = math.radians(clock_deg - 90.0)
        r_pos = 191 * ss
        overlay.alpha_composite(
            rot,
            (int(round(scx + math.cos(rad) * r_pos - rot.width / 2)), int(round(scy + math.sin(rad) * r_pos - rot.height / 2))),
        )

    # Curved top header: [pulse+ icon] STRESS  (live number sits cleanly to the right at x=272)
    draw_rotated_icon_on_arc(overlay, make_stress_pulse_icon_ss(ss), radius=174.0, clock_deg=-17.5, bottom=False, ss=ss)
    draw_curved_text(
        overlay,
        "STRESS",
        radius=174.0,
        center_deg=-4.2,
        font_path=FONT_REG,
        font_size=14,
        color=C_LABEL_GRAY,
        bottom=False,
        char_pad_px=1.0,
        ss=ss,
    )

    # Curved bottom header: [battery-leaf icon] HYBRID CHARGE
    draw_rotated_icon_on_arc(overlay, make_hybrid_charge_icon_ss(ss), radius=173.0, clock_deg=202.5, bottom=True, ss=ss)
    draw_curved_text(
        overlay,
        "HYBRID CHARGE",
        radius=173.0,
        center_deg=176.0,
        font_path=FONT_REG,
        font_size=14,
        color=C_LABEL_GRAY,
        bottom=True,
        char_pad_px=0.9,
        ss=ss,
    )

    overlay_1x = overlay.resize((W, H), Image.Resampling.LANCZOS)
    final_bg = Image.alpha_composite(bg_1x, overlay_1x)

    # Enforce strict circular alpha mask (transparent corners outside SCREEN_R)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).ellipse(
        [scx - SCREEN_R * ss, scy - SCREEN_R * ss, scx + SCREEN_R * ss, scy + SCREEN_R * ss],
        fill=255,
    )
    mask_1x = mask.resize((W, H), Image.Resampling.LANCZOS)
    r, g, b, a = final_bg.split()
    a = ImageChops.darker(a, mask_1x)
    final_bg = Image.merge("RGBA", (r, g, b, a))

    final_bg.save(ASSETS_DIR / "bg.png", optimize=True)
    return final_bg


def draw_tech_digit(
    ch: str,
    target_h: int,
    color: tuple,
    stroke_ratio: float = 0.145,
    aspect: float = 0.60,
    hollow: bool = False,
    aod_stroke_px: int = 3,
) -> Image.Image:
    """
    Vector-rendered tall condensed semi-rounded industrial digits (0-9) matching
    the exact Eurostile/DIN-inspired geometric look of the @isoipse_minimal_nero reference.
    """
    ss = 4
    h = target_h * ss
    # Digit '1' is narrower for natural optical kerning
    w_base = int(round(target_h * (0.42 if ch == "1" else aspect))) * ss
    pad = 4 * ss
    cw = w_base + pad * 2
    ch_h = h + pad * 2

    im = Image.new("RGBA", (cw, ch_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    t = max(2, int(round(h * stroke_ratio)))  # stroke thickness
    r_out = int(round(w_base * 0.28))          # outer corner radius
    r_in = max(2, r_out - t)                   # inner counter radius

    x0, y0 = pad, pad
    x1, y1 = pad + w_base, pad + h
    ym = (y0 + y1) // 2
    xm = (x0 + x1) // 2

    def rounded_ring(bx0, by0, bx1, by1, rad, col):
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=rad, fill=col)
        ix0, iy0 = bx0 + t, by0 + t
        ix1, iy1 = bx1 - t, by1 - t
        if ix1 > ix0 and iy1 > iy0:
            d.rounded_rectangle([ix0, iy0, ix1, iy1], radius=max(1, rad - t), fill=(0, 0, 0, 0))

    if ch == "0":
        rounded_ring(x0, y0, x1, y1, r_out, color)

    elif ch == "1":
        # Tall vertical stem on right with angled top-left flag (exact reference '1'!)
        sx0 = x1 - t
        d.rectangle([sx0, y0, x1, y1], fill=color)
        # Angled serif flag at top-left
        flag = [
            (sx0, y0),
            (sx0 + 1, y0 + t),
            (x0, y0 + int(h * 0.19) + t * 0.65),
            (x0, y0 + int(h * 0.19) - t * 0.35),
        ]
        d.polygon(flag, fill=color)

    elif ch == "2":
        # Top arch + smooth diagonal sweep + flat bottom bar
        top_h = int(h * 0.44)
        rounded_ring(x0, y0, x1, y0 + top_h + t, r_out, color)
        # Clear lower-left of top arch
        d.rectangle([x0 - 2, y0 + int(h * 0.24), x1 - t - 1, y0 + top_h + t + 2], fill=(0, 0, 0, 0))
        d.rectangle([x0 - 2, y0 + int(h * 0.34), x1 + 2, y0 + top_h + t + 2], fill=(0, 0, 0, 0))
        # Diagonal bar from right-upper down to bottom-left
        diag = [
            (x1 - t, y0 + int(h * 0.34)),
            (x1, y0 + int(h * 0.34)),
            (x0 + t, y1 - t),
            (x0, y1 - t),
        ]
        d.polygon(diag, fill=color)
        # Flat bottom bar
        d.rectangle([x0, y1 - t, x1, y1], fill=color)

    elif ch == "3":
        # Two stacked semi-rounded loops open on the left
        mid_y = y0 + int(h * 0.48)
        rounded_ring(x0, y0, x1, mid_y + t // 2, r_out, color)
        rounded_ring(x0, mid_y - t // 2, x1, y1, r_out, color)
        # Open the left side
        d.rectangle([x0 - 2, y0 + t, x0 + int(w_base * 0.36), y1 - t], fill=(0, 0, 0, 0))
        # Crisp middle horizontal bar
        d.rectangle([x0 + int(w_base * 0.22), mid_y - t // 2, x1 - t // 2, mid_y + t // 2], fill=color)

    elif ch == "4":
        # Clean diagonal from top-right to mid-left + horizontal crossbar + right stem
        stem_x0 = x1 - int(w_base * 0.34)
        stem_x1 = stem_x0 + t
        bar_y0 = y0 + int(h * 0.62)
        bar_y1 = bar_y0 + t
        # Diagonal stroke
        diag = [
            (stem_x0 - int(t * 0.15), y0),
            (stem_x1, y0),
            (x0 + t, bar_y0),
            (x0, bar_y0),
        ]
        d.polygon(diag, fill=color)
        # Horizontal bar
        d.rectangle([x0, bar_y0, x1, bar_y1], fill=color)
        # Vertical stem
        d.rectangle([stem_x0, y0 + int(h * 0.34), stem_x1, y1], fill=color)

    elif ch == "5":
        mid_y = y0 + int(h * 0.44)
        # Lower rounded bowl open on top-left
        rounded_ring(x0, mid_y, x1, y1, r_out, color)
        d.rectangle([x0 - 2, mid_y + t, x0 + int(w_base * 0.32), y1 - t], fill=(0, 0, 0, 0))
        # Top bar + left vertical stem
        d.rectangle([x0, y0, x1 - int(w_base * 0.05), y0 + t], fill=color)
        d.rectangle([x0, y0, x0 + t, mid_y + t], fill=color)

    elif ch == "6":
        mid_y = y0 + int(h * 0.46)
        rounded_ring(x0, y0, x1, y1, r_out, color)
        # Open upper-right wall
        d.rectangle([x1 - t - 2, y0 + t, x1 + 2, mid_y], fill=(0, 0, 0, 0))
        # Inner bowl top bar
        d.rounded_rectangle([x0, mid_y, x1, y1], radius=r_out, fill=color)
        d.rounded_rectangle([x0 + t, mid_y + t, x1 - t, y1 - t], radius=max(1, r_out - t), fill=(0, 0, 0, 0))
        # Restore top-left outer arc seamlessly
        d.rectangle([x0, y0 + r_out, x0 + t, mid_y + r_out], fill=color)

    elif ch == "7":
        # Flat crisp top bar + smooth diagonal to bottom-left (exact reference '7'!)
        d.rectangle([x0, y0, x1, y0 + t], fill=color)
        d.rectangle([x1 - t, y0, x1, y0 + int(h * 0.16)], fill=color)
        diag = [
            (x1 - t, y0 + int(h * 0.12)),
            (x1, y0 + int(h * 0.12)),
            (x0 + int(w_base * 0.18) + t, y1),
            (x0 + int(w_base * 0.18), y1),
        ]
        d.polygon(diag, fill=color)

    elif ch == "8":
        # Two crisp stacked squircle loops (exact reference '8'!)
        mid_y = y0 + int(h * 0.48)
        rounded_ring(x0, y0, x1, mid_y + t // 2, r_out, color)
        rounded_ring(x0, mid_y - t // 2, x1, y1, r_out, color)
        # Re-fill center waist cleanly
        d.rectangle([x0 + r_out // 2, mid_y - t // 2, x1 - r_out // 2, mid_y + t // 2], fill=color)

    elif ch == "9":
        # 180-degree rotated '6'
        six = draw_tech_digit("6", target_h, color, stroke_ratio, aspect, hollow=False)
        im = six.rotate(180)
        if hollow:
            return hollowize_image(im, color, aod_stroke_px)
        return im

    # Crop tightly horizontally (+2px padding) and to exact target_h vertically
    box = im.split()[3].getbbox()
    if box:
        im = im.crop((max(0, box[0] - 2 * ss), pad, min(cw, box[2] + 2 * ss), pad + h))

    out_w = max(4, int(round(im.width / float(ss))))
    out = im.resize((out_w, target_h), Image.Resampling.LANCZOS)

    if hollow:
        return hollowize_image(out, color, aod_stroke_px)
    return out


def hollowize_image(img: Image.Image, color: tuple, stroke_px: int = 3) -> Image.Image:
    """Convert a solid glyph PNG into a completely closed, clean hollow AOD stroke preserving exact dimensions."""
    ss = 2
    pad = 8 * ss
    big = img.resize((img.width * ss, img.height * ss), Image.Resampling.LANCZOS)
    padded = Image.new("RGBA", (big.width + pad * 2, big.height + pad * 2), (0, 0, 0, 0))
    padded.alpha_composite(big, (pad, pad))
    alpha = padded.split()[3]
    k = max(3, stroke_px * ss + 1)
    if k % 2 == 0:
        k += 1
    eroded = alpha.filter(ImageFilter.MinFilter(k))
    ring = ImageChops.subtract(alpha, eroded)
    solid = Image.new("RGBA", padded.size, (color[0], color[1], color[2], 255))
    solid.putalpha(ring)
    cropped = solid.crop((pad, pad, pad + big.width, pad + big.height))
    return cropped.resize(img.size, Image.Resampling.LANCZOS)


def render_square_colon(target_h: int, color: tuple, width: int = 18, dot_sz: int = 10) -> Image.Image:
    """Crisp white square colon matching the reference 17:08."""
    ss = 4
    im = Image.new("RGBA", (width * ss, target_h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = (width * ss) // 2
    half = (dot_sz * ss) // 2
    y1 = int(target_h * 0.34 * ss)
    y2 = int(target_h * 0.70 * ss)
    rad = max(2, int(dot_sz * ss * 0.14))
    d.rounded_rectangle([cx - half, y1 - half, cx + half, y1 + half], radius=rad, fill=color)
    d.rounded_rectangle([cx - half, y2 - half, cx + half, y2 + half], radius=rad, fill=color)
    return im.resize((width, target_h), Image.Resampling.LANCZOS)


def render_font_glyph(
    text: str,
    font_path: str,
    font_size: int,
    target_h: int,
    color: tuple,
    condense: float = 0.94,
    fixed_width: int = None,
) -> Image.Image:
    ss = 3
    font = ImageFont.truetype(font_path, int(font_size * ss))
    tmp = Image.new("RGBA", (font_size * ss * 5, font_size * ss * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), text, font=font)
    ref = td.textbbox((0, 0), "0", font=font)
    tw = max(1, bb[2] - bb[0])
    ref_h = max(1, ref[3] - ref[1])
    ch = int(ref_h * 1.28)
    cw = tw + 12 * ss
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox = (cw - tw) // 2 - bb[0]
    oy = (ch - ref_h) // 2 - ref[1]
    d.text((ox, oy), text, font=font, fill=color)
    ab = im.split()[3].getbbox()
    if ab:
        im = im.crop((max(0, ab[0] - ss), 0, min(cw, ab[2] + ss), ch))
    scale = target_h / float(ch)
    ow = max(3, int(round(im.width * scale * condense)))
    res = im.resize((ow, target_h), Image.Resampling.LANCZOS)
    if fixed_width is not None:
        box = Image.new("RGBA", (fixed_width, target_h), (0, 0, 0, 0))
        box.alpha_composite(res, ((fixed_width - res.width) // 2, 0))
        return box
    return res


def generate_glyphs() -> dict:
    metrics = {"clock": {}, "clockAod": {}, "seconds": {}}

    # 1. Main HH:MM industrial condensed digits (74px tall, pure white #FFFFFF)
    clock_h = 74
    for ch in "0123456789":
        im = draw_tech_digit(ch, target_h=clock_h, color=C_WHITE, stroke_ratio=0.145, aspect=0.61)
        im.save(ASSETS_DIR / "clock" / f"{ch}.png", optimize=True)
        metrics["clock"][ch] = {"src": f"clock/{ch}.png", "w": im.width, "h": im.height}

        im_aod = hollowize_image(im, C_AOD_STROKE, stroke_px=3)
        im_aod.save(ASSETS_DIR / "clock_aod" / f"{ch}.png", optimize=True)
        metrics["clockAod"][ch] = {"src": f"clock_aod/{ch}.png", "w": im_aod.width, "h": im_aod.height}

    colon = render_square_colon(clock_h, C_WHITE, width=18, dot_sz=10)
    colon.save(ASSETS_DIR / "clock" / "colon.png", optimize=True)
    metrics["clock"][":"] = {"src": "clock/colon.png", "w": colon.width, "h": colon.height}

    colon_aod = render_square_colon(clock_h, C_AOD_COLON, width=18, dot_sz=8)
    colon_aod.save(ASSETS_DIR / "clock_aod" / "colon.png", optimize=True)
    metrics["clockAod"][":"] = {"src": "clock_aod/colon.png", "w": colon_aod.width, "h": colon_aod.height}

    # 2. Seconds SS digits (27px tall, pure white #FFFFFF matching reference '42')
    sec_h = 27
    for ch in "0123456789":
        im = draw_tech_digit(ch, target_h=sec_h, color=C_WHITE, stroke_ratio=0.145, aspect=0.62)
        boxed = Image.new("RGBA", (19, sec_h), (0, 0, 0, 0))
        boxed.alpha_composite(im, ((19 - im.width) // 2, 0))
        boxed.save(ASSETS_DIR / "clock" / "sec" / f"{ch}.png", optimize=True)
        metrics["seconds"][ch] = {"src": f"clock/sec/{ch}.png", "w": boxed.width, "h": boxed.height}

    # 3. Current Temperature TEXT_IMG font (17px crisp white, °C and °F units)
    th = 17
    for ch in "0123456789":
        render_font_glyph(ch, FONT_BOLD, 16, th, C_WHITE, 0.94, 10).save(ASSETS_DIR / "digits_temp" / f"{ch}.png", optimize=True)
    render_font_glyph("-", FONT_BOLD, 16, th, C_WHITE, 0.94, 6).save(ASSETS_DIR / "digits_temp" / "minus.png", optimize=True)
    render_font_glyph("°C", FONT_BOLD, 16, th, C_WHITE, 0.95, 19).save(ASSETS_DIR / "digits_temp" / "deg_c.png", optimize=True)
    render_font_glyph("°F", FONT_BOLD, 16, th, C_WHITE, 0.95, 18).save(ASSETS_DIR / "digits_temp" / "deg_f.png", optimize=True)
    render_font_glyph("--°C", FONT_BOLD, 15, th, C_LABEL_GRAY, 0.92, 32).save(ASSETS_DIR / "digits_temp" / "dash.png", optimize=True)

    # 4. Min/Max Temperature TEXT_IMG font (15px muted silver-gray #A6AAAE, ° unit)
    mh = 15
    for ch in "0123456789":
        render_font_glyph(ch, FONT_REG, 14, mh, C_LABEL_GRAY, 0.95, 9).save(ASSETS_DIR / "digits_minmax" / f"{ch}.png", optimize=True)
    render_font_glyph("-", FONT_REG, 14, mh, C_LABEL_GRAY, 0.95, 5).save(ASSETS_DIR / "digits_minmax" / "minus.png", optimize=True)
    render_font_glyph("°", FONT_REG, 14, mh, C_LABEL_GRAY, 1.0, 6).save(ASSETS_DIR / "digits_minmax" / "deg.png", optimize=True)
    render_font_glyph("--°", FONT_REG, 14, mh, C_LABEL_GRAY, 0.92, 20).save(ASSETS_DIR / "digits_minmax" / "dash.png", optimize=True)

    # 5. Sunrise / Sunset TEXT_IMG font (16px crisp white #FFFFFF, : separator)
    sh = 16
    for ch in "0123456789":
        render_font_glyph(ch, FONT_BOLD, 15, sh, C_WHITE, 0.93, 9).save(ASSETS_DIR / "digits_sun" / f"{ch}.png", optimize=True)
    render_square_colon(sh, C_WHITE, width=5, dot_sz=2).save(ASSETS_DIR / "digits_sun" / "colon.png", optimize=True)
    render_font_glyph("--:--", FONT_BOLD, 14, sh, C_LABEL_GRAY, 0.92, 34).save(ASSETS_DIR / "digits_sun" / "dash_time.png", optimize=True)

    METRICS_OUT.write_text(
        "// Auto-generated by scripts/generate_assets.py — do not edit manually.\n"
        f"export const GLYPH_METRICS = {json.dumps(metrics, indent=2)}\n",
        encoding="utf-8",
    )
    return metrics


def generate_icons():
    """Render minimal technical icons matching exact @isoipse_minimal_nero reference."""
    ss = 4

    def make_icon(w, h, fn, name):
        im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im), ss)
        im.resize((w, h), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icons" / name, optimize=True)

    # 1. Outline silver thermometer with right-side graduation ticks (14x18)
    def draw_thermo(d, s):
        d.rounded_rectangle([3.2 * s, 1.4 * s, 7.6 * s, 11.8 * s], radius=2.2 * s, outline=C_ICON_GRAY, width=int(1.2 * s))
        d.ellipse([2.0 * s, 10.6 * s, 8.8 * s, 17.0 * s], outline=C_ICON_GRAY, width=int(1.2 * s))
        d.ellipse([3.8 * s, 12.4 * s, 7.0 * s, 15.2 * s], fill=C_ICON_GRAY)
        d.line([5.4 * s, 6.2 * s, 5.4 * s, 13.0 * s], fill=C_ICON_GRAY, width=int(1.3 * s))
        # Tiny graduation ticks on right side (matching reference!)
        for ty in (3.5, 6.0, 8.5):
            d.line([9.5 * s, ty * s, 12.2 * s, ty * s], fill=C_ICON_GRAY, width=int(1.1 * s))

    make_icon(14, 18, draw_thermo, "thermo.png")

    # 2. Solid tiny down & up triangles for min/max temp (9x9)
    def draw_tri_down(d, s):
        d.polygon([(1.2 * s, 2.2 * s), (7.8 * s, 2.2 * s), (4.5 * s, 7.0 * s)], fill=C_LABEL_GRAY)

    def draw_tri_up(d, s):
        d.polygon([(1.2 * s, 7.0 * s), (7.8 * s, 7.0 * s), (4.5 * s, 2.2 * s)], fill=C_LABEL_GRAY)

    make_icon(9, 9, draw_tri_down, "temp_min.png")
    make_icon(9, 9, draw_tri_up, "temp_max.png")

    # 3. Warm amber sunrise & sunset icons with radiating rays + horizon + arrow (19x16)
    def draw_sun_base(d, s, up: bool):
        # Horizon bar
        d.line([1.5 * s, 13.8 * s, 17.5 * s, 13.8 * s], fill=C_SUN_AMBER, width=int(1.4 * s))
        # Half sun dome
        d.pieslice([5.2 * s, 9.2 * s, 13.8 * s, 17.8 * s], start=180, end=360, fill=C_SUN_AMBER)
        # Side rays
        rays = [
            (2.4, 11.2, 4.2, 11.8),
            (16.6, 11.2, 14.8, 11.8),
            (4.2, 7.2, 5.8, 8.8),
            (14.8, 7.2, 13.2, 8.8),
        ]
        for x0, y0, x1, y1 in rays:
            d.line([x0 * s, y0 * s, x1 * s, y1 * s], fill=C_SUN_AMBER, width=int(1.2 * s))
        # Small center vertical arrow (up for sunrise, down for sunset)
        d.line([9.5 * s, 1.8 * s, 9.5 * s, 7.4 * s], fill=C_SUN_AMBER, width=int(1.3 * s))
        if up:
            d.line([7.2 * s, 4.2 * s, 9.5 * s, 1.8 * s], fill=C_SUN_AMBER, width=int(1.3 * s))
            d.line([11.8 * s, 4.2 * s, 9.5 * s, 1.8 * s], fill=C_SUN_AMBER, width=int(1.3 * s))
        else:
            d.line([7.2 * s, 5.2 * s, 9.5 * s, 7.6 * s], fill=C_SUN_AMBER, width=int(1.3 * s))
            d.line([11.8 * s, 5.2 * s, 9.5 * s, 7.6 * s], fill=C_SUN_AMBER, width=int(1.3 * s))

    make_icon(19, 16, lambda d, s: draw_sun_base(d, s, True), "sunrise.png")
    make_icon(19, 16, lambda d, s: draw_sun_base(d, s, False), "sunset.png")

    # 4. Outline two-pin S-curve distance route icon (16x15, silver gray)
    def draw_distance(d, s):
        # Bottom-left pin
        d.ellipse([1.5 * s, 7.5 * s, 5.5 * s, 11.5 * s], outline=C_ICON_GRAY, width=int(1.2 * s))
        d.polygon([(2.1 * s, 10.6 * s), (4.9 * s, 10.6 * s), (3.5 * s, 13.8 * s)], fill=C_ICON_GRAY)
        # Top-right pin
        d.ellipse([10.5 * s, 1.4 * s, 14.5 * s, 5.4 * s], outline=C_ICON_GRAY, width=int(1.2 * s))
        d.polygon([(11.1 * s, 4.5 * s), (13.9 * s, 4.5 * s), (12.5 * s, 7.6 * s)], fill=C_ICON_GRAY)
        # Winding trail connector
        d.line(
            [(4.5 * s, 13.4 * s), (9.5 * s, 13.4 * s), (12.2 * s, 11.2 * s), (7.8 * s, 9.5 * s), (11.5 * s, 7.6 * s)],
            fill=C_ICON_GRAY,
            width=int(1.15 * s),
            joint="curve",
        )

    make_icon(16, 15, draw_distance, "distance.png")

    # 5. Running shoe / sneaker silhouette icon for steps (16x14, silver gray)
    def draw_shoe(d, s):
        shoe = [
            (2.2 * s, 8.8 * s),
            (3.4 * s, 4.0 * s),
            (6.0 * s, 4.4 * s),
            (8.6 * s, 7.0 * s),
            (13.8 * s, 8.6 * s),
            (14.8 * s, 10.4 * s),
            (14.4 * s, 11.6 * s),
            (2.2 * s, 11.6 * s),
        ]
        d.polygon(shoe, fill=C_ICON_GRAY)
        # Subtle sole line cutout
        d.line([2.2 * s, 10.2 * s, 14.5 * s, 10.2 * s], fill=C_BG, width=int(0.9 * s))
        # Tiny laces ticks
        d.line([6.8 * s, 5.6 * s, 8.2 * s, 5.0 * s], fill=C_BG, width=int(0.9 * s))
        d.line([8.0 * s, 6.8 * s, 9.5 * s, 6.2 * s], fill=C_BG, width=int(0.9 * s))

    make_icon(16, 14, draw_shoe, "steps.png")

    # 6. Vivid crimson red heart icon (16x14)
    def draw_heart(d, s):
        d.ellipse([1.8 * s, 1.8 * s, 8.2 * s, 8.2 * s], fill=C_HEART_RED)
        d.ellipse([7.8 * s, 1.8 * s, 14.2 * s, 8.2 * s], fill=C_HEART_RED)
        d.polygon([(2.3 * s, 6.2 * s), (13.7 * s, 6.2 * s), (8.0 * s, 13.2 * s)], fill=C_HEART_RED)

    make_icon(16, 14, draw_heart, "heart.png")

    # 7. Vertical outline battery icon (11x16, silver normal / red-orange low)
    def make_batt(col, name):
        def draw_batt(d, s):
            d.rectangle([3.8 * s, 1.2 * s, 7.2 * s, 2.8 * s], fill=col)
            d.rounded_rectangle([1.6 * s, 2.8 * s, 9.4 * s, 14.8 * s], radius=1.5 * s, outline=col, width=int(1.25 * s))
            d.rounded_rectangle([3.4 * s, 4.6 * s, 7.6 * s, 13.0 * s], radius=0.8 * s, fill=col)

        make_icon(11, 16, draw_batt, name)

    make_batt(C_ICON_GRAY, "battery.png")
    make_batt(C_CARDINAL_RED, "battery_low.png")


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


def paste_digit_string(canvas: Image.Image, folder: Path, text: str, x: int, y: int, space: int = 0, align: str = "left"):
    glyphs = []
    i = 0
    while i < len(text):
        if text[i : i + 2] == "°C":
            p = folder / "deg_c.png"
            i += 2
        elif text[i] == "-":
            p = folder / "minus.png"
            i += 1
        elif text[i] == "°":
            p = folder / "deg.png"
            i += 1
        elif text[i] == ":":
            p = folder / "colon.png"
            i += 1
        else:
            p = folder / f"{text[i]}.png"
            i += 1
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


def draw_spaced_text(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str, font: ImageFont.FreeTypeFont, color: tuple, spacing: int = 2):
    widths = [draw.textbbox((0, 0), ch, font=font)[2] - draw.textbbox((0, 0), ch, font=font)[0] if ch != " " else 6 for ch in text]
    total_w = sum(widths) + spacing * max(0, len(text) - 1)
    x = cx - total_w // 2
    for ch, cw in zip(text, widths):
        if ch != " ":
            draw.text((x, y), ch, font=font, fill=color)
        x += cw + spacing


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


def render_clock_into(canvas: Image.Image, metrics: dict, time_str: str, sec_str: str, is_aod: bool):
    gset = metrics["clockAod"] if is_aod else metrics["clock"]
    chars = list(time_str)
    gap = 4
    hhmm_w = sum(gset[c]["w"] for c in chars) + gap * (len(chars) - 1)

    if is_aod:
        start_x = round((W - hhmm_w) / 2)
    else:
        # Center HH:MM cleanly at x = 238 (matching reference: 127..348 -> center 237.5, seconds to the right!)
        start_x = round(238 - hhmm_w / 2)

    cur_x = start_x
    clock_y = 203
    for c in chars:
        im = Image.open(ASSETS_DIR / gset[c]["src"]).convert("RGBA")
        canvas.alpha_composite(im, (cur_x, clock_y))
        cur_x += gset[c]["w"] + gap

    if not is_aod and sec_str:
        sx = cur_x - gap + 12
        sy = 250
        for sc in sec_str:
            im = Image.open(ASSETS_DIR / metrics["seconds"][sc]["src"]).convert("RGBA")
            canvas.alpha_composite(im, (sx, sy))
            sx += metrics["seconds"][sc]["w"] + 1


def generate_previews(bg: Image.Image, metrics: dict):
    f_date = ImageFont.truetype(FONT_BOLD, 18)
    f_metric = ImageFont.truetype(FONT_BOLD, 16)
    f_stress = ImageFont.truetype(FONT_BOLD, 17)

    # --- NORMAL PREVIEW (17:08 42, matching reference!) ---
    normal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    normal.alpha_composite(bg)
    d = ImageDraw.Draw(normal)

    # Top Stress Arc (r=192, -34°..+34°, silver-white fill)
    draw_zepp_arc(normal, CX, CY, 192, -34, 34, 100, 4, C_ARC_TRACK)
    draw_zepp_arc(normal, CX, CY, 192, -34, 34, 34, 4, C_ARC_FILL)
    d.text((271, 61), "34", font=f_stress, fill=C_WHITE)

    # Upper-Left: Temperature block
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "thermo.png"), (99, 100))
    paste_digit_string(normal, ASSETS_DIR / "digits_temp", "10°C", 118, 101, space=1)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_min.png"), (84, 132))
    paste_digit_string(normal, ASSETS_DIR / "digits_minmax", "6°", 95, 128, space=0)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "temp_max.png"), (123, 132))
    paste_digit_string(normal, ASSETS_DIR / "digits_minmax", "12°", 134, 128, space=0)

    # Upper-Right: Sunrise & Sunset (time LEFT, amber icon RIGHT, staggered along rim)
    paste_digit_string(normal, ASSETS_DIR / "digits_sun", "07:15", 342, 102, space=0, align="right")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "sunrise.png"), (346, 101))
    paste_digit_string(normal, ASSETS_DIR / "digits_sun", "16:38", 374, 129, space=0, align="right")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "sunset.png"), (378, 128))

    # Central Date (clean, spaced, pure white, no icon/extra text) + HH:MM + SS
    draw_spaced_text(d, CX, 161, "GIO 17 DIC", f_date, C_WHITE, spacing=2)
    render_clock_into(normal, metrics, "17:08", "42", is_aod=False)

    # Lower-Left: Distance & Steps (staggered along rim)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "distance.png"), (86, 320))
    d.text((106, 319), "0.8 KM", font=f_metric, fill=C_WHITE)
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "steps.png"), (104, 347))
    d.text((125, 346), "2840", font=f_metric, fill=C_WHITE)

    # Lower-Right: Heart Rate & Battery (text RIGHT-aligned on LEFT, icon on RIGHT)
    d.text((371, 319), "69 BPM", font=f_metric, fill=C_WHITE, anchor="ra")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "heart.png"), (377, 321))
    d.text((352, 346), "100%", font=f_metric, fill=C_WHITE, anchor="ra")
    normal.alpha_composite(Image.open(ASSETS_DIR / "icons" / "battery.png"), (358, 347))

    # Bottom Hybrid Charge Arc (r=192, 214°..146° left-to-right, silver-white fill)
    draw_zepp_arc(normal, CX, CY, 192, 214, 146, 100, 4, C_ARC_TRACK)
    draw_zepp_arc(normal, CX, CY, 192, 214, 146, 48, 4, C_ARC_FILL)

    normal.save(DOCS_DIR / "preview-normal.png", optimize=True)
    normal.resize((324, 324), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icon.png", optimize=True)

    # --- AOD PREVIEW (pure black, hollow digits, verified OPR < 10%) ---
    def build_aod(t_str: str) -> Image.Image:
        aod = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        ad = ImageDraw.Draw(aod)
        draw_spaced_text(ad, CX, 161, "GIO 17 DIC", f_date, (154, 154, 154, 255), spacing=2)
        render_clock_into(aod, metrics, t_str, "", is_aod=True)
        return aod

    aod_1708 = build_aod("17:08")
    aod_8888 = build_aod("88:88")
    opr_1708 = measure_aod_opr(aod_1708)
    opr_8888 = measure_aod_opr(aod_8888)

    mask = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(mask).ellipse([4, 4, W * 2 - 4, H * 2 - 4], fill=255)
    aod_prev = aod_1708.copy()
    aod_prev.putalpha(mask.resize((W, H), Image.Resampling.LANCZOS))
    aod_prev.save(DOCS_DIR / "preview-aod.png", optimize=True)

    print(f"AOD OPR (17:08): {opr_1708:.2f}%  |  Worst-case (88:88): {opr_8888:.2f}%  (Zepp limit <= 10.0%)")
    assert opr_8888 <= 10.0, f"AOD OPR exceeded 10%: {opr_8888:.2f}%"


def main():
    ensure_dirs()
    print("Generating @isoipse_minimal_nero background (1:1 reference style)...")
    bg = generate_background()
    print("Generating condensed industrial clock, AOD, and metric glyphs...")
    metrics = generate_glyphs()
    print("Generating reference-matched minimal icons...")
    generate_icons()
    print("Generating previews + 324x324 icon.png...")
    generate_previews(bg, metrics)
    print("Done!")


if __name__ == "__main__":
    main()
