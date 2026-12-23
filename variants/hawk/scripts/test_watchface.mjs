#!/usr/bin/env node
/**
 * Offline runtime verification harness for ThroughTheMountains watchface.
 * Stubs @zos/ui, @zos/sensor, @zos/router, hmSetting, and WatchFace to verify:
 *   - Clean initialization, normal + AOD widget creation, and asset existence
 *   - Graceful fallback rendering ('--', '-- km', '-- bpm', '--%') when sensors have no data yet
 *   - Live sensor updates (Time, Stress, HeartRate, Step, Distance, Battery low/normal)
 *   - Touch zone actions (IMG_CLICK targets & @zos/router native app launches)
 *   - Full listener & timer cleanup in pause_call and onDestroy()
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import Module from 'node:module'

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..')
const ASSET_ROOT = path.join(ROOT, 'assets', 'trex3pro-48mm')

const createdWidgets = []
const launchedApps = []
const activeListeners = {
  timePerMinute: 0,
  stress: 0,
  hrLast: 0,
  hrCurrent: 0,
  step: 0,
  distance: 0,
  battery: 0,
  barometer: 0,
  compass: 0,
}
let compassRunning = 0

const mockState = {
  hour: 10,
  minute: 9,
  second: 36,
  day: 4, // Thursday -> GIO
  date: 17,
  month: 12, // December -> DIC
  stress: 0,
  hrLast: 0,
  hrCurrent: 0,
  steps: null,
  distance: null,
  battery: null,
  altitude: null,
  heading: 'INVALID',
  selectedThemeType: 100004, // Arctic Cyan (#00B8D4) persistence test (idx 3 after Stealth Red default)
}

function makeWidgetMock(type, opts = {}) {
  const w = {
    widgetType: type,
    props: { ...opts },
    listeners: {},
    setProperty(propKey, val) {
      if (propKey === 'MORE' && typeof val === 'object') {
        Object.assign(this.props, val)
      } else {
        this.props[propKey] = val
      }
    },
    getProperty(propKey) {
      if (this.widgetType === 'WATCHFACE_EDIT_GROUP' && propKey === 'CURRENT_TYPE') {
        return mockState.selectedThemeType
      }
      return this.props[propKey]
    },
    addEventListener(ev, fn) {
      this.listeners[ev] = fn
    },
  }
  createdWidgets.push(w)
  return w
}

const zosUiMock = {
  createWidget: makeWidgetMock,
  widget: {
    IMG: 'IMG',
    TEXT: 'TEXT',
    TEXT_IMG: 'TEXT_IMG',
    IMG_LEVEL: 'IMG_LEVEL',
    ARC_PROGRESS: 'ARC_PROGRESS',
    IMG_CLICK: 'IMG_CLICK',
    FILL_RECT: 'FILL_RECT',
    CIRCLE: 'CIRCLE',
    WATCHFACE_EDIT_MASK: 'WATCHFACE_EDIT_MASK',
    WATCHFACE_EDIT_GROUP: 'WATCHFACE_EDIT_GROUP',
    WIDGET_DELEGATE: 'WIDGET_DELEGATE',
  },
  prop: { MORE: 'MORE', TEXT: 'TEXT', VISIBLE: 'VISIBLE', CURRENT_TYPE: 'CURRENT_TYPE' },
  align: { LEFT: 1, RIGHT: 2, CENTER_H: 3, CENTER_V: 4 },
  text_style: { NONE: 0, ELLIPSIS: 1 },
  event: { CLICK_UP: 'CLICK_UP', CLICK_DOWN: 'CLICK_DOWN' },
  show_level: { ONLY_NORMAL: 1, ONLY_AOD: 2, ONLY_EDIT: 4 },
  data_type: {
    STRESS: 101,
    WEATHER_CURRENT: 102,
    WEATHER_LOW: 103,
    WEATHER_HIGH: 104,
    SUN_RISE: 105,
    SUN_SET: 106,
    STEP: 107,
    DISTANCE: 108,
    HEART: 109,
    BATTERY: 110,
    ALARM_CLOCK: 113,
  },
}

// Real T-Rex 3 Pro: BIO_CHARGE / READINESS only exposed by the legacy global hmUI.data_type
globalThis.hmUI = { data_type: { BIO_CHARGE: 111, READINESS: 112 } }

let compassFreqMode = null
const zosSensorMock = {
  FREQ_MODE_NORMAL: 1,
  FREQ_MODE_HIGH: 2,
  Compass: class {
    constructor() { this.cb = null }
    start() { compassRunning++ }
    stop() { compassRunning-- }
    getStatus() { return mockState.heading !== 'INVALID' }
    getDirectionAngle() { return mockState.heading }
    setFreqMode(m) { compassFreqMode = m }
    onChange(cb) { this.cb = cb; activeListeners.compass++; globalThis.__compassCb = cb }
    offChange() { activeListeners.compass-- }
  },
  Time: class {
    getHourFormat() { return 1 }
    getFormatHour() { return mockState.hour }
    getHours() { return mockState.hour }
    getMinutes() { return mockState.minute }
    getSeconds() { return mockState.second }
    getDay() { return mockState.day }
    getDate() { return mockState.date }
    getMonth() { return mockState.month }
    onPerMinute() { activeListeners.timePerMinute++ }
    offPerMinute() { activeListeners.timePerMinute-- }
  },
  Stress: class {
    getCurrent() { return { value: mockState.stress } }
    onChange() { activeListeners.stress++ }
    offChange() { activeListeners.stress-- }
  },
  HeartRate: class {
    getLast() { return mockState.hrLast }
    getCurrent() { return mockState.hrCurrent }
    onLastChange() { activeListeners.hrLast++ }
    offLastChange() { activeListeners.hrLast-- }
    onCurrentChange() { activeListeners.hrCurrent++ }
    offCurrentChange() { activeListeners.hrCurrent-- }
  },
  Step: class {
    getCurrent() { return mockState.steps }
    onChange() { activeListeners.step++ }
    offChange() { activeListeners.step-- }
  },
  Distance: class {
    getCurrent() { return mockState.distance }
    onChange() { activeListeners.distance++ }
    offChange() { activeListeners.distance-- }
  },
  Battery: class {
    getCurrent() { return mockState.battery }
    onChange() { activeListeners.battery++ }
    offChange() { activeListeners.battery-- }
  },
  Barometer: class {
    getAltitude() { return mockState.altitude }
    onChange() { activeListeners.barometer++ }
    offChange() { activeListeners.barometer-- }
  },
}

const zosRouterMock = {
  SYSTEM_APP_CALENDAR: 9001,
  SYSTEM_APP_SETTING: 9002,
  SYSTEM_APP_ALTIMETER: 9003,
  SYSTEM_APP_COMPASS: 9004,
  checkSystemApp: () => true,
  launchApp: (opt) => launchedApps.push(opt),
}

globalThis.hmSetting = {
  getLanguage: () => 10, // it-IT
  getDistanceUnit: () => 0, // km
}

let activeTimers = 0
let nextTimerId = 1
const timerCallbacks = new Map()
globalThis.timer = {
  createTimer: (_delay, interval, cb) => {
    activeTimers++
    const id = nextTimerId++
    timerCallbacks.set(id, { interval, cb })
    return id
  },
  stopTimer: (id) => {
    if (timerCallbacks.delete(id)) activeTimers--
  },
}

let watchfaceConfig = null
globalThis.WatchFace = (cfg) => { watchfaceConfig = cfg }

// Intercept @zos/* imports via Module.registerHooks (Node 22)
Module.registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier.startsWith('@zos/')) {
      return { url: `zos-mock:///${specifier.slice(5)}`, shortCircuit: true }
    }
    if (specifier.startsWith('./') && !specifier.endsWith('.js')) {
      return nextResolve(`${specifier}.js`, context)
    }
    return nextResolve(specifier, context)
  },
  load(url, context, nextLoad) {
    if (url === 'zos-mock:///ui') {
      return {
        format: 'module',
        shortCircuit: true,
        source: `
          const m = globalThis.__ZOS_MOCKS__.ui;
          export const createWidget = m.createWidget;
          export const widget = m.widget;
          export const prop = m.prop;
          export const align = m.align;
          export const text_style = m.text_style;
          export const event = m.event;
          export const show_level = m.show_level;
          export const data_type = m.data_type;
        `,
      }
    }
    if (url === 'zos-mock:///sensor') {
      return {
        format: 'module',
        shortCircuit: true,
        source: `
          const m = globalThis.__ZOS_MOCKS__.sensor;
          export const Time = m.Time;
          export const Stress = m.Stress;
          export const HeartRate = m.HeartRate;
          export const Step = m.Step;
          export const Distance = m.Distance;
          export const Battery = m.Battery;
          export const Barometer = m.Barometer;
          export const Compass = m.Compass;
          export const FREQ_MODE_NORMAL = m.FREQ_MODE_NORMAL;
          export const FREQ_MODE_HIGH = m.FREQ_MODE_HIGH;
        `,
      }
    }
    if (url === 'zos-mock:///router') {
      return {
        format: 'module',
        shortCircuit: true,
        source: `
          const m = globalThis.__ZOS_MOCKS__.router;
          export const SYSTEM_APP_CALENDAR = m.SYSTEM_APP_CALENDAR;
          export const SYSTEM_APP_SETTING = m.SYSTEM_APP_SETTING;
          export const SYSTEM_APP_ALTIMETER = m.SYSTEM_APP_ALTIMETER;
          export const SYSTEM_APP_COMPASS = m.SYSTEM_APP_COMPASS;
          export const checkSystemApp = m.checkSystemApp;
          export const launchApp = m.launchApp;
        `,
      }
    }
    return nextLoad(url, context)
  },
})

globalThis.__ZOS_MOCKS__ = { ui: zosUiMock, sensor: zosSensorMock, router: zosRouterMock }

await import(path.join(ROOT, 'watchface', 'index.js'))
assert.ok(watchfaceConfig, 'WatchFace() must be registered')

// 1. First-boot fallback state (no sensor values yet)
watchfaceConfig.onInit()
watchfaceConfig.build()

const textValues = () => createdWidgets.filter((w) => w.widgetType === 'TEXT').map((w) => w.props.TEXT ?? w.props.text)
assert.ok(textValues().includes('GIO 17 DIC'), 'Localized Italian date should render without extra text')
assert.ok(textValues().includes('--'), 'Stress & steps should gracefully fallback to --')
assert.ok(textValues().includes('-- bpm'), 'Heart rate should gracefully fallback to -- bpm')
assert.ok(textValues().includes('--%'), 'Battery should gracefully fallback to --%')
assert.ok(textValues().includes('-- m'), 'Altitude should gracefully fallback to -- m')

// Verify firmware-native Distance TEXT_IMG binding (DATA_TYPE.DISTANCE)
const distWidget = createdWidgets.find(
  (w) => w.widgetType === 'TEXT_IMG' && w.props.type === zosUiMock.data_type.DISTANCE
)
assert.ok(distWidget, 'Daily distance must be bound natively via TEXT_IMG + DATA_TYPE.DISTANCE')
assert.ok(distWidget.props.dot_image && distWidget.props.unit_en && distWidget.props.imperial_unit_en, 'Distance widget must define dot and km/mi units')

// Verify Hybrid Charge resolves BIO_CHARGE through hmUI fallback and binds IMG_LEVEL + TEXT_IMG
const hybridLevel = createdWidgets.find((w) => w.widgetType === 'IMG_LEVEL' && w.props.type === 111)
assert.ok(hybridLevel, 'Hybrid Charge arc must be a firmware-bound IMG_LEVEL with BIO_CHARGE (hmUI fallback)')
assert.equal(hybridLevel.props.image_array.length, 21, 'Hybrid Charge arc must have 21 frames')
assert.ok(
  createdWidgets.find((w) => w.widgetType === 'TEXT_IMG' && w.props.type === 111),
  'Hybrid Charge value must be bound via TEXT_IMG + BIO_CHARGE'
)
assert.ok(
  !createdWidgets.find((w) => w.widgetType === 'ARC_PROGRESS' && w.props.type !== undefined),
  'No ARC_PROGRESS should rely on data_type binding'
)

// Verify 8 lightweight 20x20 theme-accent tick sprites + 4 upright cardinal sprites (N, E, S, W) + 50Hz interpolation
const tickSprites = createdWidgets.filter((w) => w.props.src === 'themes/arctic/tick.png')
assert.equal(tickSprites.length, 8, 'Expected 8 lightweight 20x20 compass accent tick sprites (30/60/120/150/210/240/300/330°)')
assert.ok(!createdWidgets.find((w) => w.props.src === 'compass_ring.png'), 'Heavy 480x480 compass_ring.png must not be used')
// Verify native WATCHFACE_EDIT_GROUP + 6 themes + Arctic Cyan selection persistence
const editMask = createdWidgets.find((w) => w.widgetType === 'WATCHFACE_EDIT_MASK')
const editGroup = createdWidgets.find((w) => w.widgetType === 'WATCHFACE_EDIT_GROUP')
assert.ok(editMask && editMask.props.show_level === zosUiMock.show_level.ONLY_EDIT, 'WATCHFACE_EDIT_MASK must use ONLY_EDIT')
assert.ok(editGroup, 'WATCHFACE_EDIT_GROUP must be registered')
assert.equal(editGroup.props.show_level, undefined, 'WATCHFACE_EDIT_GROUP must NOT set show_level')
assert.equal(editGroup.props.optional_types.length, 6, 'Expected 6 selectable color themes')
const stressArcImg = createdWidgets.find((w) => w.widgetType === 'IMG' && typeof w.props.src === 'string' && w.props.src.startsWith('themes/arctic/stress/'))
assert.ok(stressArcImg, 'Stress segmented arc W.IMG must use selected Arctic Cyan theme')
const nSprite = createdWidgets.find((w) => w.props.src === 'themes/arctic/n.png')
const eSprite = createdWidgets.find((w) => w.props.src === 'compass/e.png')
const sSprite = createdWidgets.find((w) => w.props.src === 'compass/s.png')
const wSprite = createdWidgets.find((w) => w.props.src === 'compass/w.png')
assert.ok(nSprite && eSprite && sSprite && wSprite, 'All 4 upright cardinal sprites (N, E, S, W) must exist')
assert.equal(nSprite.props.angle, undefined, 'Cardinal N must stay upright (never rotated)')
assert.equal(compassRunning, 1, 'Compass must start in active mode')
assert.equal(compassFreqMode, zosSensorMock.FREQ_MODE_HIGH, 'Compass must use FREQ_MODE_HIGH for smooth updates')
assert.equal(tickSprites[0].props.angle, 30, 'Uncalibrated compass must hold North-up (first tick at 30°)')

// First valid heading snaps immediately (no sluggish spin on wake)
mockState.heading = 90
globalThis.__compassCb()
assert.equal(tickSprites[0].props.angle, 300, 'First heading 90° (facing East) must move 30° tick to 300°')
assert.ok(nSprite.props.x < 40, 'Heading 90° must place upright N at 9 o\'clock (left edge)')
assert.ok(eSprite.props.y < 30, 'Heading 90° must place upright E at 12 o\'clock (top)')

// Subsequent heading changes advance immediately + animate smoothly at 50Hz (20ms) and auto-idle after coast
mockState.heading = 0
globalThis.__compassCb()
assert.ok(tickSprites[0].props.angle > 300 || tickSprites[0].props.angle < 30, 'Callback frame must immediately advance along shortest arc')
const stepAnim = () => {
  for (const t of [...timerCallbacks.values()]) {
    if (t.interval === 20) t.cb()
  }
}
for (let k = 0; k < 50; k++) stepAnim()
assert.equal(tickSprites[0].props.angle, 30, '50Hz interpolation must converge cleanly to 30° (North at 12 o\'clock)')
assert.equal([...timerCallbacks.values()].filter((t) => t.interval === 20).length, 0, 'Compass anim timer must auto-stop after coast')

// INVALID reading holds last orientation
mockState.heading = 'INVALID'
globalThis.__compassCb()
assert.equal(tickSprites[0].props.angle, 30, 'INVALID heading must hold last orientation')

// 2. Verify every referenced PNG asset exists on disk
const assetPaths = new Set()
for (const w of createdWidgets) {
  for (const key of ['src', 'negative_image', 'dot_image', 'invalid_image', 'unit_en', 'unit_sc', 'unit_tc', 'imperial_unit_en', 'imperial_unit_sc', 'imperial_unit_tc', 'select_image', 'un_select_image', 'tips_BG']) {
    if (w.props[key]) assetPaths.add(w.props[key])
  }
  if (Array.isArray(w.props.optional_types)) {
    for (const ot of w.props.optional_types) if (ot.preview) assetPaths.add(ot.preview)
  }
  if (Array.isArray(w.props.font_array)) {
    for (const p of w.props.font_array) assetPaths.add(p)
  }
  if (Array.isArray(w.props.image_array)) {
    for (const p of w.props.image_array) assetPaths.add(p)
  }
}
for (const rel of assetPaths) {
  const full = path.join(ASSET_ROOT, rel)
  assert.ok(fs.existsSync(full), `Missing asset referenced by watchface: ${rel}`)
}

// 3. Simulate live sensor updates via WIDGET_DELEGATE resume_call
const delegate = createdWidgets.find((w) => w.widgetType === 'WIDGET_DELEGATE')
assert.ok(delegate, 'WIDGET_DELEGATE must be registered')

mockState.stress = 32
mockState.hrLast = 64
mockState.steps = 8940
mockState.battery = 18 // low battery test
mockState.altitude = 1240.4
delegate.props.resume_call()

const liveTexts = textValues()
assert.ok(liveTexts.includes('32'), 'Stress should update to 32')
assert.ok(liveTexts.includes('64 bpm'), 'Heart rate should update to 64 bpm')
assert.ok(liveTexts.includes('8,940'), 'Steps should format as 8,940')
assert.ok(liveTexts.includes('18%'), 'Battery should update to 18%')
assert.ok(liveTexts.includes('1,240 m'), 'Altitude should format as 1,240 m')

// 4. Verify interactive touch zones
const imgClicks = createdWidgets.filter((w) => w.widgetType === 'IMG_CLICK')
assert.ok(imgClicks.length >= 7, `Expected >= 7 native IMG_CLICK touch zones, found ${imgClicks.length}`)

const routerClickWidgets = createdWidgets.filter((w) => typeof w.listeners.CLICK_UP === 'function')
assert.equal(routerClickWidgets.length, 3, 'Expected 3 router click zones (Calendar + Altimeter + Settings)')
for (const rw of routerClickWidgets) rw.listeners.CLICK_UP()
assert.deepEqual(
  launchedApps.map((a) => a.appId),
  [9001, 9003, 9002],
  'Router click zones should launch Calendar, Altimeter, and Settings native apps'
)

// 5. Verify pause_call stops seconds timer and live HR listener
delegate.props.pause_call()
assert.equal(activeTimers, 0, 'Seconds timer must stop on pause_call')
assert.equal(activeListeners.hrCurrent, 0, 'Live HR listener must stop on pause_call')
assert.equal(compassRunning, 0, 'Compass must stop on pause_call')
assert.equal(activeListeners.compass, 0, 'Compass listener must be removed on pause_call')
delegate.props.resume_call()
assert.equal(compassRunning, 1, 'Compass must restart on resume_call')

// 6. Verify onDestroy cleans up ALL sensor listeners
watchfaceConfig.onDestroy()
for (const [k, count] of Object.entries(activeListeners)) {
  assert.equal(count, 0, `Sensor listener leak detected for ${k}: ${count}`)
}
assert.equal(activeTimers, 0, 'Timer leak detected after onDestroy')
assert.equal(compassRunning, 0, 'Compass must be stopped after onDestroy')

console.log(
  `ALL WATCHFACE RUNTIME CHECKS PASSED (${createdWidgets.length} widgets, ${assetPaths.size} verified assets, ${imgClicks.length + routerClickWidgets.length} interactive touch zones, 0 leaks)`
)
