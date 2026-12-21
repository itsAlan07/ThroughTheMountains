/**
 * Visual tokens, coordinates, and bitmap font maps for Lala v0.1.
 * Style: Tactical Crimson HUD + Topographic Isoipse + Dual-Ring Bezel
 * Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED, designWidth: 480)
 */

export const SCREEN = {
  W: 480,
  H: 480,
  CX: 240,
  CY: 240,
}

// Neutral grays intentionally keep R === G === B to avoid RGB565 blue/green tinting on AMOLED.
export const COLORS = {
  BG: 0x050505,
  BG_AOD: 0x000000,
  ISOIPSE: 0x262120,
  ACCENT: 0xc8352f, // Default Stealth Red (balanced tactical crimson)
  WHITE: 0xffffff,
  LIGHT_GRAY: 0xd8d8d8,
  MID_GRAY: 0x9c9c9c,
  TRACK: 0x481a18,
  AOD_DATE: 0x9e9e9e,
}

// Native Watchface Edit Mode (WATCHFACE_EDIT_GROUP) constants & 6 selectable color themes
export const THEME_EDIT = {
  EDIT_ID: 101,
  TYPE_BASE: 100001,
  BOX: { x: 110, y: 110, w: 260, h: 260 },
  TIPS: { x: 10, y: 268, width: 240, margin: 4 },
}

// Same 6 selectable color themes as ThroughTheMountains, with balanced Stealth Red as default (#1).
export const THEMES = [
  { key: 'stealth',  name: 'Stealth Red',    titleSc: '隐秘红', titleTc: '隱秘紅', hex: 0xc8352f, trackHex: 0x461816 },
  { key: 'magma',    name: 'Magma Orange',   titleSc: '岩浆橙', titleTc: '岩漿橙', hex: 0xe05a2b, trackHex: 0x4a2314 },
  { key: 'tactical', name: 'Tactical Green', titleSc: '战术绿', titleTc: '戰術綠', hex: 0x7aa84f, trackHex: 0x243519 },
  { key: 'arctic',   name: 'Arctic Cyan',    titleSc: '极地青', titleTc: '極地青', hex: 0x00b8d4, trackHex: 0x0d3840 },
  { key: 'solar',    name: 'Solar Amber',    titleSc: '日光琥珀', titleTc: '日光琥珀', hex: 0xf5a623, trackHex: 0x4a320e },
  { key: 'ice',      name: 'Ice White',      titleSc: '冰霜白', titleTc: '冰霜白', hex: 0xcccccc, trackHex: 0x323232 },
]

export function resolveThemeByTypeId(typeId) {
  if (typeof typeId === 'number' && Number.isFinite(typeId)) {
    const idx = typeId - THEME_EDIT.TYPE_BASE
    if (idx >= 0 && idx < THEMES.length) return THEMES[idx]
  }
  return THEMES[0]
}

export function getThemeAssets(theme) {
  const k = (theme && theme.key) || 'stealth'
  const base = `themes/${k}`
  return {
    lubber: `${base}/lubber.png`,
    compassN: `${base}/n.png`,
    compassTick: `${base}/tick.png`,
    // Clock colon is crisp pure white in normal mode & dimmed hollow-matched gray in AOD
    colon: 'clock/colon.png',
    colonAod: 'clock_aod/colon.png',
    degMd: 'digits_md/deg.png',
    degSm: 'digits_sm/deg.png',
    secPrefix: `${base}/sec`,
    corners: {
      TL: `${base}/corner_tl.png`,
      TR: `${base}/corner_tr.png`,
      BL: `${base}/corner_bl.png`,
      BR: `${base}/corner_br.png`,
    },
    hybridImages: Array.from({ length: 21 }, (_v, i) => `${base}/hybrid/${i}.png`),
    icons: {
      THERMO: `${base}/icons/thermo.png`,
      TEMP_MAX: 'icons/temp_max.png',
      SUNRISE: `${base}/icons/sunrise.png`,
      SUNSET: `${base}/icons/sunset.png`,
      ALTITUDE: `${base}/icons/altitude.png`,
      DISTANCE: `${base}/icons/distance.png`,
      STEPS: `${base}/icons/steps.png`,
      HEART: `${base}/icons/heart.png`,
      BATTERY: `${base}/icons/battery.png`,
      BATTERY_LOW: `${base}/icons/battery_low.png`,
    },
  }
}

// Arc geometry — Zepp OS ARC_PROGRESS uses clock orientation:
// 0° = 12 o'clock, 90° = 3 o'clock, 180° = 6 o'clock, 270° = 9 o'clock.
export const ARCS = {
  STRESS: {
    center_x: 240,
    center_y: 240,
    radius: 194,
    start_angle: -34,
    end_angle: 34,
    line_width: 9,
  },
  HYBRID_CHARGE: {
    center_x: 240,
    center_y: 240,
    radius: 194,
    start_angle: 214,
    end_angle: 146,
    line_width: 9,
  },
}

