# -*- coding: utf-8 -*-
"""RisaMic — Tus memes, por el micrófono. Gratis y de código abierto (MIT)."""
import sys as _sys

__version__ = '1.0.0'
APP_NAME = 'RisaMic'
APP_ID = 'RisaMic'

IS_WIN = _sys.platform.startswith('win')
IS_MAC = _sys.platform == 'darwin'
IS_LINUX = _sys.platform.startswith('linux')

# Enlaces del proyecto
GITHUB_URL = 'https://github.com/Gael1435/RisaMic'
WEBSITE_URL = 'https://gael1435.github.io/RisaMic/'
SOUNDS_URL = 'https://www.myinstants.com/es/'
VBCABLE_URL = 'https://www.vb-cable.com'
BLACKHOLE_URL = 'https://existential.audio/blackhole/'

# URL de un JSON con {"version": "1.0.1", "url": "...", "notes": "..."} para avisar de updates.
# Déjalo vacío mientras no tengas servidor de actualizaciones.
UPDATE_URL = ''
