/**
 * ThroughTheMountains v0.1 — Zepp OS Watchface Entry Point
 * Target : Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED, API_LEVEL 4.2 / Zepp OS 5.0)
 * Style  : @isoipse_minimal_nero (1:1 matched to reference)
 */

import {
  createWidget,
  W,
  ALIGN,
  TEXT_STYLE,
  DATA_TYPE,
  SHOW_LEVEL,
} from './zos-compat'
import { ARCS, COLORS, FONTS, ICONS, LAYOUT, SCREEN } from './theme'
import { createSensorController } from './sensors'
import { registerTouchActions } from './actions'

function buildNormalLayer() {
  const refs = {
    clockNormal: [],
    secNormal: [],
  }

  // 1. Pre-rendered @isoipse_minimal_nero background (isoipse, 120-tick bezel, W/E, curved STRESS & HYBRID CHARGE)
  createWidget(W.IMG, {
    x: 0,
    y: 0,
    w: SCREEN.W,
    h: SCREEN.H,
    src: 'bg.png',
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 2. Top Arc — Stress (Track + Live Silver-White Progress Arc + Numeric Readout beside curved STRESS)
  createWidget(W.ARC_PROGRESS, {
    ...ARCS.STRESS,
    color: COLORS.ARC_TRACK,
    level: 100,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.stressArc = createWidget(W.ARC_PROGRESS, {
    ...ARCS.STRESS,
    color: COLORS.ARC_FILL,
    level: 0,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.stressText = createWidget(W.TEXT, {
    ...LAYOUT.STRESS_VALUE,
    text: '--',
    text_size: 17,
    color: COLORS.WHITE,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 3. Upper-Left Block — Current Temperature (°C/°F) + Daily Min / Max (▼ min° ▲ max°)
  createWidget(W.IMG, {
    ...LAYOUT.TEMP_ICON,
    src: ICONS.THERMO,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_CUR,
    type: DATA_TYPE.WEATHER_CURRENT,
    font_array: FONTS.TEMP.digits,
    negative_image: FONTS.TEMP.minus,
    unit_sc: FONTS.TEMP.degC,
    unit_tc: FONTS.TEMP.degC,
    unit_en: FONTS.TEMP.degC,
    imperial_unit_sc: FONTS.TEMP.degF,
    imperial_unit_tc: FONTS.TEMP.degF,
    imperial_unit_en: FONTS.TEMP.degF,
    invalid_image: FONTS.TEMP.dash,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.TEMP_MIN_ICON,
    src: ICONS.TEMP_MIN,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_MIN_VAL,
    type: DATA_TYPE.WEATHER_LOW,
    font_array: FONTS.MINMAX.digits,
    negative_image: FONTS.MINMAX.minus,
    unit_sc: FONTS.MINMAX.deg,
    unit_tc: FONTS.MINMAX.deg,
    unit_en: FONTS.MINMAX.deg,
    imperial_unit_sc: FONTS.MINMAX.deg,
    imperial_unit_tc: FONTS.MINMAX.deg,
    imperial_unit_en: FONTS.MINMAX.deg,
    invalid_image: FONTS.MINMAX.dash,
    h_space: 0,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.TEMP_MAX_ICON,
    src: ICONS.TEMP_MAX,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_MAX_VAL,
    type: DATA_TYPE.WEATHER_HIGH,
    font_array: FONTS.MINMAX.digits,
    negative_image: FONTS.MINMAX.minus,
    unit_sc: FONTS.MINMAX.deg,
    unit_tc: FONTS.MINMAX.deg,
    unit_en: FONTS.MINMAX.deg,
    imperial_unit_sc: FONTS.MINMAX.deg,
    imperial_unit_tc: FONTS.MINMAX.deg,
    imperial_unit_en: FONTS.MINMAX.deg,
    invalid_image: FONTS.MINMAX.dash,
    h_space: 0,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 4. Upper-Right Block — Sunrise & Sunset (time RIGHT-aligned on left, amber icon on right)
  createWidget(W.TEXT_IMG, {
    ...LAYOUT.SUNRISE_VAL,
    type: DATA_TYPE.SUN_RISE,
    font_array: FONTS.SUN.digits,
    dot_image: FONTS.SUN.colon,
    invalid_image: FONTS.SUN.dashTime,
    h_space: 0,
    align_h: ALIGN.RIGHT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.SUNRISE_ICON,
    src: ICONS.SUNRISE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.SUNSET_VAL,
    type: DATA_TYPE.SUN_SET,
    font_array: FONTS.SUN.digits,
    dot_image: FONTS.SUN.colon,
    invalid_image: FONTS.SUN.dashTime,
    h_space: 0,
    align_h: ALIGN.RIGHT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.SUNSET_ICON,
    src: ICONS.SUNSET,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 5. Central Band — Spaced Crisp White Date above Tall Condensed HH:MM + White SS
  refs.dateNormal = createWidget(W.TEXT, {
    ...LAYOUT.DATE,
    text: '-- ---',
    text_size: 18,
    char_space: 2,
    color: COLORS.WHITE,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  for (let i = 0; i < 5; i++) {
    refs.clockNormal.push(
      createWidget(W.IMG, {
        x: 0,
        y: LAYOUT.CLOCK_Y,
        w: 58,
        h: 74,
        src: i === 2 ? 'clock/colon.png' : 'clock/0.png',
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    )
  }

  for (let i = 0; i < 2; i++) {
    refs.secNormal.push(
      createWidget(W.IMG, {
        x: 358 + i * 20,
        y: LAYOUT.SEC_Y,
        w: 20,
        h: 27,
        src: 'clock/sec/0.png',
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    )
  }

  // 6. Lower-Left Block — Daily Distance (KM/MI) & Daily Steps
  createWidget(W.IMG, {
    ...LAYOUT.DIST_ICON,
    src: ICONS.DISTANCE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.distanceText = createWidget(W.TEXT, {
    ...LAYOUT.DIST_VAL,
    text: '-- KM',
    text_size: 16,
    color: COLORS.WHITE,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.STEPS_ICON,
    src: ICONS.STEPS,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.stepsText = createWidget(W.TEXT, {
    ...LAYOUT.STEPS_VAL,
    text: '--',
    text_size: 16,
    color: COLORS.WHITE,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 7. Lower-Right Block — Current Heart Rate (BPM + crimson heart) & Battery (% + vertical battery)
  refs.hrText = createWidget(W.TEXT, {
    ...LAYOUT.HR_VAL,
    text: '-- BPM',
    text_size: 16,
    color: COLORS.WHITE,
    align_h: ALIGN.RIGHT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.HR_ICON,
    src: ICONS.HEART,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.batteryText = createWidget(W.TEXT, {
    ...LAYOUT.BATT_VAL,
    text: '--%',
    text_size: 16,
    color: COLORS.WHITE,
    align_h: ALIGN.RIGHT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.batteryIcon = createWidget(W.IMG, {
    ...LAYOUT.BATT_ICON,
    src: ICONS.BATTERY,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 8. Bottom Arc — Hybrid Charge (curved '[icon] HYBRID CHARGE' baked in bg.png + live firmware-bound progress arc)
  const hybridChargeType =
    DATA_TYPE.BIO_CHARGE !== undefined ? DATA_TYPE.BIO_CHARGE : DATA_TYPE.READINESS

  createWidget(W.ARC_PROGRESS, {
    ...ARCS.HYBRID_CHARGE,
    color: COLORS.ARC_TRACK,
    level: 100,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.ARC_PROGRESS, {
    ...ARCS.HYBRID_CHARGE,
    color: COLORS.ARC_FILL,
    type: hybridChargeType,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  return refs
}

function buildAodLayer(refs) {
  // Essential low-power AOD: pure black AMOLED canvas, spaced date + closed hollow HH:MM (< 3% OPR).
  refs.dateAod = createWidget(W.TEXT, {
    ...LAYOUT.DATE,
    text: '-- ---',
    text_size: 18,
    char_space: 2,
    color: COLORS.AOD_DATE,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_AOD,
  })

  refs.clockAod = []
  for (let i = 0; i < 5; i++) {
    refs.clockAod.push(
      createWidget(W.IMG, {
        x: 0,
        y: LAYOUT.CLOCK_Y,
        w: 58,
        h: 74,
        src: i === 2 ? 'clock_aod/colon.png' : 'clock_aod/0.png',
        show_level: SHOW_LEVEL.ONLY_AOD,
      })
    )
  }
}

WatchFace({
  onInit() {
    this.sensorController = null
  },

  build() {
    const refs = buildNormalLayer()
    buildAodLayer(refs)
    registerTouchActions()

    this.sensorController = createSensorController(refs)
    this.sensorController.init()

    createWidget(W.WIDGET_DELEGATE, {
      resume_call: () => {
        if (this.sensorController) this.sensorController.onResume()
      },
      pause_call: () => {
        if (this.sensorController) this.sensorController.onPause()
      },
    })
  },

  onDestroy() {
    if (this.sensorController) {
      this.sensorController.destroy()
      this.sensorController = null
    }
  },
})