// Hybrid Charge progress: firmware-bound IMG_LEVEL (DATA_TYPE.BIO_CHARGE) with 21 pre-rendered
// arc frames per theme (0..100 % in 5 % steps). Must match HYBRID_BOX in generate_assets.py.
export const HYBRID_LEVEL = {
  x: 112,
  y: 382,
  w: 256,
  h: 64,
}

// Live GPU-lightweight compass bezel over static tactical dual-ring chapter scale:
//   - 4 tiny 20x20 theme-accent radial tick sprites at 45°/135°/225°/315°
//   - 4 upright cardinal sprites (N theme-tinted; E, S, W white, each with dark circular pill backing)
//   - FREQ_MODE_HIGH + direct-read 50 FPS (20ms) shortest-arc interpolation
export const COMPASS = {
  LABEL_RADIUS: 223.5,
  TICK_RADIUS: 223.5,
  TICK_SRC: 'themes/stealth/tick.png',
  TICK_SIZE: 20,
  TICK_CENTER: 10,
  TICK_OFFSETS: [45, 135, 225, 315],
  ANIM_INTERVAL_MS: 20,
  LERP_FACTOR: 0.55,
  SNAP_EPSILON_DEG: 0.15,
  REDRAW_EPSILON_DEG: 0.25,
  COAST_FRAMES: 20,
  CARDINALS: [
    { key: 'N', offsetDeg: 0, src: 'themes/stealth/n.png', w: 26, h: 26 },
    { key: 'E', offsetDeg: 90, src: 'compass/e.png', w: 24, h: 24 },
    { key: 'S', offsetDeg: 180, src: 'compass/s.png', w: 24, h: 24 },
    { key: 'W', offsetDeg: 270, src: 'compass/w.png', w: 24, h: 24 },
  ],
}

// Pre-rendered digit font arrays for firmware-bound TEXT_IMG widgets
function makeDigitArray(prefix) {
  return [
    `${prefix}/0.png`,
    `${prefix}/1.png`,
    `${prefix}/2.png`,
    `${prefix}/3.png`,
    `${prefix}/4.png`,
    `${prefix}/5.png`,
    `${prefix}/6.png`,
    `${prefix}/7.png`,
    `${prefix}/8.png`,
    `${prefix}/9.png`,
  ]
}

export const FONTS = {
  MD: {
    digits: makeDigitArray('digits_md'),
    minus: 'digits_md/minus.png',
    deg: 'digits_md/deg.png',
    dash: 'digits_md/dash.png',
  },
  SM: {
    digits: makeDigitArray('digits_sm'),
    minus: 'digits_sm/minus.png',
    deg: 'digits_sm/deg.png',
    colon: 'digits_sm/colon.png',
    dash: 'digits_sm/dash.png',
    dashTime: 'digits_sm/dash_time.png',
  },
  SM_HI: {
    digits: makeDigitArray('digits_sm_hi'),
    minus: 'digits_sm_hi/minus.png',
    deg: 'digits_sm_hi/deg.png',
    colon: 'digits_sm_hi/colon.png',
    dash: 'digits_sm_hi/dash.png',
    dashTime: 'digits_sm_hi/dash_time.png',
  },
  DIST: {
    digits: makeDigitArray('digits_dist'),
    dot: 'digits_dist/dot.png',
    km: 'digits_dist/km.png',
    mi: 'digits_dist/mi.png',
    dash: 'digits_dist/dash.png',
  },
}

export const ICONS = {
  THERMO: 'themes/stealth/icons/thermo.png',
  TEMP_MIN: 'icons/temp_min.png',
  TEMP_MAX: 'icons/temp_max.png',
  SUNRISE: 'themes/stealth/icons/sunrise.png',
  SUNSET: 'themes/stealth/icons/sunset.png',
  ALTITUDE: 'themes/stealth/icons/altitude.png',
  DISTANCE: 'themes/stealth/icons/distance.png',
  STEPS: 'themes/stealth/icons/steps.png',
  HEART: 'themes/stealth/icons/heart.png',
  BATTERY: 'themes/stealth/icons/battery.png',
  BATTERY_LOW: 'themes/stealth/icons/battery_low.png',
}

