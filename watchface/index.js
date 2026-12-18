/**
 * ThroughTheMountains v0.1 — Zepp OS Watchface Entry Point
 * Target : Amazfit T-Rex 3 Pro 48mm (480x480 circular AMOLED, API_LEVEL 4.2 / Zepp OS 5.0)
 * Style  : @isoipse_minimal_nero with 6 native on-watch selectable color themes
 */

import {
  createWidget,
  W,
  PROP,
  ALIGN,
  TEXT_STYLE,
  DATA_TYPE,
  SHOW_LEVEL,
} from './zos-compat'
import {
  ARCS,
  COLORS,
  COMPASS,
  FONTS,
  HYBRID_LEVEL,
  ICONS,
  LAYOUT,
  SCREEN,
  THEMES,
  THEME_EDIT,
  resolveThemeByTypeId,
  getThemeAssets,
} from './theme'
import { createSensorController } from './sensors'
import { registerTouchActions } from './actions'

/**
 * Native Zepp OS Watchface Edit Mode (long-press watchface -> Customize).
 * IMPORTANT: Do NOT set `show_level` on WATCHFACE_EDIT_GROUP; the firmware manages its
 * visibility and persists the selected `type` natively across reboots / watchface switches.
 */
function buildThemeEditor() {
  if (W.WATCHFACE_EDIT_MASK) {
    createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: SCREEN.W,
      h: SCREEN.H,
      src: 'editor/mask.png',
      show_level: SHOW_LEVEL.ONLY_EDIT,
    })
  }

  let editGroup = null
  if (W.WATCHFACE_EDIT_GROUP) {
    editGroup = createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: THEME_EDIT.EDIT_ID,
      x: THEME_EDIT.BOX.x,
      y: THEME_EDIT.BOX.y,
      w: THEME_EDIT.BOX.w,
      h: THEME_EDIT.BOX.h,
      select_image: 'editor/select.png',
      un_select_image: 'editor/unselect.png',
      default_type: THEME_EDIT.TYPE_BASE,
      optional_types: THEMES.map((t, idx) => ({
        type: THEME_EDIT.TYPE_BASE + idx,
        preview: `editor/theme_${t.key}.png`,
        title_en: t.name,
        title_sc: t.titleSc || t.name,
        title_tc: t.titleTc || t.name,
      })),
      count: THEMES.length,
      tips_BG: 'editor/tips.png',
      tips_x: THEME_EDIT.TIPS.x,
      tips_y: THEME_EDIT.TIPS.y,
      tips_width: THEME_EDIT.TIPS.width,
      tips_margin: THEME_EDIT.TIPS.margin,
    })
  }

  let currentType = THEME_EDIT.TYPE_BASE
  try {
    if (editGroup && typeof editGroup.getProperty === 'function' && PROP.CURRENT_TYPE !== undefined) {
      currentType = editGroup.getProperty(PROP.CURRENT_TYPE)
    }
  } catch (_e) {}

  const activeTheme = resolveThemeByTypeId(currentType)
  return {
    editGroup,
    activeTheme,
    themeAssets: getThemeAssets(activeTheme),
  }
}

