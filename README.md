# ThroughTheMountains — v0.1

Watchface Zepp OS minimale ad alto contrasto per **Amazfit T-Rex 3 Pro 48mm** (display circolare AMOLED `480×480`, Zepp OS 5.0 / API Level `4.2`), progettata nello stile **`@isoipse_minimal_nero`**.

| Modalità Normale (`480×480`) | Always-On Display (`OPR < 4%`) |
| :---: | :---: |
| ![Normal Preview](docs/preview-normal.png) | ![AOD Preview](docs/preview-aod.png) |

---

## Installazione su Amazfit T-Rex 3 Pro 48mm (Developer Mode + QR Code)

### Scansiona il QR Code (`v0.1`)

<p align="center">
  <img src="docs/install-qr-v0.1.png" alt="ThroughTheMountains v0.1 Install QR Code" width="260" />
</p>

> **Payload codificato:** `zpkd1://raw.githubusercontent.com/itsAlan07/ThroughTheMountains/v0.1/dist/ThroughTheMountains-v0.1.zpk`
> (Pacchetto `.zpk` compilato con Zeus CLI `v1.10.3` / `zpm v3.5.0` per i `deviceSource` ufficiali del T-Rex 3 Pro 48mm: `10551552`, `10551553`, `10551555`.)

### Passaggi su Zepp App (Android / iOS)

1. **Abilita la Modalità Sviluppatore (Developer Mode)** nell'app **Zepp**:
   - Apri **Zepp App** sullo smartphone.
   - Vai su **Profilo → Impostazioni → Informazioni (About)**.
   - Tocca **7 volte** il logo Zepp finché non appare la conferma dell'attivazione della Developer Mode.
2. **Installa la watchface via QR Code**:
   - Torna su **Profilo → Amazfit T-Rex 3 Pro → Modalità Sviluppatore (Developer Mode)**.
   - Tocca **+** / **Scansiona (Scan)** in alto a destra.
   - Inquadra il QR code qui sopra (`docs/install-qr-v0.1.png`) oppure caricalo dalla galleria.
   - Attendi il download e il trasferimento Bluetooth sull'orologio: la watchface **ThroughTheMountains** si attiverà automaticamente.

### Alternative di installazione da PC (Zeus CLI)

Se preferisci servire il pacchetto dalla tua rete Wi-Fi locale (senza login Zepp) oppure generare un QR ufficiale Zepp Cloud (valido 7 giorni):

```bash
npm install -g @zeppos/zeus-cli

# Opzione A: QR locale sulla stessa rete Wi-Fi (nessun account Zepp richiesto)
zeus preview --local --target "Amazfit T-Rex 3 Pro (48mm)"

# Opzione B: QR ufficiale Zepp Cloud (valido 7 giorni, richiede login Zepp Open Platform)
zeus login
zeus preview --target "Amazfit T-Rex 3 Pro (48mm)"
```

---

## Stile Visivo (`@isoipse_minimal_nero`)

- **Sfondo & Topografia**: nero profondo `#050505` con isoipse alpine procedurali anti-aliased in `#1E2022` (e curve direttrici in `#282A2D`) confinate entro `r = 212.5 px`, lasciando una corona esterna dedicata (`r = 213..238 px`) in nero puro `#050505` priva di interferenze topografiche.
- **Ghiera Bussola Ultra-Minimal in Tempo Reale**:
  - Solo i 4 punti cardinali principali (**`N`** in `#E05A2B` più grande/marcato; **`E`**, **`S`**, **`W`** in bianco `#FFFFFF` ad alto contrasto) che orbitano lungo la corona nera restando **sempre dritti in verticale** (mai inclinati o capovolti).
  - Solo 4 tacche radiali pulite ogni `45°` (`45°`, `135°`, `225°`, `315°`) realizzate come sprite leggeri `20×20` al posto di una texture 480×480 a schermo intero (~68× meno carico GPU per frame), più triangolo fisso `#E05A2B` ben spaziato a ore 12 sopra l'arco `STRESS`.
  - Sensore `Compass` in `FREQ_MODE_HIGH` con lettura diretta e interpolazione reattiva a **50 FPS (`20 ms`)** sul percorso angolare più breve (avanza subito sul callback, resta attivo per ~400 ms di coasting e poi si mette a riposo a polso fermo; si arresta in AOD/pausa per risparmiare batteria).
- **Tipografia & Specularità Centrale**:
  - **Divisorio superiore (`y = 172`)**: la data compatta (es. `GIO 17 DIC`, **Space Grotesk Bold 700**) è centrata esattamente sulla linea orizzontale interrompendola con margini puliti.
  - **Orologio centrale**: cifre **`HH:MM` da `106 px`** in `#FFFFFF` (**Space Grotesk Bold 700**) affiancate dai secondi **`SS` da `36 px`** in `#E05A2B`.
  - **Divisorio inferiore (`y = 308`)**: l'**altitudine attuale** (icona montagna `#E05A2B` + metri in `#FFFFFF`, es. `1,240 m`, **JetBrains Mono Medium 500**) interrompe il divisorio inferiore in modo perfettamente speculare alla data.
