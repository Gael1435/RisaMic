# -*- coding: utf-8 -*-
"""Punto de entrada de RisaMic (gratis y de código abierto, multiplataforma)."""
import os
import sys
import time
import tempfile
import ctypes

from . import __version__, APP_NAME, IS_WIN, IS_MAC, IS_LINUX

_SINGLE_MUTEX = None
_SINGLE_LOCK_FILE = None


def _already_running():
    """Instancia única: si RisaMic ya está abierto, intenta restaurar su ventana y sale."""
    global _SINGLE_MUTEX, _SINGLE_LOCK_FILE
    try:
        if IS_WIN:
            from ctypes import wintypes
            k32 = ctypes.windll.kernel32
            k32.CreateMutexW.restype = wintypes.HANDLE
            k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
            _SINGLE_MUTEX = k32.CreateMutexW(None, False, 'Local\\RisaMic_SingleInstance_v1')
            if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
                u = ctypes.windll.user32
                hwnd = u.FindWindowW(None, APP_NAME)
                if hwnd:
                    u.ShowWindow(hwnd, 9)  # SW_RESTORE
                    u.SetForegroundWindow(hwnd)
                return True
            return False
        # macOS / Linux: cerrojo con fcntl sobre un archivo en la carpeta temporal
        import fcntl
        path = os.path.join(tempfile.gettempdir(), 'risamic_single.lock')
        f = open(path, 'a+')
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception:
            f.close()
            return True
        _SINGLE_LOCK_FILE = f  # se mantiene abierto mientras viva el proceso
        return False
    except Exception:
        return False


