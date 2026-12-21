/**
 * Real T-Rex 3 Pro (Zepp OS 5.0 / API_LEVEL 4.2) sensor manager & graceful fallback layer.
 *
 * Sensors connected via @zos/sensor:
 *   - Time       : HH:MM, SS (active screen only), localized compact date (no extra text/icons)
 *   - Stress     : current stress score (0..100) + top progress arc
 *   - HeartRate  : last & live BPM (continuous listener paused on screen-off to save battery)
 *   - Step       : daily step count with thousands separator
 *   - Battery    : battery percentage + low-battery accent icon switch (<= 20%)
 *   - Compass    : live heading (device:os.compass) rotating the perimeter compass bezel.
 *                  Started only while the screen is active (init/resume), stopped on pause/destroy.
 *
 * Firmware-bound watchface data_type widgets (bound in watchface/index.js):
 *   - DISTANCE                                     : daily distance (auto km/mi + decimal dot via firmware)
 *   - WEATHER_CURRENT / WEATHER_LOW / WEATHER_HIGH : real-time synced temp + daily min/max
 *   - SUN_RISE / SUN_SET                           : daily sunrise & sunset times (HH:MM)
 *   - BIO_CHARGE (fallback READINESS)              : Hybrid Charge 0..100 (TEXT_IMG) + bottom arc (IMG_LEVEL)
 */

import {
  PROP,
  sensorsApi,
  getLocaleKey,
  startInterval,
  stopInterval,
} from './zos-compat'
import { ARCS, COLORS, COMPASS, ICONS, LAYOUT, LOCALE_DATES, SCREEN } from './theme'
import { GLYPH_METRICS } from './metrics.generated'

function pad2(n) {
  const v = Number(n)
  if (!Number.isFinite(v)) return '00'
  return v < 10 ? `0${v}` : `${v}`
}

function formatThousands(val) {
  const s = String(Math.round(val))
  return s.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val))
}

