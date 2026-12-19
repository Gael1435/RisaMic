# -*- coding: utf-8 -*-
"""Textos de la interfaz de RisaMic en español e inglés."""

_LANG = 'es'

STRINGS = {
    'es': {
        # Cabecera
        'tagline': 'Tus memes, por el micrófono',
        'pill_connecting': '  ●  CONECTANDO…  ',
        'pill_live': '  ●  TRANSMITIENDO  ',
        'pill_offline': '  ●  SIN CONEXIÓN  ',
        'link_about': 'Acerca de',
        'link_quit': 'Salir',
        'lic_trial': 'Prueba: quedan %d días',
        'lic_trial_one': 'Prueba: queda 1 día',
        'lic_trial_today': 'Prueba: último día',
        'lic_active': 'Licencia activada ✓',
        'lic_activate': 'Activar licencia',
        'lic_sep': '  ·  ',
        # Controles
        'voice': 'Tu voz',
        'memes': 'Memes',
        'monitor': 'Monitor',
        'voice_on': '● Voz activa',
        'voice_muted': '○ Voz silenciada (solo memes)',
        'now_idle': '▶  Ahora: —',
        'now_prefix': '♪  Ahora: %s%s',
        'stop_btn': '■ Detener',
        'search_hint': 'Buscar meme…',
        'add_audio': '+ Agregar audios',
        'folder': 'Carpeta',
        'empty_title': 'Aún no hay sonidos.',
        'empty_hint': 'Pulsa «+ Agregar audios» o copia tus archivos\n(mp3, wav, ogg, m4a, mp4…) en la carpeta de sonidos.',
        'empty_link': '↓ Descargar sonidos gratis en MyInstants (myinstants.com)',
        'no_results': 'Ningún sonido coincide con la búsqueda.',
        'bad_file': '  ⚠  %s  (no se pudo leer)',
        'mic_label': 'Micrófono real:',
        'overlap': 'Superponer memes',
        'autostart': 'Iniciar con Windows',
        'hint_n': '%d sonido%s · Ctrl+Alt+1…9 para lanzar',
        'hint_folder': 'Carpeta: %s',
        'tip': 'En Discord, WhatsApp, Meet, juegos… elige como micrófono «CABLE Output (VB-Audio Virtual Cable)» '
               '(ya es el predeterminado). Mientras RisaMic esté abierto o en la bandeja, tu voz y los memes salen por ahí. '
               'Atajos: Ctrl+Alt+1…9 reproducen los primeros sonidos y Ctrl+Alt+0 detiene.',
        'tip_mac': 'En Discord, WhatsApp, Meet, juegos… elige como micrófono «BlackHole 2ch» (RisaMic envía tu voz y los memes a BlackHole 2ch). Mientras RisaMic esté abierto o en la barra de menús, tu voz y los memes salen por ahí. Atajos: Ctrl+Alt+1…9 (o ⌘+Alt+1…9) y Ctrl+Alt+0 para detener.',
        'tip_linux': 'En Discord, WhatsApp, Meet, juegos… elige como micrófono «RisaMic» (se crea automáticamente con PipeWire/PulseAudio). Mientras RisaMic esté abierto o en la bandeja, tu voz y los memes salen por ahí. Atajos: Ctrl+Alt+1…9 y Ctrl+Alt+0 para detener.',
        'about_credits': 'Gratis y de código abierto (licencia MIT). En Windows usa VB-CABLE de VB-Audio (www.vb-cable.com, donationware); en macOS, BlackHole 2ch de Existential Audio (software libre); en Linux, PipeWire/PulseAudio.',
        'ob_mac_ok': '✓ BlackHole 2ch está instalado. RisaMic enviará tu voz y los memes a BlackHole 2ch.',
        'ob_mac_missing': 'En macOS, RisaMic usa BlackHole 2ch como micrófono virtual (gratuito y de código abierto). Descárgalo o instálalo con Homebrew y pulsa «Comprobar de nuevo»:',
        'ob_mac_download': 'Descargar BlackHole…',
        'ob_mac_brew': 'Homebrew: brew install blackhole-2ch  ·  Descarga: existential.audio/blackhole',
        'ob_mac_hint': 'Después, en Discord u otras apps (o en Ajustes → Sonido → Entrada), elige «BlackHole 2ch» como micrófono: en macOS no se cambia solo el micrófono predeterminado.',
        'ob_mac_note': 'BlackHole 2ch es software libre de Existential Audio (existential.audio/blackhole).',
        'ob_linux_ok': '✓ RisaMic creará automáticamente el micrófono virtual «RisaMic» (PipeWire/PulseAudio).',
        'ob_linux_hint': 'Después, en Discord u otras apps (o en los ajustes de sonido), elige «RisaMic» como micrófono. Para leer mp3/m4a necesitas ffmpeg (por ejemplo: sudo apt install ffmpeg).',
        'ob_linux_missing': 'No se encontró «pactl» (PipeWire/PulseAudio). Instálalo (por ejemplo: sudo apt install pulseaudio-utils pipewire-pulse) y pulsa «Comprobar de nuevo».',
        'err_no_pactl': 'No se encontró «pactl», necesario para crear el micrófono virtual «RisaMic» con PipeWire/PulseAudio. Instálalo y pulsa Reintentar.',
        'banner_retry': '↻ Reintentar',
        # Diálogos
        'dlg_ok': 'Aceptar',
        'dlg_close': 'Cerrar',
        'add_title': 'Elegir audios',
        'add_filter': 'Audio o vídeo',
        'add_all': 'Todos los archivos',
        # Activación
        'act_title': 'Activar %s',
        'act_intro': 'Introduce tu clave de licencia de %s:',
        'act_key_hint': 'RSM-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX',
        'act_btn': 'Activar',
        'act_buy': 'Comprar licencia',
        'act_close': 'Cerrar',
        'act_quit': 'Salir',
        'act_bad': 'Clave no válida. Revisa que esté copiada completa.',
        'act_good': '¡Licencia activada! Gracias por apoyar %s.',
        'expired_title': 'Prueba finalizada',
        'expired_text': 'Tu periodo de prueba de %d días ha terminado.\nActiva una licencia para seguir usando %s.',
        'lang_title': 'Elegir idioma',
        'lang_prompt': 'Selecciona el idioma de la aplicación:',
        # Acerca de
        'about_title': 'Acerca de %s',
        'about_desc': 'Reproduce tus memes y efectos como si salieran por tu micrófono, mezclados con tu voz en tiempo real.',
        'about_vbcable': 'Incluye el instalador de VB-CABLE de VB-Audio (www.vb-cable.com), distribuido tal cual. '
                        'VB-CABLE es donationware: todas las aportaciones son bienvenidas.',
        'about_ffmpeg': 'Incluye FFmpeg (licencia LGPL v3) para decodificar audio.',
        'about_libs': 'Hecho con Python, NumPy, PortAudio/sounddevice, Pillow, pystray y pynput.',
        'about_view_eula': 'Ver EULA',
        'about_view_privacy': 'Ver privacidad',
        'about_website': 'Sitio web',
        'about_lang': 'Idioma:',
        'about_lang_note': '(se aplica al reiniciar)',
        'about_updates': 'Buscar actualizaciones',
        'about_up_to_date': 'Estás usando la última versión disponible (%s).',
        'about_update_available': 'Nueva versión disponible: %s',
        'about_updates_channel': 'Las actualizaciones se publican en tu tienda o en %s.',
        'about_check_error': 'No se pudo comprobar si hay actualizaciones (revisa tu conexión).',
        # Asistente inicial
        'ob_window_title': '%s — Configuración inicial',
        'ob_step': 'Paso %d de %d',
        'ob_welcome_title': 'Bienvenido a %s',
        'ob_welcome_text': 'Convierte cualquier sonido en tu micrófono: reproduce memes y efectos mientras hablas '
                           'y los demás te oirán a ti y a los memes a la vez, en Discord, WhatsApp, Meet o tus juegos.',
        'ob_eula_check': 'He leído y acepto los Términos de uso (EULA) y la Política de privacidad.',
        'ob_next': 'Continuar →',
        'ob_back': '← Atrás',
        'ob_finish': '¡Empezar a usar %s!',
        'ob_audio_title': 'Cable de audio virtual',
        'ob_cable_ok': '✓ El cable de audio virtual (VB-CABLE) está instalado y funcionando.',
        'ob_cable_missing': 'RisaMic necesita VB-CABLE para enviar tu voz y los memes como si salieran de tu micrófono. '
                            'Es gratuito (donationware) de VB-Audio (www.vb-cable.com). Puedes instalarlo ahora con un clic:',
        'ob_install_cable': 'Instalar VB-CABLE…',
        'ob_installing': 'Instalando VB-CABLE… acepta el aviso de Windows si aparece.',
        'ob_recheck': '↻ Comprobar de nuevo',
        'ob_install_fail': 'No se pudo lanzar el instalador de VB-CABLE. Descárgalo en www.vb-cable.com e inténtalo de nuevo.',
        'ob_install_done': '✓ VB-CABLE se instaló correctamente.',
        'ob_test_sound': '♪ Probar sonido',
        'ob_cable_note': 'El instalador de VB-CABLE se incluye tal cual, con su atribución a VB-Audio (www.vb-cable.com). '
                         'VB-CABLE es donationware: si te resulta útil, apóyalos con una donación.',
        'ob_discord_hint': 'Después, en Discord u otras apps, elige «CABLE Output (VB-Audio Virtual Cable)» como micrófono: '
                           'RisaMic lo selecciona automáticamente como predeterminado.',
        'ob_no_cable_warn': 'Puedes continuar e instalarlo más tarde; RisaMic te lo recordará.',
        'ob_done_title': 'Todo listo',
        'ob_done_text': 'Añade tus sonidos con «+ Agregar audios» o copiándolos en la carpeta de sonidos. '
                        'Pulsa un sonido o usa los atajos globales Ctrl+Alt+1…9 (Ctrl+Alt+0 detiene), '
                        'incluso mientras juegas o estás en una llamada.',
        'ob_done_tip': 'Recuerda: si cierras la ventana, RisaMic sigue en la bandeja del sistema. '
                       'Mientras esté abierto, tu micrófono real se transmite a través de él.',
        'ob_open_folder': 'Abrir carpeta de sonidos',
        # Errores
        'err_no_cable': 'No se encontró «CABLE Input (VB-Audio Virtual Cable)». Instala VB-CABLE y pulsa Reintentar.',
        'err_engine': 'No se pudo iniciar el audio: %s',
        'err_decode': 'No se pudo reproducir «%s»: %s',
        'err_no_ffmpeg': 'Falta ffmpeg para leer este formato.',
        'err_autostart': 'No se pudo cambiar el inicio con Windows: %s',
        # Bandeja
        'tray_open': 'Abrir %s',
        'tray_stop': 'Detener sonidos',
        'tray_quit': 'Salir',
        'tray_tip': '%s — micrófono virtual activo',
        'tray_notify': 'RisaMic sigue activo en segundo plano: tu voz y los memes continúan saliendo por el micrófono virtual. '
                       'Haz clic en este icono para volver a abrirlo.',
    },
    'en': {
        'tagline': 'Your memes, through your mic',
        'pill_connecting': '  ●  CONNECTING…  ',
        'pill_live': '  ●  LIVE  ',
        'pill_offline': '  ●  OFFLINE  ',
        'link_about': 'About',
        'link_quit': 'Quit',
        'lic_trial': 'Trial: %d days left',
        'lic_trial_one': 'Trial: 1 day left',
        'lic_trial_today': 'Trial: last day',
        'lic_active': 'License activated ✓',
        'lic_activate': 'Activate license',
        'lic_sep': '  ·  ',
        'voice': 'Your voice',
        'memes': 'Memes',
        'monitor': 'Monitor',
        'voice_on': '● Voice on',
        'voice_muted': '○ Voice muted (memes only)',
        'now_idle': '▶  Now: —',
        'now_prefix': '♪  Now: %s%s',
        'stop_btn': '■ Stop',
        'search_hint': 'Search meme…',
        'add_audio': '+ Add audio',
        'folder': 'Folder',
        'empty_title': 'No sounds yet.',
        'empty_hint': 'Click «+ Add audio» or copy your files\n(mp3, wav, ogg, m4a, mp4…) into the sounds folder.',
        'empty_link': '↓ Download free sounds at MyInstants (myinstants.com)',
        'no_results': 'No sounds match your search.',
        'bad_file': '  ⚠  %s  (could not read)',
        'mic_label': 'Real microphone:',
        'overlap': 'Overlap memes',
        'autostart': 'Start with Windows',
        'hint_n': '%d sound%s · Ctrl+Alt+1…9 to trigger',
        'hint_folder': 'Folder: %s',
        'tip': 'In Discord, WhatsApp, Meet, games… pick «CABLE Output (VB-Audio Virtual Cable)» as your microphone '
               '(it is already the default). While RisaMic is open or in the tray, your voice and memes go through it. '
               'Hotkeys: Ctrl+Alt+1…9 play the first sounds and Ctrl+Alt+0 stops.',
        'tip_mac': 'In Discord, WhatsApp, Meet, games… pick «BlackHole 2ch» as your microphone (RisaMic sends your voice and memes to BlackHole 2ch). While RisaMic is open or in the menu bar, your voice and memes go through it. Hotkeys: Ctrl+Alt+1…9 (or ⌘+Alt+1…9) and Ctrl+Alt+0 to stop.',
        'tip_linux': 'In Discord, WhatsApp, Meet, games… pick «RisaMic» as your microphone (created automatically with PipeWire/PulseAudio). While RisaMic is open or in the tray, your voice and memes go through it. Hotkeys: Ctrl+Alt+1…9 and Ctrl+Alt+0 to stop.',
        'about_credits': 'Free and open source (MIT license). On Windows it uses VB-CABLE by VB-Audio (www.vb-cable.com, donationware); on macOS, BlackHole 2ch by Existential Audio (free software); on Linux, PipeWire/PulseAudio.',
        'ob_mac_ok': '✓ BlackHole 2ch is installed. RisaMic will send your voice and memes to BlackHole 2ch.',
        'ob_mac_missing': 'On macOS, RisaMic uses BlackHole 2ch as the virtual microphone (free and open source). Download it or install it with Homebrew and click «Check again»:',
        'ob_mac_download': 'Download BlackHole…',
        'ob_mac_brew': 'Homebrew: brew install blackhole-2ch  ·  Download: existential.audio/blackhole',
        'ob_mac_hint': 'Then, in Discord or other apps (or in System Settings → Sound → Input), choose «BlackHole 2ch» as your microphone: macOS does not switch the default microphone automatically.',
        'ob_mac_note': 'BlackHole 2ch is free software by Existential Audio (existential.audio/blackhole).',
        'ob_linux_ok': '✓ RisaMic will create the virtual microphone «RisaMic» automatically (PipeWire/PulseAudio).',
        'ob_linux_hint': 'Then, in Discord or other apps (or in your sound settings), choose «RisaMic» as your microphone. To read mp3/m4a you need ffmpeg (e.g. sudo apt install ffmpeg).',
        'ob_linux_missing': '«pactl» (PipeWire/PulseAudio) was not found. Install it (e.g. sudo apt install pulseaudio-utils pipewire-pulse) and click «Check again».',
        'err_no_pactl': '«pactl» was not found; it is needed to create the «RisaMic» virtual microphone with PipeWire/PulseAudio. Install it and click Retry.',
        'banner_retry': '↻ Retry',
        'dlg_ok': 'OK',
        'dlg_close': 'Close',
        'add_title': 'Choose audio files',
        'add_filter': 'Audio or video',
        'add_all': 'All files',
        'act_title': 'Activate %s',
        'act_intro': 'Enter your %s license key:',
        'act_key_hint': 'RSM-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX',
        'act_btn': 'Activate',
        'act_buy': 'Buy license',
        'act_close': 'Close',
        'act_quit': 'Quit',
        'act_bad': 'Invalid key. Check that it is copied in full.',
        'act_good': 'License activated! Thanks for supporting %s.',
        'expired_title': 'Trial ended',
        'expired_text': 'Your %d-day trial has ended.\nActivate a license to keep using %s.',
        'lang_title': 'Choose language',
        'lang_prompt': 'Select the application language:',
        'about_title': 'About %s',
        'about_desc': 'Play your memes and effects as if they came through your microphone, mixed with your voice in real time.',
        'about_vbcable': 'Includes the VB-CABLE installer by VB-Audio (www.vb-cable.com), distributed as-is. '
                        'VB-CABLE is donationware: all contributions are welcome.',
        'about_ffmpeg': 'Includes FFmpeg (LGPL v3 license) for audio decoding.',
        'about_libs': 'Built with Python, NumPy, PortAudio/sounddevice, Pillow, pystray and pynput.',
        'about_view_eula': 'View EULA',
        'about_view_privacy': 'View privacy',
        'about_website': 'Website',
        'about_lang': 'Language:',
        'about_lang_note': '(applies after restart)',
        'about_updates': 'Check for updates',
        'about_up_to_date': 'You are using the latest available version (%s).',
        'about_update_available': 'New version available: %s',
        'about_updates_channel': 'Updates are published on your store or at %s.',
        'about_check_error': 'Could not check for updates (check your connection).',
        'ob_window_title': '%s — First-time setup',
        'ob_step': 'Step %d of %d',
        'ob_welcome_title': 'Welcome to %s',
        'ob_welcome_text': 'Turn any sound into your microphone: play memes and effects while you talk '
                           'and others will hear both you and the memes at once, on Discord, WhatsApp, Meet or your games.',
        'ob_eula_check': 'I have read and accept the Terms of Use (EULA) and the Privacy Policy.',
        'ob_next': 'Continue →',
        'ob_back': '← Back',
        'ob_finish': 'Start using %s!',
        'ob_audio_title': 'Virtual audio cable',
        'ob_cable_ok': '✓ The virtual audio cable (VB-CABLE) is installed and working.',
        'ob_cable_missing': 'RisaMic needs VB-CABLE to send your voice and memes as if they came from your microphone. '
                            'It is free (donationware) by VB-Audio (www.vb-cable.com). You can install it now with one click:',
        'ob_install_cable': 'Install VB-CABLE…',
        'ob_installing': 'Installing VB-CABLE… accept the Windows prompt if it appears.',
        'ob_recheck': '↻ Check again',
        'ob_install_fail': 'Could not launch the VB-CABLE installer. Download it from www.vb-cable.com and try again.',
        'ob_install_done': '✓ VB-CABLE was installed successfully.',
        'ob_test_sound': '♪ Test sound',
        'ob_cable_note': 'The VB-CABLE installer is bundled as-is with attribution to VB-Audio (www.vb-cable.com). '
                         'VB-CABLE is donationware: if you find it useful, please support them with a donation.',
        'ob_discord_hint': 'Then, in Discord or other apps, choose «CABLE Output (VB-Audio Virtual Cable)» as your microphone: '
                           'RisaMic selects it automatically as the default.',
        'ob_no_cable_warn': 'You can continue and install it later; RisaMic will remind you.',
        'ob_done_title': 'All set',
        'ob_done_text': 'Add your sounds with «+ Add audio» or by copying them into the sounds folder. '
                        'Click a sound or use the global hotkeys Ctrl+Alt+1…9 (Ctrl+Alt+0 stops), '
                        'even while gaming or in a call.',
        'ob_done_tip': 'Remember: if you close the window, RisaMic stays in the system tray. '
                       'While it is running, your real microphone is passed through.',
        'ob_open_folder': 'Open sounds folder',
        'err_no_cable': '«CABLE Input (VB-Audio Virtual Cable)» was not found. Install VB-CABLE and click Retry.',
        'err_engine': 'Could not start audio: %s',
        'err_decode': 'Could not play «%s»: %s',
        'err_no_ffmpeg': 'ffmpeg is missing to read this format.',
        'err_autostart': 'Could not change Start with Windows: %s',
        'tray_open': 'Open %s',
        'tray_stop': 'Stop sounds',
        'tray_quit': 'Quit',
        'tray_tip': '%s — virtual mic active',
        'tray_notify': 'RisaMic keeps running in the background: your voice and memes are still going through the virtual microphone. '
                       'Click this icon to reopen it.',
    },
}


def set_lang(lang):
    global _LANG
    _LANG = 'en' if str(lang).lower().startswith('en') else 'es'


def get_lang():
    return _LANG


def tr(key, *args):
    table = STRINGS.get(_LANG) or STRINGS['es']
    s = table.get(key)
    if s is None:
        s = STRINGS['es'].get(key, key)
    if args:
        try:
            return s % args
        except Exception:
            return s
    return s
