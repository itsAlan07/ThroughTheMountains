/**
 * Visual tokens, coordinates, and bitmap font maps for ThroughTheMountains v0.1.
 * Style: @isoipse_minimal_nero (1:1 matched to reference)
 * Target: Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED, designWidth: 480)
 */

export const SCREEN = {
  W: 480,
  H: 480,
  CX: 240,
  CY: 240,
}

export const COLORS = {
  BG: 0x050505,
  BG_AOD: 0x000000,
  ISOIPSE: 0x1d1f21,
  CARDINAL_RED: 0xdd3e3b,
  CARDINAL_AMBER: 0xd98a3e,
  ARC_TRACK: 0x303235,
  ARC_FILL: 0xcaccca,
  WHITE: 0xffffff,
  LABEL_GRAY: 0xa6aaae,
  AOD_DATE: 0x9a9a9a,
}

// Arc geometry — Zepp OS ARC_PROGRESS clock orientation:
// 0° = 12 o'clock, 90° = 3 o'clock, 180° = 6 o'clock, 270° = 9 o'clock.
export const ARCS = {
  STRESS: {
    center_x: 240,
    center_y: 240,
    radius: 192,
    start_angle: -34,
    end_angle: 34,
    line_width: 4,
  },
  HYBRID_CHARGE: {
    center_x: 240,
    center_y: 240,
    radius: 192,
    start_angle: 214,
    end_angle: 146,
    line_width: 4,
  },
}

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
  TEMP: {
    digits: makeDigitArray('digits_temp'),
    minus: 'digits_temp/minus.png',
    degC: 'digits_temp/deg_c.png',
    degF: 'digits_temp/deg_f.png',
    dash: 'digits_temp/dash.png',
  },
  MINMAX: {
    digits: makeDigitArray('digits_minmax'),
    minus: 'digits_minmax/minus.png',
    deg: 'digits_minmax/deg.png',
    dash: 'digits_minmax/dash.png',
  },
  SUN: {
    digits: makeDigitArray('digits_sun'),
    colon: 'digits_sun/colon.png',
    dashTime: 'digits_sun/dash_time.png',
  },
}

export const ICONS = {
  THERMO: 'icons/thermo.png',
  TEMP_MIN: 'icons/temp_min.png',
  TEMP_MAX: 'icons/temp_max.png',
  SUNRISE: 'icons/sunrise.png',
  SUNSET: 'icons/sunset.png',
  DISTANCE: 'icons/distance.png',
  STEPS: 'icons/steps.png',
  HEART: 'icons/heart.png',
  BATTERY: 'icons/battery.png',
  BATTERY_LOW: 'icons/battery_low.png',
}

export const LAYOUT = {
  // Stress numeric readout sits right beside the curved '[pulse+] STRESS' baked in bg.png
  STRESS_VALUE: { x: 268, y: 58, w: 48, h: 24 },

  // Upper-Left: Temperature + Min/Max
  TEMP_ICON: { x: 99, y: 100, w: 14, h: 18 },
  TEMP_CUR: { x: 118, y: 101, w: 72, h: 17 },
  TEMP_MIN_ICON: { x: 84, y: 132, w: 9, h: 9 },
  TEMP_MIN_VAL: { x: 95, y: 128, w: 28, h: 15 },
  TEMP_MAX_ICON: { x: 123, y: 132, w: 9, h: 9 },
  TEMP_MAX_VAL: { x: 134, y: 128, w: 34, h: 15 },

  // Upper-Right: Sunrise & Sunset (time RIGHT-aligned on left, amber icon on right)
  SUNRISE_VAL: { x: 276, y: 102, w: 66, h: 16 },
  SUNRISE_ICON: { x: 346, y: 101, w: 19, h: 16 },
  SUNSET_VAL: { x: 308, y: 129, w: 66, h: 16 },
  SUNSET_ICON: { x: 378, y: 128, w: 19, h: 16 },

  // Central Date (no calendar icon, no extra text) + Tall Condensed Clock HH:MM + SS
  DATE: { x: 110, y: 158, w: 260, h: 24 },
  CLOCK_CENTER_X: 238,
  CLOCK_Y: 203,
  CLOCK_GAP: 4,
  SEC_Y: 250,
  SEC_GAP: 12,

  // Lower-Left: Daily Distance & Steps (staggered inward along rim)
  DIST_ICON: { x: 86, y: 320, w: 16, h: 15 },
  DIST_VAL: { x: 106, y: 316, w: 114, h: 22 },
  STEPS_ICON: { x: 104, y: 347, w: 16, h: 14 },
  STEPS_VAL: { x: 125, y: 343, w: 100, h: 22 },

  // Lower-Right: Heart Rate & Battery (text RIGHT-aligned on left, icon on right)
  HR_VAL: { x: 271, y: 316, w: 100, h: 22 },
  HR_ICON: { x: 377, y: 321, w: 16, h: 14 },
  BATT_VAL: { x: 276, y: 343, w: 76, h: 22 },
  BATT_ICON: { x: 358, y: 347, w: 11, h: 16 },
}

// Clickable hotzones (non-overlapping, matched to exact element locations)
export const HITBOXES = {
  STRESS: { x: 145, y: 38, w: 190, h: 50 },
  WEATHER: { x: 74, y: 92, w: 120, h: 60 },
  SUN: { x: 280, y: 92, w: 130, h: 60 },
  DATE: { x: 140, y: 154, w: 200, h: 32 },
  CLOCK: { x: 110, y: 198, w: 295, h: 86 },
  ACTIVITY: { x: 76, y: 310, w: 148, h: 62 },
  HEART_RATE: { x: 276, y: 310, w: 124, h: 30 },
  BATTERY: { x: 276, y: 342, w: 104, h: 30 },
  HYBRID_CHARGE: { x: 135, y: 392, w: 210, h: 52 },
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
    months: ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SET', 'OCT', 'NOV', 'DIC'],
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