function buildNormalLayer(activeTheme, themeAssets) {
  const accentHex = activeTheme.hex
  const refs = {
    clockNormal: [],
    secNormal: [],
  }

  // 1. Pre-rendered theme-neutral matte black (#050505) + topographic isoipse (#1E2022) + outer compass band
  createWidget(W.IMG, {
    x: 0,
    y: 0,
    w: SCREEN.W,
    h: SCREEN.H,
    src: 'bg.png',
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 1a. Dynamic theme-tinted divider end-ticks, vertical crosshair dots, and 12 o'clock lubber triangle
  if (W.FILL_RECT) {
    const dividerTicks = [
      { x: 68, y: 171 },
      { x: 404, y: 171 },
      { x: 68, y: 307 },
      { x: 404, y: 307 },
    ]
    for (let i = 0; i < dividerTicks.length; i++) {
      createWidget(W.FILL_RECT, {
        x: dividerTicks[i].x,
        y: dividerTicks[i].y,
        w: 8,
        h: 2,
        color: accentHex,
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    }
  }

  if (W.CIRCLE) {
    const dotsY = [135, 345]
    for (let i = 0; i < dotsY.length; i++) {
      createWidget(W.CIRCLE, {
        center_x: SCREEN.CX,
        center_y: dotsY[i],
        radius: 2,
        color: accentHex,
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    }
  }

  createWidget(W.IMG, {
    x: 232,
    y: 23,
    w: 16,
    h: 12,
    src: themeAssets.lubber,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 1b. Live ultra-minimal, GPU-lightweight compass bezel:
  //     - 4 tiny 20x20 radial tick sprites at 45°/135°/225°/315°
  //     - 4 upright cardinal sprites (N tinted per theme; E, S, W white) always staying vertical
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
    const src = c.key === 'N' ? themeAssets.compassN : c.src
    return {
      spec: c,
      lastX: x,
      lastY: y,
      widget: createWidget(W.IMG, {
        x,
        y,
        w: c.w,
        h: c.h,
        src,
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
    color: accentHex,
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
    src: themeAssets.icons.THERMO,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_CUR,
    type: DATA_TYPE.WEATHER_CURRENT,
    font_array: FONTS.MD.digits,
    negative_image: FONTS.MD.minus,
    unit_sc: themeAssets.degMd,
    unit_tc: themeAssets.degMd,
    unit_en: themeAssets.degMd,
    imperial_unit_sc: themeAssets.degMd,
    imperial_unit_tc: themeAssets.degMd,
    imperial_unit_en: themeAssets.degMd,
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
    src: themeAssets.icons.TEMP_MAX,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  createWidget(W.TEXT_IMG, {
    ...LAYOUT.TEMP_MAX_VAL,
    type: DATA_TYPE.WEATHER_HIGH,
    font_array: FONTS.SM_HI.digits,
    negative_image: FONTS.SM_HI.minus,
    unit_sc: themeAssets.degSm,
    unit_tc: themeAssets.degSm,
    unit_en: themeAssets.degSm,
    imperial_unit_sc: themeAssets.degSm,
    imperial_unit_tc: themeAssets.degSm,
    imperial_unit_en: themeAssets.degSm,
    invalid_image: FONTS.SM_HI.dash,
    h_space: 1,
    align_h: ALIGN.LEFT,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })

  // 4. Upper-Right Block — Sunrise & Sunset (icons + firmware-native HH:MM times)
  createWidget(W.IMG, {
    ...LAYOUT.SUNRISE_ICON,
    src: themeAssets.icons.SUNRISE,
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
        src: i === 2 ? themeAssets.colon : 'clock/0.png',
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
        src: `${themeAssets.secPrefix}/0.png`,
        show_level: SHOW_LEVEL.ONLY_NORMAL,
      })
    )
  }

  // 5b. Altitude (Barometer sensor) mirrored symmetrically on the lower interrupted divider (y = 308)
  createWidget(W.IMG, {
    ...LAYOUT.ALTITUDE_ICON,
    src: themeAssets.icons.ALTITUDE,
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
    src: themeAssets.icons.DISTANCE,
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
    src: themeAssets.icons.HEART,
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

  // 8. Bottom Arc — Hybrid Charge (firmware-native BIO_CHARGE on API 4.2, fallback READINESS)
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
      image_array: themeAssets.hybridImages,
      image_length: themeAssets.hybridImages.length,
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

function buildAodLayer(refs, themeAssets) {
  // Essential low-power AOD: pure black AMOLED canvas (no bg), date + hollow HH:MM (< 5.2% OPR).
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
        src: i === 2 ? themeAssets.colonAod : 'clock_aod/0.png',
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
    // 1. Native Watchface Edit Mode selector + persisted user color theme
    const { activeTheme, themeAssets } = buildThemeEditor()

    // 2. Normal & AOD layers styled with the active theme
    const refs = buildNormalLayer(activeTheme, themeAssets)
    buildAodLayer(refs, themeAssets)
    registerTouchActions()

    // 3. Live sensors controller
    this.sensorController = createSensorController(refs, activeTheme, themeAssets)
    this.sensorController.init()

    // Lifecycle delegate pauses live second timer, 50Hz compass & live HR on screen-off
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
