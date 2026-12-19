# -*- coding: utf-8 -*-
"""Configuración persistente de RisaMic (JSON en %APPDATA%\\RisaMic\\config.json)."""
import json
import time

from .paths import DATA_DIR, CONFIG_PATH

DEFAULTS = {
    'version': 1,
    'lang': '',                 # 'es' / 'en' (vacío = preguntar la primera vez)
    'first_run': 0.0,           # marca de tiempo de la primera ejecución (inicio de la prueba)
    'onboarding_done': False,
    'mic_name': '',
    'mic_gain': 1.0,
    'meme_gain': 1.0,
    'mon_gain': 1.0,
    'overlap': False,
    'library_dir': '',          # vacío = carpeta predeterminada (~/Music/RisaMic)
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        if CONFIG_PATH.exists():
            data = json.loads(CONFIG_PATH.read_text(encoding='utf-8-sig'))
            if isinstance(data, dict):
                for k in cfg:
                    if k in data:
                        cfg[k] = data[k]
    except Exception:
        pass
    if not cfg.get('first_run'):
        cfg['first_run'] = time.time()
    return cfg


def save_config(cfg):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
    except Exception:
        pass


def detect_system_language():
    """Devuelve 'es' si Windows está en español; si no, 'en'."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
            loc = buf.value.lower()
            if loc.startswith('es'):
                return 'es'
            return 'en'
    except Exception:
        pass
    try:
        import locale
        lang = (locale.getlocale()[0] or locale.getdefaultlocale()[0] or '')
        return 'es' if lang.lower().startswith('es') else 'en'
    except Exception:
        return 'en'