def run_selftest(argv):
    """Autoprueba sin interfaz: decodificación (ffmpeg + recorte + normalización), sonido -> micrófono virtual
    y micro -> micrófono virtual (cuando la plataforma permite medirlo).

    Uso: RisaMic --selftest [--selftest-out salida.txt]
    """
    import numpy as np
    import sounddevice as sd
    from .core import decode_audio, find_ffmpeg, resolve_devices, MemeEngine, SR, cable_info_ok

    lines = []

    def log(msg):
        lines.append(str(msg))

    out_path = None
    if '--selftest-out' in argv:
        try:
            out_path = argv[argv.index('--selftest-out') + 1]
        except Exception:
            out_path = None
    ok = True
    eng = None
    try:
        log('version=%s' % __version__)
        log('platform=%s' % sys.platform)
        log('ffmpeg=%s' % find_ffmpeg())
        info = resolve_devices()
        log('devices=%r' % (info,))
        if not cable_info_ok(info):
            log('FAIL: microfono virtual no disponible en esta plataforma')
            ok = False
        else:
            # 1) WAV con silencios -> decodificar (prueba ffmpeg + recorte + normalización + fundidos)
            import wave
            from pathlib import Path
            tmpwav = Path(tempfile.gettempdir()) / 'risamic_selftest.wav'
            sr_w = 48000
            total = int(1.6 * sr_w)
            tone = (0.25 * np.sin(2 * np.pi * 440.0 * np.arange(int(0.6 * sr_w)) / sr_w)).astype(np.float32)
            sig = np.zeros(total, dtype=np.float32)
            start = int(0.45 * sr_w)
            sig[start:start + len(tone)] = tone
            pcm = (np.clip(sig, -1, 1) * 32767).astype('<i2')
            with wave.open(str(tmpwav), 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr_w)
                wf.writeframes(pcm.tobytes())
            data = decode_audio(tmpwav)
            dur = data.shape[0] / SR
            peak = float(np.max(np.abs(data)))
            log('decode: dur=%.3fs peak=%.3f' % (dur, peak))
            if not (0.55 <= dur <= 0.85 and 0.85 <= peak <= 0.92):
                ok = False
                log('FAIL: recorte/normalizacion inesperados')
            else:
                log('PASS: recorte de silencio + normalizacion OK')
            try:
                tmpwav.unlink()
            except Exception:
                pass
            # 2) reproducir el tono y comprobarlo en la salida virtual
            eng = MemeEngine(info['mic'], info['cable'], info['monitor'], linux_fifo=info.get('linux_fifo'))
            eng.start()
            time.sleep(0.4)
            if info.get('cable_output') is not None:
                rec = []

                def rcb(indata, frames, t, status):
                    rec.append(indata.copy())

                rs = sd.InputStream(device=info['cable_output'], samplerate=SR, channels=2, dtype='float32',
                                    blocksize=480, latency='low', callback=rcb)
                rs.start()
                time.sleep(0.25)
                eng.play(Path('test'), 'test', data, overlap=False)
                time.sleep(1.4)
                rs.stop()
                rs.close()
                arr = np.concatenate(rec, axis=0) if rec else np.zeros((1, 2), np.float32)
                win = SR // 4
                rms_list = [float(np.sqrt(np.mean(arr[i:i + win] ** 2))) for i in range(0, max(1, arr.shape[0] - win), win)]
                mx = max(rms_list) if rms_list else 0.0
                log('meme->cable: max_rms_0.25s=%.3f' % mx)
                if mx < 0.15:
                    ok = False
                    log('FAIL: el sonido no llego al microfono virtual')
                else:
                    log('PASS: sonido -> microfono virtual OK')
            else:
                eng.play(Path('test'), 'test', data, overlap=False)
                mx = 0.0
                t_end = time.time() + 1.2
                while time.time() < t_end:
                    mx = max(mx, float(eng.out_peak))
                    time.sleep(0.02)
                log('meme->virtual(fifo): max_peak=%.3f' % mx)
                if mx < 0.15:
                    ok = False
                    log('FAIL: el motor no genero la mezcla')
                else:
                    log('PASS: mezcla generada para la fuente virtual OK')
            # 3) passthrough del microfono (si hay microfono y forma de medirlo)
            if info['mic'] is None:
                log('WARN: sin microfono fisico conectado; se omite la prueba de passthrough')
            elif info.get('cable_output') is not None:
                rec2 = []

                def rcb2(indata, frames, t, status):
                    rec2.append(indata.copy())

                rs2 = sd.InputStream(device=info['cable_output'], samplerate=SR, channels=2, dtype='float32',
                                     blocksize=480, latency='low', callback=rcb2)
                rs2.start()
                mic_cap = sd.rec(int(SR * 1.2), samplerate=SR, channels=2, dtype='float32', device=info['mic'], blocking=True)
                rs2.stop()
                rs2.close()
                out_arr = np.concatenate(rec2, axis=0) if rec2 else np.zeros((1, 2), np.float32)
                r_o = float(np.sqrt(np.mean(out_arr[:, 0] ** 2)))
                r_m = float(np.sqrt(np.mean(mic_cap[:, 0] ** 2)))
                log('mic->cable: rms_cable=%.5f rms_mic=%.5f' % (r_o, r_m))
                if r_m > 1e-6 and 0.4 < (r_o / r_m) < 2.2:
                    log('PASS: microfono -> cable OK')
                elif r_m <= 1e-6:
                    log('WARN: micro sin senal (silencio)')
                else:
                    ok = False
                    log('FAIL: passthrough del micro no coincide')
            else:
                log('SKIP: passthrough del micro no medible en esta plataforma')
            log('stats=%r' % (eng.stats(),))
            eng.stop()
            eng = None
    except Exception:
        import traceback
        log('EXCEPTION: ' + traceback.format_exc())
        ok = False
        if eng is not None:
            try:
                eng.stop()
            except Exception:
                pass
    log('RESULT=' + ('PASS' if ok else 'FAIL'))
    text = '\n'.join(lines)
    if out_path:
        try:
            from pathlib import Path as _P
            _P(out_path).write_text(text, encoding='utf-8')
        except Exception:
            pass
    try:
        print(text)
    except Exception:
        pass
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--selftest' in argv:
        return run_selftest(argv)
    if '--make-icon' in argv:
        from .core import make_icon_file
        print(make_icon_file())
        return 0
    if '--version' in argv:
        try:
            print('%s %s' % (APP_NAME, __version__))
        except Exception:
            pass
        return 0

    if _already_running():
        return 0

    from .core import enable_dpi, make_icon_image
    from .i18n import set_lang, tr
    from .config import load_config, save_config, detect_system_language
    from .paths import DATA_DIR, resource
    enable_dpi()
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    cfg = load_config()

    def _set_icon(win):
        try:
            ico = resource('assets', 'icon.ico')
            if IS_WIN and ico.exists():
                win.iconbitmap(str(ico))
        except Exception:
            pass
        try:
            from PIL import ImageTk
            win._risamic_icon = ImageTk.PhotoImage(make_icon_image(64))
            win.iconphoto(True, win._risamic_icon)
        except Exception:
            pass

    # Idioma: la primera vez se pregunta
    if not cfg.get('lang'):
        import tkinter as tk
        from .ui import LanguageChooser
        r0 = tk.Tk()
        r0.withdraw()
        _set_icon(r0)
        dlg = LanguageChooser(r0)
        lang = dlg.choice or detect_system_language()
        try:
            r0.destroy()
        except Exception:
            pass
        cfg['lang'] = lang
        save_config(cfg)
    set_lang(cfg['lang'])

    import gc
    import tkinter as tk
    gc.collect()
    try:
        gc.freeze()
    except Exception:
        pass
    gc.set_threshold(30000, 50, 50)

    root = tk.Tk()
    root.withdraw()
    from .ui import RisaMicApp

    app = RisaMicApp(root, cfg)
    save_config(cfg)

    root.deiconify()
    if not cfg.get('onboarding_done'):
        root.after(450, app.start_onboarding)
    try:
        root.mainloop()
    finally:
        try:
            app.quit_app()
        except Exception:
            pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
