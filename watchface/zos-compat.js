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
export const W = ui.widget || legacyUi.widget || {}
export const PROP = ui.prop || legacyUi.prop || {}
export const ALIGN = ui.align || legacyUi.align || {}
export const TEXT_STYLE = ui.text_style || legacyUi.text_style || {}
export const EVENT = ui.event || legacyUi.event || {}
export const DATA_TYPE = ui.data_type || legacyUi.data_type || {}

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
