# -*- mode: python ; coding: utf-8 -*-
# Spec de PyInstaller multiplataforma (Windows / macOS / Linux).
import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve()
IS_WIN = sys.platform.startswith('win')
IS_MAC = sys.platform == 'darwin'

datas = []
for rel, dst in [
    ('assets/icon.ico', 'assets'),
    ('legal', 'legal'),
    ('redist/vbcable', 'redist/vbcable'),
    ('redist/ffmpeg/bin', 'redist/ffmpeg/bin'),
    ('redist/ffmpeg/LICENSE.txt', 'redist/ffmpeg'),
]:
    p = ROOT / rel
    if p.exists():
        datas.append((str(p), dst))

# PortAudio (sounddevice): la librería viaja en _sounddevice_data junto a sounddevice.py
try:
    import sounddevice  # noqa
    sd_dir = Path(sounddevice.__file__).resolve().parent
    for cand in (sd_dir / '_sounddevice_data', sd_dir / 'sounddevice' / '_sounddevice_data'):
        if cand.is_dir():
            datas.append((str(cand), '_sounddevice_data'))
            break
except Exception:
    pass

hidden = [
    'PIL.ImageTk', 'PIL.ImageDraw', 'PIL.ImageFont', 'PIL._tkinter_finder',
    # bandeja del sistema (pystray) por plataforma
    'pystray._win32', 'pystray._darwin', 'pystray._xorg', 'pystray._gtk', 'pystray._appindicator',
    'pystray._base', 'pystray._util',
    # atajos globales (pynput) por plataforma
    'pynput.keyboard._win32', 'pynput.keyboard._darwin', 'pynput.keyboard._xorg',
    'pynput.keyboard._uinput', 'pynput.keyboard._dummy',
    'pynput.mouse._win32', 'pynput.mouse._darwin', 'pynput.mouse._xorg', 'pynput.mouse._dummy',
    'pynput._util.win32', 'pynput._util.darwin', 'pynput._util.xorg', 'pynput._util.uinput',
]

a = Analysis(
    ['run_risamic.py'],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    excludes=['cryptography', 'matplotlib', 'pandas', 'scipy', 'setuptools', 'pip', 'pydoc_data',
              'unittest', 'pytest'],
    noarchive=False,
    optimize=1,
)

# PyInstaller detecta como dependencias las DLL de FFmpeg que viajan en redist/ffmpeg/bin
# y las copia también en la raíz de _internal (duplicadas, ~157 MB). Las de la raíz se quitan:
# ffmpeg.exe las carga de su propia carpeta redist/ffmpeg/bin.
import re as _re
_ff_re = _re.compile(r'^(avcodec|avfilter|avformat|avdevice|avutil|swscale|swresample)-\d+\.dll$', _re.I)


def _is_root_ffmpeg_dup(entry):
    name = str(entry[0]).replace('\\', '/')
    return ('/' not in name) and bool(_ff_re.match(name))


a.binaries = [b for b in a.binaries if not _is_root_ffmpeg_dup(b)]

pyz = PYZ(a.pure)

# En Windows: icono y recursos de versión. (En macOS/Linux el icono va en el código.)
_icon = str(ROOT / 'assets' / 'icon.ico') if (IS_WIN and (ROOT / 'assets' / 'icon.ico').exists()) else None
_ver = str(ROOT / 'build' / 'version_info.txt') if (IS_WIN and (ROOT / 'build' / 'version_info.txt').exists()) else None

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='RisaMic',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=_icon,
    version=_ver,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='RisaMic',
)

if IS_MAC:
    app = BUNDLE(
        coll,
        name='RisaMic.app',
        bundle_identifier='io.github.gael1435.risamic',
        info_plist={
            'CFBundleShortVersionString': '1.0.0',
            'CFBundleVersion': '1.0.0',
            'NSHighResolutionCapable': True,
            'NSMicrophoneUsageDescription': 'RisaMic usa tu micrófono para mezclarlo con tus memes.',
            'LSMinimumSystemVersion': '11.0',
        },
    )
