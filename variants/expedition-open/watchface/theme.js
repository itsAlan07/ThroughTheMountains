/**
 * Visual tokens, coordinates, and bitmap font maps for Expedition Open (Variante C) v0.1.
 * Style: Open Matte Black Topographic + Segmented Arcs + Perimeter Compass Bezel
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
  ISOIPSE: 0x343434,
  ACCENT: 0xd93025, // Default Stealth Red (#D93025)
  WHITE: 0xffffff,
  LIGHT_GRAY: 0xd4d4d4,
  MID_GRAY: 0xa4a4a4,
  TRACK: 0x4c1714,
  AOD_DATE: 0x9e9e9e,
}

// Native Watchface Edit Mode (WATCHFACE_EDIT_GROUP) constants & 6 selectable color themes
export const THEME_EDIT = {
  EDIT_ID: 101,
  TYPE_BASE: 100001,
  BOX: { x: 110, y: 110, w: 260, h: 260 },
  TIPS: { x: 10, y: 268, width: 240, margin: 4 },
}

// 6 selectable color themes, with Stealth Red (#D93025) as default (#1).
export const THEMES = [
  { key: 'stealth',  name: 'Stealth Red',    titleSc: '隐秘红', titleTc: '隱秘紅', hex: 0xd93025, trackHex: 0x4c1714 },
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
    compassN: `${base}/n.png`,
    compassTick: `${base}/tick.png`,
    // Clock colon is crisp pure white in normal mode & dimmed hollow-matched gray in AOD
    colon: 'clock/colon.png',
    colonAod: 'clock_aod/colon.png',
    degMd: 'digits_md/deg.png',
    degSm: 'digits_sm/deg.png',
    secPrefix: `${base}/sec`,
    stressPrefix: `${base}/stress`,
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

// Top Stress segmented arc (21 pre-rendered frames 0..20.png per theme). Must match STRESS_BOX in generate_assets.py.
export const STRESS_LEVEL = {
  x: 114,
  y: 36,
  w: 252,
  h: 62,
}

// Bottom Hybrid Charge segmented arc: firmware-bound IMG_LEVEL (DATA_TYPE.BIO_CHARGE) with 21 pre-rendered
// frames per theme (0..100% in 5% steps). Must match HYBRID_BOX in generate_assets.py.
export const HYBRID_LEVEL = {
  x: 114,
  y: 382,
  w: 252,
  h: 62,
}

// Live GPU-lightweight compass bezel over static 6° perimeter scale:
//   - 8 tiny 20x20 theme-accent radial tick sprites at 30°/60°/120°/150°/210°/240°/300°/330°
//   - 4 upright cardinal sprites (N theme-tinted; E, S, W white, each with dark circular pill backing)
//   - FREQ_MODE_HIGH + direct-read 50 FPS (20ms) shortest-arc interpolation
export const COMPASS = {
  LABEL_RADIUS: 222.5,
  TICK_RADIUS: 222.5,
  TICK_SRC: 'themes/stealth/tick.png',
  TICK_SIZE: 20,
  TICK_CENTER: 10,
  TICK_OFFSETS: [30, 60, 120, 150, 210, 240, 300, 330],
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

export const LABELS = {
  STRESS: 'labels/stress.png',
  HYBRID_CHARGE: 'labels/hybrid_charge.png',
}

export const LAYOUT = {
  // Top Stress block (below the segmented top arc)
  STRESS_LABEL_IMG: { x: 180, y: 56, w: 120, h: 24 },
  STRESS_VALUE: { x: 180, y: 78, w: 120, h: 32 },

  // Upper-Left Weather block (thermometer left, temp right; min/max row below)
  TEMP_ICON: { x: 84, y: 124, w: 20, h: 24 },
  TEMP_CUR: { x: 108, y: 122, w: 90, h: 28 },
  TEMP_MIN_ICON: { x: 76, y: 157, w: 10, h: 14 },
  TEMP_MIN_VAL: { x: 88, y: 155, w: 34, h: 19 },
  TEMP_SLASH: { x: 117, y: 153, w: 12, h: 22 },
  TEMP_MAX_ICON: { x: 130, y: 157, w: 10, h: 14 },
  TEMP_MAX_VAL: { x: 142, y: 155, w: 46, h: 19 },

  // Upper-Right Sunrise / Sunset block (values left, icons right)
  SUNRISE_VAL: { x: 298, y: 127, w: 78, h: 19 },
  SUNRISE_ICON: { x: 378, y: 124, w: 24, h: 20 },
  SUNSET_VAL: { x: 298, y: 153, w: 78, h: 19 },
  SUNSET_ICON: { x: 378, y: 151, w: 24, h: 20 },

  // Central Open Band: Date with flanking accent dots, bold 98px HH:MM + 42px SS
  DATE: { x: 170, y: 169, w: 140, h: 24 },
  DATE_DOT_L: { cx: 174, cy: 181, r: 3 },
  DATE_DOT_R: { cx: 306, cy: 181, r: 3 },
  CLOCK_Y: 196,
  CLOCK_GAP: 4,
  SEC_Y: 224,
  SEC_GAP: 10,

  // Lower-Center Altitude block: single prominent mountain icon centered ABOVE value
  ALTITUDE_ICON: { x: 219, y: 299, w: 42, h: 24 },
  ALTITUDE_VAL: { x: 172, y: 325, w: 136, h: 26 },

  // Lower-Left Distance & Steps block (icons left, values right)
  DIST_ICON: { x: 70, y: 309, w: 22, h: 22 },
  DIST_VAL: { x: 96, y: 310, w: 110, h: 21 },
  STEPS_ICON: { x: 80, y: 338, w: 20, h: 20 },
  STEPS_VAL: { x: 105, y: 335, w: 106, h: 26 },

  // Lower-Right Heart Rate & Battery block (values left, icons right)
  HR_VAL: { x: 280, y: 307, w: 102, h: 26 },
  HR_ICON: { x: 388, y: 310, w: 20, h: 20 },
  BATT_VAL: { x: 296, y: 335, w: 76, h: 26 },
  BATT_ICON: { x: 378, y: 340, w: 24, h: 16 },

  // Bottom Hybrid Charge block (value above curved label, framed by segmented bottom arc)
  HYBRID_VALUE: { x: 180, y: 368, w: 120, h: 28 },
  HYBRID_LABEL_IMG: { x: 150, y: 394, w: 180, h: 30 },
}

// Clickable hotzones (10 non-overlapping zones, generously sized for outdoor glove/finger taps)
export const HITBOXES = {
  STRESS: { x: 155, y: 34, w: 170, h: 78 },
  WEATHER: { x: 64, y: 114, w: 146, h: 66 },
  SUN: { x: 270, y: 114, w: 146, h: 66 },
  DATE: { x: 156, y: 164, w: 168, h: 30 },
  CLOCK: { x: 66, y: 195, w: 348, h: 100 },
  ALTITUDE: { x: 184, y: 296, w: 112, h: 58 },
  ACTIVITY: { x: 64, y: 304, w: 120, h: 62 },
  HEART_RATE: { x: 296, y: 304, w: 120, h: 30 },
  BATTERY: { x: 296, y: 334, w: 120, h: 32 },
  HYBRID_CHARGE: { x: 150, y: 366, w: 180, h: 80 },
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
