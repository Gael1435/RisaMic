# -*- coding: utf-8 -*-
"""Rutas de datos y recursos de RisaMic (compatible con ejecución desde código y desde .exe)."""
import os
import sys
from pathlib import Path

from . import APP_NAME


def data_dir():
    """Carpeta de datos del usuario (%APPDATA%\\RisaMic). RISAMIC_DATA la sobrescribe (pruebas)."""
    env = os.environ.get('RISAMIC_DATA')
    if env:
        return Path(env)
    base = os.environ.get('APPDATA') or str(Path.home() / 'AppData' / 'Roaming')
    return Path(base) / APP_NAME


def default_library_dir():
    """Carpeta de sonidos del usuario (~/Music/RisaMic). RISAMIC_LIBRARY la sobrescribe."""
    env = os.environ.get('RISAMIC_LIBRARY')
    if env:
        return Path(env)
    return Path.home() / 'Music' / APP_NAME


def resource_dir():
    """Directorio de recursos empaquetados (assets, legal, redist)."""
    if getattr(sys, 'frozen', False):
        return Path(getattr(sys, '_MEIPASS', Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def resource(*parts):
    return resource_dir().joinpath(*parts)


def app_dir():
    """Carpeta de la aplicación (donde está el .exe o el proyecto)."""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


DATA_DIR = data_dir()
CONFIG_PATH = DATA_DIR / 'config.json'
LICENSE_PATH = DATA_DIR / 'license.key'
