# RisaMic — Tus memes, por el micrófono

Aplicación **gratuita y de código abierto** (licencia MIT) para reproducir tus memes y efectos de sonido
como si salieran por tu micrófono: mezcla en tiempo real **tu voz + los sonidos que pulses** y lo envía a un
micrófono virtual, de modo que en Discord, WhatsApp, Meet o tus juegos te oigan a ti y a los memes a la vez.
Tú sigues oyendo los memes por tus audífonos (monitor local).

**Web:** https://gael1435.github.io/RisaMic/ · **Descargas:** pestaña *Releases* de este repositorio.

## Estado por plataforma

| Plataforma | Estado | Micrófono virtual |
|---|---|---|
| **Windows 10/11 x64** | ✅ Probado | VB-CABLE (el instalador lo incluye y el asistente lo instala con un clic) |
| **macOS** (Apple Silicon / Intel) | 🧪 Beta (compilado en CI, pendiente de probar en Mac real) | [BlackHole 2ch](https://existential.audio/blackhole/) (gratis y open source; `brew install blackhole-2ch`) |
| **Linux** (PipeWire / PulseAudio) | 🧪 Beta (compilado en CI, pendiente de probar en escritorio real) | Fuente virtual **«RisaMic»** creada automáticamente con `pactl` (`module-pipe-source`) |

## Características

- **Mezcla en vivo** de tu micrófono real + los sonidos, a 48 kHz en coma flotante, con búfer de 10 ms,
  compensación de deriva de reloj y reconexión en caliente si conectas/desconectas micrófono o audífonos.
- **Atajos globales**: `Ctrl+Alt+1…9` lanzan los 9 primeros sonidos y `Ctrl+Alt+0` detiene
  (en macOS también `⌘+Alt+1…9`; con `pynput` en macOS/Linux).
- **Sonido cuidado**: recorte automático de silencios inicial/final, normalización de pico, fundidos
  sin clics y limitador suave anti-clipping.
- **Formatos**: mp3, wav, ogg, opus, flac, m4a, aac, wma, mp4, webm, mkv, mov… (vía FFmpeg).
- **Biblioteca propia** en `~/Music/RisaMic` (los sonidos no vienen incluidos; en la app hay un acceso
  directo a MyInstants para descargar gratis y eres responsable de usar material con el que puedas).
- **Asistente inicial** con configuración por plataforma, prueba de sonido y textos legales.
- **Español e inglés**, bandeja del sistema, inicio con el sistema, instancia única.
- **Privacidad**: todo ocurre en tu PC. Ni tu voz ni tus audios se graban ni se envían a ningún servidor.

## Uso rápido

1. Descarga la versión de tu sistema desde *Releases* (o ejecuta desde el código, abajo).
2. Sigue el asistente: acepta los términos, instala el micrófono virtual si te falta y pulsa «Probar sonido».
3. Añade tus sonidos con «+ Agregar audios» o copiándolos en `~/Music/RisaMic`.
4. En Discord / WhatsApp / Meet / tu juego elige como micrófono el virtual:
   - Windows: `CABLE Output (VB-Audio Virtual Cable)` (RisaMic lo pone como predeterminado).
   - macOS: `BlackHole 2ch` (elíguelo a mano).
   - Linux: `RisaMic`.
   - Consejo en Discord: desactiva la *supresión de ruido* (Krisp) para que no recorte música y efectos.
5. Pulsa un sonido o usa `Ctrl+Alt+1…9`; `Ctrl+Alt+0` detiene. Deslizadores: **Tu voz**, **Memes** (lo que
   oyen los demás) y **Monitor** (lo que oyes tú).

## Ejecutar desde el código

Requisitos: Python 3.10+ (recomendado 3.11).

```powershell
python -m pip install sounddevice numpy pillow pystray pynput
python run_risamic.py                 # ejecutar la app
python run_risamic.py --selftest      # autoprueba de audio (decodificación, sonido -> micrófono virtual, micro)
```

Para leer mp3/m4a/etc. hace falta **ffmpeg** en el PATH (o empaquetado en `redist/ffmpeg/bin`):
`winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg` (macOS), `sudo apt install ffmpeg` (Linux).
Los `.wav` se leen sin ffmpeg.

Datos: configuración en `%APPDATA%\RisaMic` (Windows), `~/Library/Application Support/RisaMic` (macOS),
`~/.config/RisaMic` (Linux) — vía `RISAMIC_DATA` se puede aislar. Biblioteca en `~/Music/RisaMic`
(`RISAMIC_LIBRARY` la cambia).

## Compilar

```powershell
# Windows: icono -> autoprueba -> PyInstaller -> instalador Inno Setup
powershell -ExecutionPolicy Bypass -File build\build.ps1
# Empaquetado genérico (Windows/macOS/Linux):
python -m PyInstaller --noconfirm --clean RisaMic.spec
python build\package_artifact.py linux RisaMic-linux-x64.tar.gz   # o windows/macos
```

El **workflow de GitHub Actions** (`.github/workflows/build.yml`) compila en Windows, macOS y Linux en cada
tag `v*` o manualmente y adjunta los artefactos a la Release.

Para un build completo en Windows hacen falta además los binarios de terceros (no se versionan):
- `redist/ffmpeg/bin/`: FFmpeg LGPL shared de Windows x64 (builds de BtbN `ffmpeg-*-win64-lgpl-shared-*.zip`:
  `ffmpeg.exe` + DLLs) y `redist/ffmpeg/LICENSE.txt`.
- `redist/vbcable/`: paquete `VBCABLE_Driver_Pack45.zip` de www.vb-audio.com descomprimido (se redistribuye
  tal cual; ver `ATTRIBUTION.txt`).
- `tools/InnoSetup/`: Inno Setup 6 instalado ahí (`ISCC.exe`).

## Estructura

```
run_risamic.py          Lanzador / entry point de PyInstaller
RisaMic.spec            Spec de PyInstaller (multiplataforma)
risamic/
  __init__.py           Versión, nombre, URLs, flags de plataforma
  paths.py              Rutas de datos y recursos
  config.py             Configuración JSON + detección de idioma
  i18n.py               Textos ES/EN
  core.py               Motor de audio multiplataforma, dispositivos por SO, FFmpeg, icono, autostart, utilidades
  ui.py                 Interfaz tkinter: ventana principal, asistente inicial, acerca de
  __main__.py           Entrada, instancia única, autoprueba (--selftest), selector de idioma
assets/icon.ico         Icono
legal/                  Términos de uso y política de privacidad (ES/EN) + avisos de terceros
installer/RisaMic.iss   Script de Inno Setup para Windows (instalación por usuario, sin admin)
build/                  build.ps1, version_info.txt, package_artifact.py
website/index.html      Landing page (se publica con GitHub Pages desde /website)
.github/workflows/      CI: compilación en Windows, macOS y Linux + assets de Release
```

## Licencia y terceros

Código bajo **MIT** (ver `LICENSE`). Componentes de terceros: VB-CABLE (VB-Audio, donationware; se distribuye
tal cual con atribución), BlackHole 2ch (Existential Audio, GPL-3.0), FFmpeg (LGPL v3), Python, NumPy,
PortAudio/sounddevice, Pillow, pystray (LGPL), pynput (LGPL), Inno Setup. Detalles en
`legal/THIRD_PARTY_NOTICES.txt`.

## Hoja de ruta

Ver `ROADMAP.md`. Las ideas, errores y pruebas en macOS/Linux son bienvenidos en *Issues*.
