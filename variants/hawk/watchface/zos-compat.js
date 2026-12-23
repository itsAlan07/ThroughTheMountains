/**
 * Zepp OS compatibility & module bridge for Amazfit T-Rex 3 Pro (48mm, API_LEVEL 4.2 / Zepp OS 5.0).
 *
 * IMPORTANT: Never import '@zos/settings' in a watchface because Zepp's cloud preview packer
 * (zeus preview) can fail with HTTP 500. Use global `hmSetting` for language and unit detection.
 */

import * as zosUi from '@zos/ui'
import * as zosSensor from '@zos/sensor'
import * as zosRouter from '@zos/router'

const legacyUi = typeof hmUI !== 'undefined' ? hmUI : {}

export const ui = zosUi || legacyUi
export const createWidget = ui.createWidget || legacyUi.createWidget
// IMPORTANT: Never clone `ui.widget` / `ui.prop` with Object.assign or spread!
// On Zepp OS QuickJS they are native host objects with non-enumerable properties,
// so Object.assign({}, ui.widget) produces `{}` and renders a black screen.
export const W = ui.widget || legacyUi.widget || {}
export const PROP = ui.prop || legacyUi.prop || {}
export const ALIGN = ui.align || legacyUi.align || {}
export const TEXT_STYLE = ui.text_style || legacyUi.text_style || {}
export const EVENT = ui.event || legacyUi.event || {}

/**
 * Per-key data_type resolution.
 * On the real T-Rex 3 Pro the `@zos/ui` data_type table does not expose every firmware
 * constant (e.g. BIO_CHARGE / Hybrid Charge), while the legacy global `hmUI.data_type`
 * does. The old `ui.data_type || hmUI.data_type` never fell back because the first object
 * is truthy, so BIO_CHARGE resolved to `undefined` and the widgets stayed empty.
 */
export function resolveDataType(key) {
  try {
    if (zosUi && zosUi.data_type && zosUi.data_type[key] !== undefined) return zosUi.data_type[key]
  } catch (_e) {}
  try {
    if (typeof hmUI !== 'undefined' && hmUI.data_type && hmUI.data_type[key] !== undefined) {
      return hmUI.data_type[key]
    }
  } catch (_e) {}
  return undefined
}

const DATA_TYPE_KEYS = [
  'WEATHER_CURRENT', 'WEATHER_LOW', 'WEATHER_HIGH', 'SUN_RISE', 'SUN_SET', 'DISTANCE',
  'STEP', 'HEART', 'BATTERY', 'STRESS', 'BIO_CHARGE', 'READINESS', 'ALARM_CLOCK',
]
export const DATA_TYPE = {}
DATA_TYPE_KEYS.forEach((k) => {
  const v = resolveDataType(k)
  if (v !== undefined) DATA_TYPE[k] = v
})

const rawShowLevel = ui.show_level || legacyUi.show_level || {}
export const SHOW_LEVEL = {
  ONLY_NORMAL: rawShowLevel.ONLY_NORMAL !== undefined ? rawShowLevel.ONLY_NORMAL : 1,
  ONLY_AOD:
    rawShowLevel.ONLY_AOD !== undefined
      ? rawShowLevel.ONLY_AOD
      : rawShowLevel.ONAL_AOD !== undefined
      ? rawShowLevel.ONAL_AOD
      : 2,
  ONLY_EDIT: rawShowLevel.ONLY_EDIT !== undefined ? rawShowLevel.ONLY_EDIT : 4,
}

export const sensorsApi = zosSensor || {}
export const routerApi = zosRouter || {}

/**
 * Resolve system language code using global `hmSetting.getLanguage()`.
 * Official Zepp OS language mapping:
 *   0 = zh-CN, 1 = zh-TW, 2 = en-US, 3 = es-ES, 6 = fr-FR, 7 = de-DE, 10 = it-IT
 */
export function getLocaleKey() {
  try {
    if (typeof hmSetting !== 'undefined' && typeof hmSetting.getLanguage === 'function') {
      const code = hmSetting.getLanguage()
      if (code === 10) return 'it'
      if (code === 3) return 'es'
      if (code === 6) return 'fr'
      if (code === 7) return 'de'
      if (code === 2) return 'en'
    }
  } catch (_e) {}
  return 'it'
}

/**
 * Detect whether user prefers imperial distance units (miles) via global `hmSetting`.
 * Returns false (metric / km) by default.
 */
export function isImperialDistance() {
  try {
    if (typeof hmSetting !== 'undefined' && typeof hmSetting.getDistanceUnit === 'function') {
      return hmSetting.getDistanceUnit() === 1
    }
  } catch (_e) {}
  return false
}

/**
 * Cross-runtime interval timer helper using Zepp OS `timer.createTimer` when available,
 * falling back to standard QuickJS `setInterval`.
 */
export function startInterval(intervalMs, callback) {
  try {
    if (typeof timer !== 'undefined' && typeof timer.createTimer === 'function') {
      const id = timer.createTimer(intervalMs, intervalMs, callback)
      return { kind: 'zos', id }
    }
  } catch (_e) {}
  if (typeof setInterval === 'function') {
    return { kind: 'js', id: setInterval(callback, intervalMs) }
  }
  return null
}

export function stopInterval(handle) {
  if (!handle) return
  try {
    if (handle.kind === 'zos' && typeof timer !== 'undefined' && typeof timer.stopTimer === 'function') {
      timer.stopTimer(handle.id)
      return
    }
    if (handle.kind === 'js' && typeof clearInterval === 'function') {
      clearInterval(handle.id)
    }
  } catch (_e) {}
}
