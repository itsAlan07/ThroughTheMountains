/**
 * Visual tokens, coordinates, and bitmap font maps for ThroughTheMountains v0.1.
 * Style: @isoipse_minimal_nero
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
  ISOIPSE: 0x1e2022,
  ACCENT: 0xe05a2b, // Default Magma Orange
  WHITE: 0xffffff,
  LIGHT_GRAY: 0xd4d4d4,
  MID_GRAY: 0x8e8e8e,
  TRACK: 0x242424,
  AOD_DATE: 0x9a9a9a,
}

// Native Watchface Edit Mode (WATCHFACE_EDIT_GROUP) constants & 6 selectable color themes
export const THEME_EDIT = {
  EDIT_ID: 101,
  TYPE_BASE: 100001,
  BOX: { x: 110, y: 110, w: 260, h: 260 },
  TIPS: { x: 10, y: 268, width: 240, margin: 4 },
}

export const THEMES = [
  { key: 'magma',    name: 'Magma Orange',   titleSc: '岩浆橙', titleTc: '岩漿橙', hex: 0xe05a2b },
  { key: 'tactical', name: 'Tactical Green', titleSc: '战术绿', titleTc: '戰術綠', hex: 0x7aa84f },
  { key: 'arctic',   name: 'Arctic Cyan',    titleSc: '极地青', titleTc: '極地青', hex: 0x00b8d4 },
  { key: 'solar',    name: 'Solar Amber',    titleSc: '日光琥珀', titleTc: '日光琥珀', hex: 0xf5a623 },
  { key: 'stealth',  name: 'Stealth Red',    titleSc: '隐秘红', titleTc: '隱秘紅', hex: 0xd93025 },
  { key: 'ice',      name: 'Ice White',      titleSc: '冰霜白', titleTc: '冰霜白', hex: 0xcccccc },
]

export function resolveThemeByTypeId(typeId) {
  if (typeof typeId === 'number' && Number.isFinite(typeId)) {
    const idx = typeId - THEME_EDIT.TYPE_BASE
    if (idx >= 0 && idx < THEMES.length) return THEMES[idx]
  }
  return THEMES[0]
}

export function getThemeAssets(theme) {
  const k = (theme && theme.key) || 'magma'
  const base = `themes/${k}`
  return {
    lubber: `${base}/lubber.png`,
    compassN: `${base}/n.png`,
    colon: `${base}/colon.png`,
    colonAod: `${base}/colon_aod.png`,
    degMd: `${base}/deg_md.png`,
    degSm: `${base}/deg_sm.png`,
    secPrefix: `${base}/sec`,
    hybridImages: Array.from({ length: 21 }, (_v, i) => `${base}/hybrid/${i}.png`),
    icons: {
      THERMO: `${base}/icons/thermo.png`,
      TEMP_MAX: `${base}/icons/temp_max.png`,
      SUNRISE: `${base}/icons/sunrise.png`,
      ALTITUDE: `${base}/icons/altitude.png`,
      DISTANCE: `${base}/icons/distance.png`,
      HEART: `${base}/icons/heart.png`,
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
    radius: 201,
    start_angle: -38,
    end_angle: 38,
    line_width: 6,
  },
  HYBRID_CHARGE: {
    center_x: 240,
    center_y: 240,
    radius: 201,
    start_angle: 218,
    end_angle: 142,
    line_width: 6,
  },
}

// Hybrid Charge progress: firmware-bound IMG_LEVEL (DATA_TYPE.BIO_CHARGE) with 21 pre-rendered
// arc frames per theme (0..100 % in 5 % steps). Must match HYBRID_BOX in generate_assets.py.
export const HYBRID_LEVEL = {
  x: 100,
  y: 386,
  w: 280,
  h: 64,
}

// Live ultra-minimal, GPU-lightweight compass bezel:
//   - 4 tiny 20x20 radial tick sprites at 45°/135°/225°/315° (68x less GPU fillrate than a 480x480 ring)
//   - 4 upright cardinal sprites (N tinted per theme; E, S, W white) orbiting at LABEL_RADIUS
//   - FREQ_MODE_HIGH + direct-read 50 FPS (20ms) shortest-arc interpolation for snappy fluid motion
export const COMPASS = {
  LABEL_RADIUS: 225.5,
  TICK_RADIUS: 226.5,
  TICK_SRC: 'compass/tick.png',
  TICK_SIZE: 20,
  TICK_CENTER: 10,
  TICK_OFFSETS: [45, 135, 225, 315],
  ANIM_INTERVAL_MS: 20,
  LERP_FACTOR: 0.55,
  SNAP_EPSILON_DEG: 0.15,
  REDRAW_EPSILON_DEG: 0.25,
  COAST_FRAMES: 20,
  CARDINALS: [
    { key: 'N', offsetDeg: 0, src: 'themes/magma/n.png', w: 24, h: 24 },
    { key: 'E', offsetDeg: 90, src: 'compass/e.png', w: 20, h: 20 },
    { key: 'S', offsetDeg: 180, src: 'compass/s.png', w: 20, h: 20 },
    { key: 'W', offsetDeg: 270, src: 'compass/w.png', w: 20, h: 20 },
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
  THERMO: 'icons/thermo.png',
  TEMP_MIN: 'icons/temp_min.png',
  TEMP_MAX: 'icons/temp_max.png',
  SUNRISE: 'icons/sunrise.png',
  SUNSET: 'icons/sunset.png',
  ALTITUDE: 'icons/altitude.png',
  DISTANCE: 'icons/distance.png',
  STEPS: 'icons/steps.png',
  HEART: 'icons/heart.png',
  BATTERY: 'icons/battery.png',
  BATTERY_LOW: 'icons/battery_low.png',
}

export const LAYOUT = {
  STRESS_LABEL: { x: 170, y: 46, w: 140, h: 18 },
  STRESS_VALUE: { x: 180, y: 63, w: 120, h: 28 },

  TEMP_ICON: { x: 78, y: 111, w: 18, h: 18 },
  TEMP_CUR: { x: 102, y: 107, w: 96, h: 26 },
  TEMP_MIN_ICON: { x: 78, y: 142, w: 10, h: 14 },
  TEMP_MIN_VAL: { x: 91, y: 139, w: 40, h: 19 },
  TEMP_SLASH: { x: 129, y: 137, w: 12, h: 22 },
  TEMP_MAX_ICON: { x: 141, y: 142, w: 10, h: 14 },
  TEMP_MAX_VAL: { x: 154, y: 139, w: 46, h: 19 },

  SUNRISE_ICON: { x: 284, y: 111, w: 20, h: 18 },
  SUNRISE_VAL: { x: 310, y: 110, w: 94, h: 19 },
  SUNSET_ICON: { x: 284, y: 140, w: 20, h: 18 },
  SUNSET_VAL: { x: 310, y: 139, w: 94, h: 19 },

  // Date centered on interrupted upper divider (y = 172); Altitude mirrored on lower divider (y = 308)
  DATE: { x: 164, y: 160, w: 152, h: 24 },
  CLOCK_Y: 188,
  CLOCK_GAP: 4,
  SEC_Y: 250,
  SEC_GAP: 9,
  ALTITUDE_ICON: { x: 190, y: 300, w: 18, h: 16 },
  ALTITUDE_VAL: { x: 213, y: 296, w: 102, h: 24 },

  DIST_ICON: { x: 76, y: 326, w: 18, h: 18 },
  DIST_VAL: { x: 100, y: 325, w: 126, h: 20 },
  STEPS_ICON: { x: 76, y: 355, w: 18, h: 18 },
  STEPS_VAL: { x: 100, y: 351, w: 126, h: 26 },

  HR_ICON: { x: 284, y: 326, w: 18, h: 18 },
  HR_VAL: { x: 308, y: 322, w: 110, h: 26 },
  BATT_ICON: { x: 284, y: 355, w: 18, h: 18 },
  BATT_VAL: { x: 308, y: 351, w: 100, h: 26 },

  HYBRID_VALUE: { x: 180, y: 385, w: 120, h: 26 },
  HYBRID_LABEL: { x: 150, y: 413, w: 180, h: 18 },
}

// Clickable hotzones (10 non-overlapping zones, generously sized for outdoor glove/finger taps)
export const HITBOXES = {
  STRESS: { x: 155, y: 24, w: 170, h: 68 },
  WEATHER: { x: 64, y: 98, w: 150, h: 60 },
  SUN: { x: 268, y: 98, w: 148, h: 60 },
  DATE: { x: 156, y: 158, w: 168, h: 28 },
  CLOCK: { x: 72, y: 187, w: 336, h: 108 },
  ALTITUDE: { x: 156, y: 296, w: 168, h: 24 },
  ACTIVITY: { x: 64, y: 321, w: 162, h: 62 },
  HEART_RATE: { x: 268, y: 321, w: 148, h: 29 },
  BATTERY: { x: 268, y: 351, w: 148, h: 32 },
  HYBRID_CHARGE: { x: 150, y: 384, w: 180, h: 74 },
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
