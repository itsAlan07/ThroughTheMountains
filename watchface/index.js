/**
 * ThroughTheMountains v0.1 — Zepp OS Watchface Entry Point
 * Target : Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED, API_LEVEL 4.2 / Zepp OS 5.0)
 * Style  : @isoipse_minimal_nero
 */

import {
  createWidget,
  W,
  ALIGN,
  TEXT_STYLE,
  DATA_TYPE,
  SHOW_LEVEL,
} from './zos-compat'
import { ARCS, COLORS, COMPASS, FONTS, HYBRID_LEVEL, ICONS, LAYOUT, SCREEN } from './theme'
import { createSensorController } from './sensors'
import { registerTouchActions } from './actions'

function buildNormalLayer() {
  const refs = {
    clockNormal: [],
    secNormal: [],
  }

  // 1. Pre-rendered matte black (#050505) + topographic isoipse (#1E2022) + technical bezel
  createWidget(W.IMG, {
    x: 0,
    y: 0,
    w: SCREEN.W,
    h: SCREEN.H,
    src: 'bg.png',
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 1b. Live ultra-minimal, GPU-lightweight compass bezel:
  //     - 4 tiny 20x20 radial tick sprites at 45°/135°/225°/315° (replaces heavy 480x480 full-screen blit)
  //     - 4 separate upright cardinal sprites (N, E, S, W) that orbit along the pure black
  //       perimeter band while always staying vertical (never tilted or upside down).
  refs.compassTicks = COMPASS.TICK_OFFSETS.map((offsetDeg) => {
    const rad = ((offsetDeg - 90) * Math.PI) / 180
    const x = Math.round(SCREEN.CX + Math.cos(rad) * COMPASS.TICK_RADIUS - COMPASS.TICK_CENTER)
    const y = Math.round(SCREEN.CY + Math.sin(rad) * COMPASS.TICK_RADIUS - COMPASS.TICK_CENTER)
    return {
      offsetDeg,
      lastX: x,
      lastY: y,
      lastAngle: offsetDeg,
      widget: createWidget(W.IMG, {
        x,
        y,
        w: COMPASS.TICK_SIZE,
        h: COMPASS.TICK_SIZE,
        pos_x: 0,
        pos_y: 0,
        center_x: COMPASS.TICK_CENTER,
        center_y: COMPASS.TICK_CENTER,
        angle: offsetDeg,
        src: COMPASS.TICK_SRC,
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      }),
    }
  })

  refs.compassCardinals = COMPASS.CARDINALS.map((c) => {
    const rad = ((c.offsetDeg - 90) * Math.PI) / 180
    const x = Math.round(SCREEN.CX + Math.cos(rad) * COMPASS.LABEL_RADIUS - c.w / 2)
    const y = Math.round(SCREEN.CY + Math.sin(rad) * COMPASS.LABEL_RADIUS - c.h / 2)
    return {
      spec: c,
      lastX: x,
      lastY: y,
      widget: createWidget(W.IMG, {
        x,
        y,
        w: c.w,
        h: c.h,
        src: c.src,
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      }),
    }
  })

  // 2. Top Arc — Stress (Track + Live Progress Arc + Label + Value)
  createWidget(W.ARC_PROGRESS, {
    ...ARCS.STRESS,
    color: COLORS.TRACK,
    level: 100,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.stressArc = createWidget(W.ARC_PROGRESS, {
    ...ARCS.STRESS,
    color: COLORS.ACCENT,
    level: 0,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT, {
    ...LAYOUT.STRESS_LABEL,
    text: 'STRESS',
    text_size: 13,
    color: COLORS.MID_GRAY,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.stressText = createWidget(W.TEXT, {
    ...LAYOUT.STRESS_VALUE,
    text: '--',
    text_size: 22,
    color: COLORS.WHITE,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 3. Upper-Left Block — Current Temperature + Daily Min / Max (firmware-native Weather data_type)
  createWidget(W.IMG, {
    ...LAYOUT.TEMP_ICON,
    src: ICONS.THERMO,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_CUR,
    type: DATA_TYPE.WEATHER_CURRENT,
    font_array: FONTS.MD.digits,
    negative_image: FONTS.MD.minus,
    unit_sc: FONTS.MD.deg,
    unit_tc: FONTS.MD.deg,
    unit_en: FONTS.MD.deg,
    imperial_unit_sc: FONTS.MD.deg,
    imperial_unit_tc: FONTS.MD.deg,
    imperial_unit_en: FONTS.MD.deg,
    invalid_image: FONTS.MD.dash,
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
    font_array: FONTS.SM.digits,
    negative_image: FONTS.SM.minus,
    unit_sc: FONTS.SM.deg,
    unit_tc: FONTS.SM.deg,
    unit_en: FONTS.SM.deg,
    imperial_unit_sc: FONTS.SM.deg,
    imperial_unit_tc: FONTS.SM.deg,
    imperial_unit_en: FONTS.SM.deg,
    invalid_image: FONTS.SM.dash,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT, {
    ...LAYOUT.TEMP_SLASH,
    text: '/',
    text_size: 16,
    color: COLORS.MID_GRAY,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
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
    font_array: FONTS.SM_HI.digits,
    negative_image: FONTS.SM_HI.minus,
    unit_sc: FONTS.SM_HI.deg,
    unit_tc: FONTS.SM_HI.deg,
    unit_en: FONTS.SM_HI.deg,
    imperial_unit_sc: FONTS.SM_HI.deg,
    imperial_unit_tc: FONTS.SM_HI.deg,
    imperial_unit_en: FONTS.SM_HI.deg,
    invalid_image: FONTS.SM_HI.dash,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 4. Upper-Right Block — Sunrise & Sunset (icons + firmware-native HH:MM times)
  createWidget(W.IMG, {
    ...LAYOUT.SUNRISE_ICON,
    src: ICONS.SUNRISE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.SUNRISE_VAL,
    type: DATA_TYPE.SUN_RISE,
    font_array: FONTS.SM_HI.digits,
    dot_image: FONTS.SM_HI.colon,
    invalid_image: FONTS.SM_HI.dashTime,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.IMG, {
    ...LAYOUT.SUNSET_ICON,
    src: ICONS.SUNSET,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.SUNSET_VAL,
    type: DATA_TYPE.SUN_SET,
    font_array: FONTS.SM.digits,
    dot_image: FONTS.SM.colon,
    invalid_image: FONTS.SM.dashTime,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 5. Central Band — Date on upper interrupted divider, 106px HH:MM + 36px SS, Altitude on lower divider
  refs.dateNormal = createWidget(W.TEXT, {
    ...LAYOUT.DATE,
    text: '-- ---',
    text_size: 18,
    color: COLORS.LIGHT_GRAY,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 5 optically kerned sprite slots: [H1, H2, ':', M1, M2] (106px tall)
  for (let i = 0; i < 5; i++) {
    refs.clockNormal.push(
      createWidget(W.IMG, {
        x: 0,
        y: LAYOUT.CLOCK_Y,
        w: 72,
        h: 106,
        src: i === 2 ? 'clock/colon.png' : 'clock/0.png',
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    )
  }

  // 2 smaller seconds sprite slots: [S1, S2] (36px tall)
  for (let i = 0; i < 2; i++) {
    refs.secNormal.push(
      createWidget(W.IMG, {
        x: 344 + i * 22,
        y: LAYOUT.SEC_Y,
        w: 22,
        h: 36,
        src: 'clock/sec/0.png',
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    )
  }

  // 5b. Altitude (Barometer sensor) mirrored symmetrically on the lower interrupted divider (y = 308)
  createWidget(W.IMG, {
    ...LAYOUT.ALTITUDE_ICON,
    src: ICONS.ALTITUDE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.altitudeText = createWidget(W.TEXT, {
    ...LAYOUT.ALTITUDE_VAL,
    text: '-- m',
    text_size: 18,
    color: COLORS.WHITE,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 6. Lower-Left Block — Daily Distance (firmware-native DATA_TYPE.DISTANCE) & Daily Steps
  createWidget(W.IMG, {
    ...LAYOUT.DIST_ICON,
    src: ICONS.DISTANCE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.DIST_VAL,
    type: DATA_TYPE.DISTANCE,
    font_array: FONTS.DIST.digits,
    dot_image: FONTS.DIST.dot,
    unit_sc: FONTS.DIST.km,
    unit_tc: FONTS.DIST.km,
    unit_en: FONTS.DIST.km,
    imperial_unit_sc: FONTS.DIST.mi,
    imperial_unit_tc: FONTS.DIST.mi,
    imperial_unit_en: FONTS.DIST.mi,
    invalid_image: FONTS.DIST.dash,
    h_space: 1,
    align_h: ALIGN.LEFT,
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
    text_size: 20,
    color: COLORS.LIGHT_GRAY,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 7. Lower-Right Block — Current Heart Rate & Battery Level
  createWidget(W.IMG, {
    ...LAYOUT.HR_ICON,
    src: ICONS.HEART,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.hrText = createWidget(W.TEXT, {
    ...LAYOUT.HR_VAL,
    text: '-- bpm',
    text_size: 20,
    color: COLORS.WHITE,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.batteryIcon = createWidget(W.IMG, {
    ...LAYOUT.BATT_ICON,
    src: ICONS.BATTERY,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  refs.batteryText = createWidget(W.TEXT, {
    ...LAYOUT.BATT_VAL,
    text: '--%',
    text_size: 20,
    color: COLORS.LIGHT_GRAY,
    align_h: ALIGN.LEFT,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 8. Bottom Arc — Hybrid Charge (firmware-native BIO_CHARGE on API 4.2, fallback READINESS).
  // ARC_PROGRESS does not support data binding for BIO_CHARGE on the real T-Rex 3 Pro (it stayed
  // empty), so the progress uses a firmware-bound IMG_LEVEL with 21 pre-rendered arc frames.
  const hybridChargeType =
    DATA_TYPE.BIO_CHARGE !== undefined ? DATA_TYPE.BIO_CHARGE : DATA_TYPE.READINESS

  createWidget(W.ARC_PROGRESS, {
    ...ARCS.HYBRID_CHARGE,
    color: COLORS.TRACK,
    level: 100,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  if (hybridChargeType !== undefined) {
    createWidget(W.IMG_LEVEL, {
      x: HYBRID_LEVEL.x,
      y: HYBRID_LEVEL.y,
      w: HYBRID_LEVEL.w,
      h: HYBRID_LEVEL.h,
      image_array: HYBRID_LEVEL.images,
      image_length: HYBRID_LEVEL.images.length,
      type: hybridChargeType,
      show_level: SHOW_LEVEL.ONLY_NORMAL,
    })

    createWidget(W.TEXT_IMG, {
      ...LAYOUT.HYBRID_VALUE,
      type: hybridChargeType,
      font_array: FONTS.MD.digits,
      invalid_image: FONTS.MD.dash,
      h_space: 1,
      align_h: ALIGN.CENTER_H,
      show_level: SHOW_LEVEL.ONLY_NORMAL,
    })
  } else {
    // Firmware without a Hybrid Charge data source: graceful placeholder instead of an empty slot
    createWidget(W.TEXT, {
      ...LAYOUT.HYBRID_VALUE,
      text: '--',
      text_size: 22,
      color: COLORS.WHITE,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      text_style: TEXT_STYLE.NONE,
      show_level: SHOW_LEVEL.ONLY_NORMAL,
    })
  }

  createWidget(W.TEXT, {
    ...LAYOUT.HYBRID_LABEL,
    text: 'HYBRID CHARGE',
    text_size: 12,
    color: COLORS.MID_GRAY,
    align_h: ALIGN.CENTER_H,
    align_v: ALIGN.CENTER_V,
    text_style: TEXT_STYLE.NONE,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  return refs
}

function buildAodLayer(refs) {
  // Essential low-power AOD: pure black AMOLED canvas (no bg), date + hollow HH:MM (< 4% OPR).
  refs.dateAod = createWidget(W.TEXT, {
    ...LAYOUT.DATE,
    text: '-- ---',
    text_size: 18,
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
        w: 72,
        h: 106,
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

    // Lifecycle delegate pauses live second timer & live HR when screen sleeps or user navigates away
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
