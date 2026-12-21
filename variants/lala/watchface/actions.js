/**
 * Interactive touch zones for ThroughTheMountains v0.1 on Amazfit T-Rex 3 Pro 48mm (API_LEVEL 4.2 / Zepp OS 5.0).
 *
 * =================================================================================================
 * VERIFIED NATIVE APP LAUNCH SUPPORT MATRIX (Zepp OS 3.0+ / 5.0, Amazfit T-Rex 3 Pro 48mm)
 * =================================================================================================
 *
 * Watchfaces support TWO native launch mechanisms on Zepp OS:
 *   1. `hmUI.widget.IMG_CLICK` with `type: hmUI.data_type.*`
 *      - Native firmware-handled jump with zero extra permissions and lowest latency.
 *   2. `@zos/router` `launchApp({ appId: SYSTEM_APP_*, native: true })` (API_LEVEL 3.0+)
 *      - Used for system apps that lack a dedicated `data_type` shortcut (e.g. Calendar, Settings)
 *        or as a clean fallback when `IMG_CLICK` does not bind a target.
 *
 * Block             | Primary Launch Mechanism                 | Verified Target / Constant (API Level)
 * ------------------|------------------------------------------|---------------------------------------------
 * Stress (top arc)  | IMG_CLICK -> data_type.STRESS            | Stress app (API 1.0+ / SYSTEM_APP_PRESSURE)
 * Weather / Temp    | IMG_CLICK -> data_type.WEATHER_CURRENT   | Weather app (API 1.0+ / SYSTEM_APP_WEATHER)
 * Sunrise / Sunset  | IMG_CLICK -> data_type.SUN_RISE          | Sun & Moon / Weather (API 1.0+ / SYSTEM_APP_SUN_AND_MOON)
 * Date              | @zos/router -> SYSTEM_APP_CALENDAR       | Calendar app (API 3.0+)
 * Clock (HH:MM)     | IMG_CLICK -> data_type.ALARM_CLOCK       | Alarm app (API 1.0+ / SYSTEM_APP_ALARM)
 * Altitude          | @zos/router -> SYSTEM_APP_ALTIMETER      | Barometer / Altimeter app (API 3.0+, fallback SYSTEM_APP_COMPASS)
 * Distance & Steps  | IMG_CLICK -> data_type.STEP              | Activity / Daily data (API 1.0+ / SYSTEM_APP_STATUS)
 * Heart Rate        | IMG_CLICK -> data_type.HEART             | Heart Rate app (API 1.0+ / SYSTEM_APP_HR)
 * Battery           | @zos/router -> SYSTEM_APP_SETTING        | Settings / Battery (API 3.0+, fallback data_type.BATTERY)
 * Hybrid Charge     | IMG_CLICK -> data_type.BIO_CHARGE        | BioCharge / HybridCharge (API 4.2, fallback READINESS 3.0)
 * =================================================================================================
 */

import {
  createWidget,
  W,
  EVENT,
  DATA_TYPE,
  SHOW_LEVEL,
  routerApi,
} from './zos-compat'
import { HITBOXES } from './theme'

function tryLaunchNativeSystemApp(appId) {
  if (appId === undefined || appId === null) return false
  try {
    if (typeof routerApi.checkSystemApp === 'function') {
      if (!routerApi.checkSystemApp(appId)) return false
    }
    if (typeof routerApi.launchApp === 'function') {
      routerApi.launchApp({
        appId,
        native: true,
      })
      return true
    }
  } catch (_e) {}
  return false
}

function createNativeJumpZone(box, dataTypeValue) {
  if (dataTypeValue === undefined || dataTypeValue === null) return null
  return createWidget(W.IMG_CLICK, {
    x: box.x,
    y: box.y,
    w: box.w,
    h: box.h,
    src: '',
    type: dataTypeValue,
    show_level: SHOW_LEVEL.ONLY_NORMAL,
  })
}

function createRouterZone(box, primarySystemAppId, fallbackDataType, secondarySystemAppId) {
  // If @zos/router launchApp and at least one target System App ID are available, bind a transparent tap area.
  if (
    typeof routerApi.launchApp === 'function' &&
    (primarySystemAppId !== undefined || secondarySystemAppId !== undefined)
  ) {
    const tapArea = createWidget(W.IMG, {
      x: box.x,
      y: box.y,
      w: box.w,
      h: box.h,
      src: '',
      alpha: 0,
      show_level: SHOW_LEVEL.ONLY_NORMAL,
    })
    if (tapArea && typeof tapArea.addEventListener === 'function') {
      tapArea.addEventListener(EVENT.CLICK_UP, () => {
        if (!tryLaunchNativeSystemApp(primarySystemAppId) && secondarySystemAppId !== undefined) {
          tryLaunchNativeSystemApp(secondarySystemAppId)
        }
      })
      return tapArea
    }
  }
  return createNativeJumpZone(box, fallbackDataType)
}

export function registerTouchActions() {
  // Resolve Hybrid Charge data_type on T-Rex 3 Pro (API 4.2 BIO_CHARGE, fallback READINESS API 3.0)
  const hybridChargeDataType =
    DATA_TYPE.BIO_CHARGE !== undefined ? DATA_TYPE.BIO_CHARGE : DATA_TYPE.READINESS

  // 1. Top Stress Arc & Score -> Native Stress app
  createNativeJumpZone(HITBOXES.STRESS, DATA_TYPE.STRESS)

  // 2. Top-Left Temperature Block -> Native Weather app
  createNativeJumpZone(HITBOXES.WEATHER, DATA_TYPE.WEATHER_CURRENT)

  // 3. Top-Right Sunrise / Sunset Block -> Native Sun & Moon / Weather app
  createNativeJumpZone(HITBOXES.SUN, DATA_TYPE.SUN_RISE || DATA_TYPE.WEATHER_CURRENT)

  // 4. Central Date -> Native Calendar app via @zos/router (API 3.0+)
  createRouterZone(HITBOXES.DATE, routerApi.SYSTEM_APP_CALENDAR, DATA_TYPE.ALARM_CLOCK)

  // 5. Central Digital Clock -> Native Alarm app
  createNativeJumpZone(HITBOXES.CLOCK, DATA_TYPE.ALARM_CLOCK)

  // 6. Central Altitude -> Native Barometer / Altimeter app (SYSTEM_APP_ALTIMETER, fallback SYSTEM_APP_COMPASS)
  createRouterZone(
    HITBOXES.ALTITUDE,
    routerApi.SYSTEM_APP_ALTIMETER,
    null,
    routerApi.SYSTEM_APP_COMPASS
  )

  // 7. Bottom-Left Distance & Steps -> Native Activity / Steps app
  createNativeJumpZone(HITBOXES.ACTIVITY, DATA_TYPE.STEP || DATA_TYPE.DISTANCE)

  // 8. Bottom-Right Heart Rate -> Native Heart Rate app
  createNativeJumpZone(HITBOXES.HEART_RATE, DATA_TYPE.HEART)

  // 9. Bottom-Right Battery -> Settings (or Battery info on firmware supporting IMG_CLICK BATTERY)
  createRouterZone(HITBOXES.BATTERY, routerApi.SYSTEM_APP_SETTING, DATA_TYPE.BATTERY)

  // 10. Bottom Hybrid Charge Arc & Score -> Native BioCharge / HybridCharge / Readiness app
  createNativeJumpZone(HITBOXES.HYBRID_CHARGE, hybridChargeDataType)
}