- **AOD Essenziale a Basso Consumo**: sfondo nero puro `#000000`, zero secondi, zero bussola, cifre vuote da `106 px` ad alto contrasto (`#B4B4B4` con due punti tintati in tono ridotto sul tema attivo) verificate programmaticamente a **4.11% OPR** (`10:09`) e **5.14% OPR** nel caso peggiore (`88:88`) — ben al di sotto della soglia massima Zepp del `10%`.

---

## Personalizzazione Tema Colore (Direttamente sull'Orologio)

Tieni premuto sul quadrante del T-Rex 3 Pro e tocca **Personalizza / Modifica** (`WATCHFACE_EDIT_GROUP` nativo, `editable: 1` in `app.json`) per scegliere tra **6 palette colore** con anteprima immediata e salvataggio persistente (`PROP.CURRENT_TYPE`):

![Anteprima 6 temi colore](docs/preview-themes.png)

| # | Tema | Colore Accento | Elementi Dinamici |
| --- | --- | --- | --- |
| 1 | **Magma Orange** *(default)* | `#E05A2B` | `N` bussola, triangolo ore 12, dettagli divisori, archi Stress & Hybrid Charge, secondi `SS`, `:` orologio, `°`, icone di accento (termometro, max, alba, altitudine, distanza, cuore, batteria scarica) |
| 2 | **Tactical Green** | `#7AA84F` | Tutti gli elementi di accento |
| 3 | **Arctic Cyan** | `#00B8D4` | Tutti gli elementi di accento |
| 4 | **Solar Amber** | `#F5A623` | Tutti gli elementi di accento |
| 5 | **Stealth Red** | `#D93025` | Tutti gli elementi di accento |
| 6 | **Ice White / Monochrome** | `#CCCCCC` | Tutti gli elementi di accento |

Restano invariati su tutti i temi: sfondo nero `#050505`, isoipse `#1E2022`, ora principale `HH:MM`, data, etichette secondarie e punti cardinali `E`, `S`, `W` in bianco `#FFFFFF`.

---

## Sensori & Dati Reali Collegati (T-Rex 3 Pro 48mm)