export const LAYOUT = {
  // 12 o'clock lubber pointer inside outer bezel
  LUBBER: { x: 229, y: 11, w: 22, h: 18 },

  // 4 curved accent corner brackets tucked cleanly outside the bends of the stepped HUD frame
  CORNER_TL: { x: 141, y: 158, w: 26, h: 24 },
  CORNER_TR: { x: 313, y: 158, w: 26, h: 24 },
  CORNER_BL: { x: 141, y: 298, w: 26, h: 24 },
  CORNER_BR: { x: 313, y: 298, w: 26, h: 24 },

  // Top Stress block (below the bold top arc)
  STRESS_LABEL: { x: 170, y: 60, w: 140, h: 18 },
  STRESS_VALUE: { x: 180, y: 77, w: 120, h: 34 },

  // Upper-Left Weather block (icons left, values right)
  TEMP_ICON: { x: 82, y: 111, w: 20, h: 24 },
  TEMP_CUR: { x: 106, y: 110, w: 86, h: 27 },
  TEMP_MIN_ICON: { x: 74, y: 143, w: 10, h: 14 },
  TEMP_MIN_VAL: { x: 86, y: 141, w: 34, h: 19 },
  TEMP_SLASH: { x: 114, y: 139, w: 12, h: 22 },
  TEMP_MAX_ICON: { x: 127, y: 143, w: 10, h: 14 },
  TEMP_MAX_VAL: { x: 139, y: 141, w: 46, h: 19 },

  // Upper-Right Sunrise / Sunset block (values inward left, icons outward right)
  SUNRISE_VAL: { x: 296, y: 115, w: 78, h: 19 },
  SUNRISE_ICON: { x: 378, y: 112, w: 24, h: 20 },
  SUNSET_VAL: { x: 296, y: 141, w: 78, h: 19 },
  SUNSET_ICON: { x: 378, y: 139, w: 24, h: 20 },

  // Central Stepped HUD Band: Date in upper notch, 96px chunky HH:MM + 44px centered SS, Altitude in lower notch
  DATE: { x: 164, y: 163, w: 152, h: 24 },
  CLOCK_Y: 192,
  CLOCK_GAP: 4,
  SEC_Y: 219,
  SEC_GAP: 12,
  ALTITUDE_ICON: { x: 184, y: 299, w: 24, h: 18 },
  ALTITUDE_VAL: { x: 212, y: 295, w: 108, h: 26 },

  // Lower-Left Distance & Steps block (icons outward left, values inward right)
  DIST_ICON: { x: 72, y: 322, w: 22, h: 22 },
  DIST_VAL: { x: 98, y: 323, w: 118, h: 21 },
  STEPS_ICON: { x: 82, y: 351, w: 20, h: 20 },
  STEPS_VAL: { x: 107, y: 348, w: 112, h: 26 },

  // Lower-Right Heart Rate & Battery block (values inward left, icons outward right)
  HR_VAL: { x: 274, y: 320, w: 110, h: 26 },
  HR_ICON: { x: 389, y: 323, w: 20, h: 20 },
  BATT_VAL: { x: 294, y: 348, w: 80, h: 26 },
  BATT_ICON: { x: 380, y: 353, w: 24, h: 16 },

  // Bottom Hybrid Charge block (above the bold bottom arc)
  HYBRID_VALUE: { x: 180, y: 369, w: 120, h: 30 },
  HYBRID_LABEL: { x: 150, y: 401, w: 180, h: 18 },
}

// Clickable hotzones (10 non-overlapping zones, generously sized for outdoor glove/finger taps)
export const HITBOXES = {
  STRESS: { x: 155, y: 34, w: 170, h: 76 },
  WEATHER: { x: 64, y: 106, w: 146, h: 64 },
  SUN: { x: 270, y: 106, w: 146, h: 64 },
  DATE: { x: 156, y: 158, w: 168, h: 30 },
  CLOCK: { x: 66, y: 190, w: 348, h: 102 },
  ALTITUDE: { x: 156, y: 294, w: 168, h: 28 },
  ACTIVITY: { x: 64, y: 314, w: 162, h: 62 },
  HEART_RATE: { x: 260, y: 314, w: 156, h: 30 },
  BATTERY: { x: 260, y: 344, w: 156, h: 30 },
  HYBRID_CHARGE: { x: 150, y: 368, w: 180, h: 78 },
}

export const LOCALE_DATES = {
  it: {
    days: ['LUN', 'MAR', 'MER', 'GIO', 'VEN', 'SAB', 'DOM'],
    months: ['GEN', 'FEB', 'MAR', 'APR', 'MAG', 'GIU', 'LUG', 'AGO', 'SET', 'OTT', 'NOV', 'DIC'],
  },
  en: {
    days: ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'],
    months: ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'],
  },
  es: {
    days: ['LUN', 'MAR', 'MIÉ', 'JUE', 'VIE', 'SÁB', 'DOM'],
    months: ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC'],
  },
  fr: {
    days: ['LUN', 'MAR', 'MER', 'JEU', 'VEN', 'SAM', 'DIM'],
    months: ['JAN', 'FÉV', 'MAR', 'AVR', 'MAI', 'JUN', 'JUL', 'AOÛ', 'SEP', 'OCT', 'NOV', 'DÉC'],
  },
  de: {
    days: ['MO', 'DI', 'MI', 'DO', 'FR', 'SA', 'SO'],
    months: ['JAN', 'FEB', 'MÄR', 'APR', 'MAI', 'JUN', 'JUL', 'AUG', 'SEP', 'OKT', 'NOV', 'DEZ'],
  },
}