export function createSensorController(widgets, activeTheme, themeAssets) {
  const accentColor = (activeTheme && activeTheme.hex !== undefined) ? activeTheme.hex : COLORS.ACCENT
  const colonNormalSrc = (themeAssets && themeAssets.colon) || 'themes/magma/colon.png'
  const colonAodSrc = (themeAssets && themeAssets.colonAod) || 'themes/magma/colon_aod.png'
  const secPrefix = (themeAssets && themeAssets.secPrefix) || 'themes/magma/sec'
  const batteryNormalSrc = (themeAssets && themeAssets.icons && themeAssets.icons.BATTERY) || ICONS.BATTERY
  const batteryLowSrc = (themeAssets && themeAssets.icons && themeAssets.icons.BATTERY_LOW) || 'themes/stealth/icons/battery_low.png'

  const state = {
    timeSensor: null,
    stressSensor: null,
    hrSensor: null,
    stepSensor: null,
    batterySensor: null,
    barometerSensor: null,
    compass: null,
    isCompassActive: false,
    hasCompassFix: false,
    targetHeading: 0,
    displayHeading: 0,
    compassCoastFrames: 0,
    compassAnimTimer: null,
    secTimer: null,
    isLiveHrAttached: false,
    lastMinuteKey: '',
    lastSecStr: '',
    callbacks: {},
  }

  function safeNew(Ctor) {
    try {
      if (typeof Ctor === 'function') return new Ctor()
    } catch (_e) {}
    return null
  }

  function formatDateString(timeSensor) {
    const locale = LOCALE_DATES[getLocaleKey()] || LOCALE_DATES.it
    try {
      // Time.getDay(): 1 = Monday .. 7 = Sunday
      const dowIdx = clamp((timeSensor.getDay() || 1) - 1, 0, 6)
      const dayNum = timeSensor.getDate() || 1
      const monthIdx = clamp((timeSensor.getMonth() || 1) - 1, 0, 11)
      return `${locale.days[dowIdx]} ${dayNum} ${locale.months[monthIdx]}`
    } catch (_e) {
      return '-- ---'
    }
  }

  function renderClockSprites(digitWidgets, gset, timeChars, startX, colonSrc) {
    let curX = startX
    for (let i = 0; i < digitWidgets.length; i++) {
      const ch = timeChars[i]
      const w = digitWidgets[i]
      if (!w) continue
      if (ch === null || ch === undefined || !gset[ch]) {
        w.setProperty(PROP.VISIBLE, false)
        continue
      }
      const m = gset[ch]
      w.setProperty(PROP.MORE, {
        x: curX,
        y: LAYOUT.CLOCK_Y,
        w: m.w,
        h: m.h,
        src: ch === ':' ? colonSrc : m.src,
        visible: true,
      })
      curX += m.w + LAYOUT.CLOCK_GAP
    }
    return curX
  }

  function updateTime(force = false) {
    const ts = state.timeSensor
    if (!ts) return

    let is12h = false
    let rawHour = 0
    let mins = 0
    let secs = 0
    try {
      is12h = typeof ts.getHourFormat === 'function' ? ts.getHourFormat() === 0 : false
      rawHour =
        typeof ts.getFormatHour === 'function'
          ? ts.getFormatHour()
          : typeof ts.getHours === 'function'
          ? ts.getHours()
          : 0
      mins = typeof ts.getMinutes === 'function' ? ts.getMinutes() : 0
      secs = typeof ts.getSeconds === 'function' ? ts.getSeconds() : 0
    } catch (_e) {
      return
    }

    const hourStr = is12h ? String(rawHour) : pad2(rawHour)
    const minStr = pad2(mins)
    const secStr = pad2(secs)
    const minuteKey = `${hourStr}:${minStr}`

    if (force || minuteKey !== state.lastMinuteKey) {
      state.lastMinuteKey = minuteKey
      const chars = [
        hourStr.length === 2 ? hourStr[0] : null,
        hourStr.length === 2 ? hourStr[1] : hourStr[0],
        ':',
        minStr[0],
        minStr[1],
      ]

      // Calculate exact optical width for Normal HH:MM + SS
      const visibleChars = chars.filter((c) => c !== null)
      let hhmmW = 0
      for (let i = 0; i < visibleChars.length; i++) {
        hhmmW += (GLYPH_METRICS.clock[visibleChars[i]] && GLYPH_METRICS.clock[visibleChars[i]].w) || 0
      }
      hhmmW += LAYOUT.CLOCK_GAP * Math.max(0, visibleChars.length - 1)

      const secW =
        (GLYPH_METRICS.seconds[secStr[0]] ? GLYPH_METRICS.seconds[secStr[0]].w : 17) +
        (GLYPH_METRICS.seconds[secStr[1]] ? GLYPH_METRICS.seconds[secStr[1]].w : 17) +
        1

      const normalStartX = Math.round((SCREEN.W - (hhmmW + LAYOUT.SEC_GAP + secW)) / 2)
      const afterHhmmX = renderClockSprites(widgets.clockNormal, GLYPH_METRICS.clock, chars, normalStartX, colonNormalSrc)

      // Position seconds container right beside HH:MM
      state.secStartX = afterHhmmX - LAYOUT.CLOCK_GAP + LAYOUT.SEC_GAP

      // Center AOD HH:MM cleanly without seconds
      const aodStartX = Math.round((SCREEN.W - hhmmW) / 2)
      renderClockSprites(widgets.clockAod, GLYPH_METRICS.clockAod, chars, aodStartX, colonAodSrc)

      // Update Date (Normal & AOD) — no calendar icon, no extra text
      const dateStr = formatDateString(ts)
      if (widgets.dateNormal) widgets.dateNormal.setProperty(PROP.TEXT, dateStr)
      if (widgets.dateAod) widgets.dateAod.setProperty(PROP.TEXT, dateStr)
    }

    if (force || secStr !== state.lastSecStr) {
      state.lastSecStr = secStr
      let sx = state.secStartX || 336
      for (let i = 0; i < 2; i++) {
        const sw = widgets.secNormal && widgets.secNormal[i]
        const sm = GLYPH_METRICS.seconds[secStr[i]]
        if (sw && sm) {
          sw.setProperty(PROP.MORE, {
            x: sx,
            y: LAYOUT.SEC_Y,
            w: sm.w,
            h: sm.h,
            src: `${secPrefix}/${secStr[i]}.png`,
            visible: true,
          })
          sx += sm.w + 1
        }
      }
    }
  }

  function updateStress() {
    let val = 0
    try {
      if (state.stressSensor && typeof state.stressSensor.getCurrent === 'function') {
        const res = state.stressSensor.getCurrent()
        val = res && typeof res.value === 'number' ? res.value : typeof res === 'number' ? res : 0
      }
    } catch (_e) {
      val = 0
    }

    const valid = Number.isFinite(val) && val > 0 && val <= 100
    if (widgets.stressText) {
      widgets.stressText.setProperty(PROP.TEXT, valid ? String(Math.round(val)) : '--')
    }
    if (widgets.stressArc) {
      // Always pass full geometry object when updating ARC_PROGRESS on Zepp OS
      widgets.stressArc.setProperty(PROP.MORE, {
        center_x: ARCS.STRESS.center_x,
        center_y: ARCS.STRESS.center_y,
        radius: ARCS.STRESS.radius,
        start_angle: ARCS.STRESS.start_angle,
        end_angle: ARCS.STRESS.end_angle,
        line_width: ARCS.STRESS.line_width,
        color: accentColor,
        level: valid ? clamp(Math.round(val), 0, 100) : 0,
      })
    }
  }

  function updateHeartRate(useLive = false) {
    let bpm = 0
    try {
      if (state.hrSensor) {
        if (useLive && typeof state.hrSensor.getCurrent === 'function') {
          bpm = state.hrSensor.getCurrent() || 0
        }
        if ((!bpm || bpm <= 0) && typeof state.hrSensor.getLast === 'function') {
          bpm = state.hrSensor.getLast() || 0
        }
      }
    } catch (_e) {
      bpm = 0
    }

    const valid = Number.isFinite(bpm) && bpm > 0 && bpm < 250
    if (widgets.hrText) {
      widgets.hrText.setProperty(PROP.TEXT, valid ? `${Math.round(bpm)} bpm` : '-- bpm')
    }
  }

  function updateSteps() {
    let steps = null
    try {
      if (state.stepSensor && typeof state.stepSensor.getCurrent === 'function') {
        const v = state.stepSensor.getCurrent()
        if (Number.isFinite(v) && v >= 0) steps = v
      }
    } catch (_e) {}

    if (widgets.stepsText) {
      widgets.stepsText.setProperty(PROP.TEXT, steps !== null ? formatThousands(steps) : '--')
    }
  }

  function updateBattery() {
    let pct = null
    try {
      if (state.batterySensor && typeof state.batterySensor.getCurrent === 'function') {
        const v = state.batterySensor.getCurrent()
        if (Number.isFinite(v) && v >= 0 && v <= 100) pct = Math.round(v)
      }
    } catch (_e) {}

    if (widgets.batteryText) {
      widgets.batteryText.setProperty(PROP.TEXT, pct !== null ? `${pct}%` : '--%')
    }
    if (widgets.batteryIcon) {
      const isLow = pct !== null && pct <= 20
      widgets.batteryIcon.setProperty(PROP.MORE, {
        x: LAYOUT.BATT_ICON.x,
        y: LAYOUT.BATT_ICON.y,
        w: LAYOUT.BATT_ICON.w,
        h: LAYOUT.BATT_ICON.h,
        src: isLow ? batteryLowSrc : batteryNormalSrc,
      })
    }
  }

  /**
   * Compass heading -> lightweight 20x20 radial ticks + upright cardinal sprites.
   * getDirectionAngle() = clockwise angle of the watch 12 o'clock relative to true North.
   *   - 4 tiny 20x20 tick sprites orbit at TICK_RADIUS and rotate radially (68x less GPU work than 480x480).
   *   - N, E, S, W sprites orbit at LABEL_RADIUS staying always vertical (angle 0).
   *   - 50 FPS (20ms) loop reads fresh heading directly from sensor + shortest-arc lerp (0.55),
   *     coasting for ~400ms after motion stops, then auto-idling until next onChange().
   */
  function readSensorHeading() {
    if (!state.compass) return null
    try {
      const v = state.compass.getDirectionAngle()
      if (typeof v === 'number' && Number.isFinite(v)) return ((v % 360) + 360) % 360
    } catch (_e) {}
    return null
  }

  function renderCompassAt(headingDeg, force = false) {
    const norm = ((headingDeg % 360) + 360) % 360

    if (Array.isArray(widgets.compassTicks)) {
      for (let i = 0; i < widgets.compassTicks.length; i++) {
        const item = widgets.compassTicks[i]
        const screenDeg = (item.offsetDeg - norm + 360) % 360
        const rad = ((screenDeg - 90) * Math.PI) / 180
        const x = Math.round(SCREEN.CX + Math.cos(rad) * COMPASS.TICK_RADIUS - COMPASS.TICK_CENTER)
        const y = Math.round(SCREEN.CY + Math.sin(rad) * COMPASS.TICK_RADIUS - COMPASS.TICK_CENTER)
        const ang = Math.round(screenDeg) % 360
        if (force || x !== item.lastX || y !== item.lastY || ang !== item.lastAngle) {
          item.lastX = x
          item.lastY = y
          item.lastAngle = ang
          item.widget.setProperty(PROP.MORE, {
            x,
            y,
            pos_x: 0,
            pos_y: 0,
            center_x: COMPASS.TICK_CENTER,
            center_y: COMPASS.TICK_CENTER,
            angle: ang,
          })
        }
      }
    }

    if (Array.isArray(widgets.compassCardinals)) {
      for (let i = 0; i < widgets.compassCardinals.length; i++) {
        const item = widgets.compassCardinals[i]
        const c = item.spec
        const screenDeg = (c.offsetDeg - norm + 360) % 360
        const rad = ((screenDeg - 90) * Math.PI) / 180
        const x = Math.round(SCREEN.CX + Math.cos(rad) * COMPASS.LABEL_RADIUS - c.w / 2)
        const y = Math.round(SCREEN.CY + Math.sin(rad) * COMPASS.LABEL_RADIUS - c.h / 2)
        if (force || x !== item.lastX || y !== item.lastY) {
          item.lastX = x
          item.lastY = y
          item.widget.setProperty(PROP.MORE, { x, y })
        }
      }
    }
  }

  function stopCompassAnim() {
    if (state.compassAnimTimer) {
      stopInterval(state.compassAnimTimer)
      state.compassAnimTimer = null
    }
    state.compassCoastFrames = 0
  }

  function stepCompassAnimation() {
    if (!state.isCompassActive || !state.hasCompassFix) {
      stopCompassAnim()
      return
    }
    // Pull fresh heading directly at 50Hz so we never wait on throttled onChange callbacks
    const fresh = readSensorHeading()
    if (fresh !== null) {
      const targetDelta = Math.abs(((fresh - state.targetHeading + 540) % 360) - 180)
      if (targetDelta >= COMPASS.REDRAW_EPSILON_DEG) {
        state.targetHeading = fresh
        state.compassCoastFrames = COMPASS.COAST_FRAMES
      }
    }

    // Shortest signed angular delta in (-180, 180]
    const diff = ((state.targetHeading - state.displayHeading + 540) % 360) - 180
    if (Math.abs(diff) <= COMPASS.SNAP_EPSILON_DEG) {
      if (state.displayHeading !== state.targetHeading) {
        state.displayHeading = state.targetHeading
        renderCompassAt(state.displayHeading, false)
      }
      if (state.compassCoastFrames > 0) {
        state.compassCoastFrames -= 1
      } else {
        stopCompassAnim()
      }
      return
    }

    state.compassCoastFrames = COMPASS.COAST_FRAMES
    state.displayHeading = (state.displayHeading + diff * COMPASS.LERP_FACTOR + 360) % 360
    renderCompassAt(state.displayHeading, false)
  }

  function ensureCompassAnim() {
    state.compassCoastFrames = COMPASS.COAST_FRAMES
    if (!state.compassAnimTimer && state.isCompassActive) {
      state.compassAnimTimer = startInterval(COMPASS.ANIM_INTERVAL_MS, stepCompassAnimation)
    }
  }

  function applyCompassAngle(snap = false) {
    const heading = readSensorHeading()
    if (heading === null) return // 'INVALID' (not calibrated): hold last orientation

    state.targetHeading = heading
    if (snap || !state.hasCompassFix) {
      state.hasCompassFix = true
      state.displayHeading = heading
      renderCompassAt(heading, true)
      ensureCompassAnim()
      return
    }

    const diff = Math.abs(((state.targetHeading - state.displayHeading + 540) % 360) - 180)
    if (diff >= COMPASS.REDRAW_EPSILON_DEG) {
      // Advance immediately on the callback frame + keep 50Hz loop running for zero-latency feel
      state.displayHeading = (state.displayHeading + (((state.targetHeading - state.displayHeading + 540) % 360) - 180) * COMPASS.LERP_FACTOR + 360) % 360
      renderCompassAt(state.displayHeading, false)
      ensureCompassAnim()
    }
  }

  function startCompass() {
    if (!state.compass || state.isCompassActive) return
    try {
      if (typeof state.compass.setFreqMode === 'function') {
        const mode =
          sensorsApi.FREQ_MODE_HIGH !== undefined
            ? sensorsApi.FREQ_MODE_HIGH
            : sensorsApi.FREQ_MODE_NORMAL
        if (mode !== undefined) state.compass.setFreqMode(mode)
      }
    } catch (_e) {}
    try {
      state.compass.onChange(state.callbacks.onCompass)
      state.compass.start()
      state.isCompassActive = true
      applyCompassAngle(true)
    } catch (_e) {}
  }

  function stopCompass() {
    stopCompassAnim()
    if (!state.compass || !state.isCompassActive) return
    try {
      state.compass.offChange(state.callbacks.onCompass)
    } catch (_e) {}
    try {
      state.compass.stop()
    } catch (_e) {}
    state.isCompassActive = false
  }

  function startActivePolling() {
    if (!state.secTimer) {
      state.secTimer = startInterval(1000, () => updateTime(false))
    }
    if (
      state.hrSensor &&
      !state.isLiveHrAttached &&
      typeof state.hrSensor.onCurrentChange === 'function' &&
      state.callbacks.onHrCurrent
    ) {
      try {
        state.hrSensor.onCurrentChange(state.callbacks.onHrCurrent)
        state.isLiveHrAttached = true
      } catch (_e) {}
    }
    startCompass()
  }

  function stopActivePolling() {
    stopCompass()
    if (state.secTimer) {
      stopInterval(state.secTimer)
      state.secTimer = null
    }
    if (
      state.hrSensor &&
      state.isLiveHrAttached &&
      typeof state.hrSensor.offCurrentChange === 'function' &&
      state.callbacks.onHrCurrent
    ) {
      try {
        state.hrSensor.offCurrentChange(state.callbacks.onHrCurrent)
      } catch (_e) {}
      state.isLiveHrAttached = false
    }
  }

  function updateAltitude() {
    let alt = null
    try {
      if (state.barometerSensor && typeof state.barometerSensor.getAltitude === 'function') {
        const v = state.barometerSensor.getAltitude()
        // Valid terrestrial altitude range (-500 m .. 10,000 m)
        if (typeof v === 'number' && Number.isFinite(v) && v > -500 && v < 10000) {
          alt = Math.round(v)
        }
      }
    } catch (_e) {}

    if (widgets.altitudeText) {
      if (alt === null) {
        widgets.altitudeText.setProperty(PROP.TEXT, '-- m')
      } else {
        const sign = alt < 0 ? '-' : ''
        widgets.altitudeText.setProperty(PROP.TEXT, `${sign}${formatThousands(Math.abs(alt))} m`)
      }
    }
  }

  function refreshAll() {
    updateTime(true)
    updateStress()
    updateHeartRate(false)
    updateSteps()
    updateBattery()
    updateAltitude()
  }

  function init() {
    state.timeSensor = safeNew(sensorsApi.Time)
    state.stressSensor = safeNew(sensorsApi.Stress)
    state.hrSensor = safeNew(sensorsApi.HeartRate)
    state.stepSensor = safeNew(sensorsApi.Step)
    state.batterySensor = safeNew(sensorsApi.Battery)
    state.barometerSensor = safeNew(sensorsApi.Barometer)
    state.compass = safeNew(sensorsApi.Compass)

    state.callbacks.onPerMinute = () => updateTime(true)
    state.callbacks.onStress = () => updateStress()
    state.callbacks.onHrLast = () => updateHeartRate(false)
    state.callbacks.onHrCurrent = () => updateHeartRate(true)
    state.callbacks.onStep = () => updateSteps()
    state.callbacks.onBattery = () => updateBattery()
    state.callbacks.onAltitude = () => updateAltitude()
    state.callbacks.onCompass = () => applyCompassAngle(false)

    try {
      if (state.timeSensor && typeof state.timeSensor.onPerMinute === 'function') {
        state.timeSensor.onPerMinute(state.callbacks.onPerMinute)
      }
      if (state.stressSensor && typeof state.stressSensor.onChange === 'function') {
        state.stressSensor.onChange(state.callbacks.onStress)
      }
      if (state.hrSensor && typeof state.hrSensor.onLastChange === 'function') {
        state.hrSensor.onLastChange(state.callbacks.onHrLast)
      }
      if (state.stepSensor && typeof state.stepSensor.onChange === 'function') {
        state.stepSensor.onChange(state.callbacks.onStep)
      }
      if (state.batterySensor && typeof state.batterySensor.onChange === 'function') {
        state.batterySensor.onChange(state.callbacks.onBattery)
      }
      if (state.barometerSensor && typeof state.barometerSensor.onChange === 'function') {
        state.barometerSensor.onChange(state.callbacks.onAltitude)
      }
    } catch (_e) {}

    refreshAll()
    startActivePolling()
  }

  function onResume() {
    refreshAll()
    startActivePolling()
  }

  function onPause() {
    stopActivePolling()
  }

  function destroy() {
    stopActivePolling()
    try {
      if (state.timeSensor && typeof state.timeSensor.offPerMinute === 'function') {
        state.timeSensor.offPerMinute(state.callbacks.onPerMinute)
      }
      if (state.stressSensor && typeof state.stressSensor.offChange === 'function') {
        state.stressSensor.offChange(state.callbacks.onStress)
      }
      if (state.hrSensor && typeof state.hrSensor.offLastChange === 'function') {
        state.hrSensor.offLastChange(state.callbacks.onHrLast)
      }
      if (state.stepSensor && typeof state.stepSensor.offChange === 'function') {
        state.stepSensor.offChange(state.callbacks.onStep)
      }
      if (state.batterySensor && typeof state.batterySensor.offChange === 'function') {
        state.batterySensor.offChange(state.callbacks.onBattery)
      }
      if (state.barometerSensor && typeof state.barometerSensor.offChange === 'function') {
        state.barometerSensor.offChange(state.callbacks.onAltitude)
      }
    } catch (_e) {}
  }

  return {
    init,
    onResume,
    onPause,
    destroy,
  }
}