| Blocco | Metrica | API / Sorgente Zepp OS | Fallback Primo Avvio |
| --- | --- | --- | --- |
| **Arco Superiore** | Livello Stress (0–100) + arco | `@zos/sensor` `Stress` + `ARC_PROGRESS` | `--` (arco a `0`) |
| **In alto a sinistra** | Temp. attuale + Min / Max | `TEXT_IMG` (`WEATHER_CURRENT`, `WEATHER_LOW`, `WEATHER_HIGH`) | `--` (gestisce °C/°F e negativi) |
| **In alto a destra** | Alba e Tramonto (`HH:MM`) | `TEXT_IMG` (`SUN_RISE`, `SUN_SET`) | `--:--` |
| **Centro** | Data + `HH:MM` + `SS` | `@zos/sensor` `Time` (12h/24h, lingua via `hmSetting.getLanguage()`) | `-- ---` |
| **Divisorio Inferiore** | Altitudine attuale (m) | `@zos/sensor` `Barometer` (`device:os.barometer`, `getAltitude()`) | `-- m` |
| **In basso a sinistra** | Distanza giornaliera + Passi | `TEXT_IMG` (`data_type.DISTANCE`, auto `km`/`mi`) + `@zos/sensor` `Step` | `-- km` / `--` |
| **In basso a destra** | Frequenza cardiaca + Batteria | `@zos/sensor` `HeartRate` (`getLast`/`onCurrentChange`) + `Battery` | `-- bpm` / `--%` (icona arancio `≤ 20%`) |
| **Arco Inferiore** | Hybrid Charge (0–100) + arco | `data_type.BIO_CHARGE` (risolto per-chiave da `@zos/ui` **o** `hmUI.data_type`, fallback `READINESS`) su `TEXT_IMG` + `IMG_LEVEL` (21 frame d'arco) | `--` |
| **Ghiera** | Bussola live reattiva | `@zos/sensor` `Compass` (`device:os.compass`, `FREQ_MODE_HIGH` + 50 FPS direct-read), 4 sprite tacche `20×20` + `N/E/S/W` dritti | Nord in alto |

> **Ottimizzazione batteria**: tramite `WIDGET_DELEGATE`, il timer dei secondi (`1 Hz`), il sensore/animazione della bussola (`Compass` + timer 50 FPS) e il listener continuo `HeartRate.onCurrentChange` vengono sospesi automaticamente in `pause_call` (schermo spento / AOD / cambio schermata) e tutti i listener (`Time`, `Stress`, `HeartRate`, `Step`, `Battery`, `Barometer`, `Compass`) vengono deregistati in `onDestroy()`.

---

## Azioni al Tocco (Elementi Cliccabili)

La tabella seguente documenta i target e gli App ID verificati per **Zepp OS 5.0 (API Level 4.2)** sul T-Rex 3 Pro (`watchface/actions.js`):

| Zona Toccabile | Meccanismo | Target / App ID | App Aperta sull'Orologio |
| --- | --- | --- | --- |
| **Arco Stress** | `IMG_CLICK` | `data_type.STRESS` | App Stress |
| **Blocco Temperatura** | `IMG_CLICK` | `data_type.WEATHER_CURRENT` | App Meteo |
| **Blocco Alba / Tramonto** | `IMG_CLICK` | `data_type.SUN_RISE` | App Sole & Luna / Meteo |
| **Data** | `@zos/router` `launchApp` | `SYSTEM_APP_CALENDAR` (`native: true`) | Calendario |
| **Orologio (`HH:MM`)** | `IMG_CLICK` | `data_type.ALARM_CLOCK` | Sveglie / Allarmi |
| **Altitudine** | `@zos/router` `launchApp` | `SYSTEM_APP_ALTIMETER` (fallback `SYSTEM_APP_COMPASS`) | Altimetro / Barometro |
| **Distanza & Passi** | `IMG_CLICK` | `data_type.STEP` | Attività / Dati Giornalieri |
| **Frequenza Cardiaca** | `IMG_CLICK` | `data_type.HEART` | Frequenza Cardiaca |
| **Batteria** | `@zos/router` `launchApp` | `SYSTEM_APP_SETTING` (fallback `data_type.BATTERY`) | Impostazioni / Batteria |
| **Arco Hybrid Charge** | `IMG_CLICK` | `data_type.BIO_CHARGE` (fallback `data_type.READINESS`) | HybridCharge / BioCharge |

---

## Struttura del Progetto

```text
ThroughTheMountains/
├── app.json                    # Manifest Zepp OS v3 (T-Rex 3 Pro 48mm, deviceSource 10551552/53/55)
├── app.js                      # Entry point applicazione
├── package.json                # Script NPM (assets, build, preview, qr)
├── watchface/
│   ├── index.js                # Entry point WatchFace (Normal, AOD, WIDGET_DELEGATE)
│   ├── zos-compat.js           # Bridge sicuro @zos/ui, @zos/sensor, @zos/router, hmSetting
│   ├── theme.js                # Palette @isoipse_minimal_nero, geometrie e hitbox
│   ├── metrics.generated.js    # Metriche glifi per kerning ottico dinamico
│   ├── sensors.js              # Controller sensori reali + cleanup batteria
│   └── actions.js              # Zone cliccabili + matrice supporto API T-Rex 3 Pro
├── assets/trex3pro-48mm/       # Asset nativi 480×480 (bg, icon 324×324, glifi, icone)
├── scripts/
│   ├── generate_assets.py      # Pipeline Python/Pillow (isoipse, ghiera, glifi, OPR AOD, preview)
│   ├── generate_qr.py          # Estrazione .zpk/.zab e generazione QR PNG
│   ├── test_watchface.mjs      # Test offline runtime (fallback, asset, touch, 0 memory leak)
│   ├── new_variant.py          # Scaffold di una nuova variante grafica in variants/<slug>/
│   └── build_variant.sh        # Pipeline one-shot: asset -> test -> zeus build -> .zab/.zpk + QR
├── docs/                       # Preview Normal/AOD/6 temi e QR Code installazione v0.1
├── dist/                       # Pacchetti compilati v0.1 (.zab e .zpk)
└── variants/                   # Eventuali fork grafiche indipendenti (ciascuna con appId e QR dedicati)
```

---

## Build da Sorgente & Creazione Varianti Grafiche

### Build one-shot della watchface principale
```bash
bash scripts/build_variant.sh
```

### Creare una nuova variante grafica (watchface separata sullo stesso orologio)
Ogni variante riusa l'intero motore collaudato (`zos-compat.js`, `sensors.js`, `actions.js`) ma vive isolata in `variants/<slug>/` con proprio **`appId` unico**, proprio `.zab`/`.zpk` e proprio **QR code**:

```bash
# 1. Crea la nuova variante clonando la base con appId e appName dedicati
python3 scripts/new_variant.py --slug alpine-hud --name "AlpineHUD" --app-id 1142300

# 2. Personalizza solo la grafica (variants/alpine-hud/watchface/theme.js e scripts/generate_assets.py)

# 3. Genera asset, testa, compila con Zeus CLI ed esporta .zab/.zpk + QR in un solo comando
bash scripts/build_variant.sh variants/alpine-hud
```

---

## Licenza

MIT
