# -*- coding: utf-8 -*-
"""Núcleo de RisaMic: decodificación, dispositivos, motor de audio, icono y utilidades del sistema.

Multiplataforma (Windows / macOS / Linux):
  - Windows: micrófono virtual VB-CABLE (CABLE Input -> CABLE Output).
  - macOS: micrófono virtual BlackHole 2ch (dispositivo de Core Audio).
  - Linux: fuente virtual «RisaMic» creada automáticamente con PipeWire/PulseAudio (module-pipe-source);
    el motor escribe la mezcla en un FIFO que alimenta ese micrófono.
"""
import os
import sys
import glob
import json
import time
import shutil
import ctypes
import tempfile
import threading
import subprocess
from pathlib import Path

import numpy as np

from . import APP_NAME, IS_WIN, IS_MAC, IS_LINUX
from .paths import resource

SR = 48000
CHANNELS = 2
BLOCK = 480                      # 10 ms por bloque
RING = 8192                      # frames del búfer circular del micrófono (~170 ms)
PREFILL = 960                    # colchón inicial del búfer del micrófono (20 ms)
MAX_RING = PREFILL + 480 + 960   # si el búfer supera esto, se descarta exceso (deriva de reloj)

AUDIO_EXTS = {'.mp3', '.wav', '.ogg', '.oga', '.opus', '.flac', '.m4a', '.aac',
              '.wma', '.mp4', '.webm', '.mkv', '.mov', '.aiff', '.aif'}
CREATE_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


class MissingFFmpegError(RuntimeError):
    pass


def find_ffmpeg():
    """Busca ffmpeg: primero el empaquetado con la app, luego el del sistema."""
    cand = resource('redist', 'ffmpeg', 'bin', 'ffmpeg.exe' if IS_WIN else 'ffmpeg')
    try:
        if cand.exists():
            return str(cand)
    except Exception:
        pass
    p = shutil.which('ffmpeg')
    if p:
        return p
    if IS_WIN:
        local = os.environ.get('LOCALAPPDATA', '')
        pats = [
            os.path.join(local, 'Microsoft', 'WinGet', 'Packages', 'Gyan.FFmpeg*', '**', 'bin', 'ffmpeg.exe'),
            r'C:\ffmpeg\bin\ffmpeg.exe',
            r'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
        ]
        for pat in pats:
            for c in glob.glob(pat, recursive=True):
                if os.path.isfile(c):
                    return c
    return None


def decode_audio(path):
    """Decodifica cualquier audio/vídeo a float32 estéreo 48 kHz.

    - Recorta el silencio inicial y final (así los memes suenan al instante).
    - Normaliza el pico al 90 % para que todos suenen a un volumen parecido.
    - Aplica fundidos muy cortos (5 ms / 15 ms) para evitar clics.
    """
    ff = find_ffmpeg()
    if not ff:
        raise MissingFFmpegError('ffmpeg no encontrado')
    cmd = [ff, '-v', 'error', '-nostdin', '-i', str(path), '-vn', '-f', 'f32le',
           '-acodec', 'pcm_f32le', '-ac', '2', '-ar', str(SR), '-']
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         creationflags=CREATE_NO_WINDOW)
    if res.returncode != 0 or not res.stdout:
        raise RuntimeError(res.stderr.decode('utf-8', 'replace').strip()[:300] or 'archivo de audio no válido')
    data = np.frombuffer(res.stdout, dtype=np.float32).reshape(-1, 2).astype(np.float32, copy=True)
    if data.shape[0] == 0:
        raise RuntimeError('El archivo está vacío.')
    # 1) recortar silencio inicial / final (-50 dBFS)
    mag = np.max(np.abs(data), axis=1)
    nz = np.flatnonzero(mag > 10 ** (-50 / 20.0))
    if nz.size:
        start = max(0, int(nz[0]) - int(0.03 * SR))
        end = min(data.shape[0], int(nz[-1]) + int(0.06 * SR) + 1)
        if end - start >= int(0.05 * SR) or start == 0:
            data = data[start:end]
    data = np.ascontiguousarray(data)
    # 2) normalizar pico
    peak = float(np.max(np.abs(data)))
    if peak > 1e-4:
        data *= (0.9 / peak)
    # 3) fundidos
    n = data.shape[0]
    fi = min(int(0.005 * SR), n // 4)
    fo = min(int(0.015 * SR), n // 4)
    if fi > 1:
        ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        data[:fi] *= ramp
    if fo > 1:
        ramp = np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
        data[-fo:] *= ramp
    return data


# --------------------------------------------------------------------------- #
#  Dispositivos (host API por defecto: WASAPI en Windows, Core Audio en macOS, ALSA en Linux)
# --------------------------------------------------------------------------- #
def _host_devices():
    import sounddevice as sd
    hostapis = sd.query_hostapis()
    idx = None
    if IS_WIN:
        idx = next((i for i, h in enumerate(hostapis) if h.get('name') == 'Windows WASAPI'), None)
    else:
        try:
            idx = int(sd.default.hostapi)
        except Exception:
            idx = None
        if idx is None or not (0 <= idx < len(hostapis)):
            for name_part in ('Core Audio', 'ALSA', 'PulseAudio', 'JACK'):
                idx = next((i for i, h in enumerate(hostapis) if name_part.lower() in h.get('name', '').lower()), None)
                if idx is not None:
                    break
    return [d for d in sd.query_devices() if d['hostapi'] == idx]


def _is_cable_name(name):
    nl = name.lower()
    return ('vb-audio' in nl or 'cable input' in nl or 'cable output' in nl
            or 'blackhole' in nl or nl.startswith('risamic'))


def list_real_mics():
    res = []
    for d in _host_devices():
        if d['max_input_channels'] <= 0:
            continue
        n = d['name']
        nl = n.lower()
        if 'cable output' in nl or 'mezcla' in nl or 'stereo mix' in nl or 'asignador' in nl or 'primary' in nl:
            continue
        if _is_cable_name(n):
            continue
        res.append((int(d['index']), n))
    return res


def cable_info_ok(info):
    """¿Está listo el micrófono virtual en esta plataforma?"""
    if not info:
        return False
    if info.get('linux_mode'):
        return bool(info.get('linux_pactl'))
    return info.get('cable') is not None


def resolve_devices(preferred_mic_name=''):
    import sounddevice as sd
    devs = _host_devices()
    info = {'cable': None, 'cable_name': None, 'cable_output': None, 'monitor': None,
            'monitor_name': None, 'mic': None, 'mic_name': None,
            'linux_mode': False, 'linux_pactl': False, 'linux_fifo': None}
    default_in = default_out = None
    try:
        di, do = sd.default.device
        default_in = int(di) if di is not None and int(di) >= 0 else None
        default_out = int(do) if do is not None and int(do) >= 0 else None
    except Exception:
        pass

    if IS_LINUX:
        info['linux_mode'] = True
        info['linux_pactl'] = shutil.which('pactl') is not None
        info['cable_name'] = 'RisaMic'
        info['linux_fifo'] = str(Path(tempfile.gettempdir()) / 'risamic_mic.pipe')
        outs = [d for d in devs if d['max_output_channels'] > 0 and not _is_cable_name(d['name'])]
        ins = [d for d in devs if d['max_input_channels'] > 0 and not _is_cable_name(d['name'])]
        monitor = next((d for d in outs if int(d['index']) == default_out), None) or (outs[0] if outs else None)
        mic = next((d for d in ins if int(d['index']) == default_in), None) or (ins[0] if ins else None)
        if preferred_mic_name:
            for d in ins:
                if d['name'] == preferred_mic_name:
                    mic = d
                    break
        info['monitor'] = int(monitor['index']) if monitor else None
        info['monitor_name'] = monitor['name'] if monitor else None
        info['mic'] = int(mic['index']) if mic else None
        info['mic_name'] = mic['name'] if mic else None
        return info

    monitor = None
    mic = None
    for d in devs:
        n = d['name']
        nl = n.lower()
        if d['max_output_channels'] > 0:
            if IS_WIN and nl.startswith('cable input') and 'vb-audio' in nl and info['cable'] is None:
                info['cable'] = int(d['index'])
                info['cable_name'] = n
            elif IS_MAC and 'blackhole' in nl and info['cable'] is None:
                info['cable'] = int(d['index'])
                info['cable_name'] = n
            if IS_WIN and ('altavoces (realtek' in nl or 'speakers (realtek' in nl) and monitor is None:
                monitor = d
        if d['max_input_channels'] > 0:
            if IS_WIN and nl.startswith('cable output') and 'vb-audio' in nl and info['cable_output'] is None:
                info['cable_output'] = int(d['index'])
            elif IS_MAC and 'blackhole' in nl and info['cable_output'] is None:
                info['cable_output'] = int(d['index'])
            if IS_WIN and ('micrófono (realtek' in nl or 'microfono (realtek' in nl or 'micrófono (' in nl
                           or 'microphone (' in nl or 'micrófono' in nl) and mic is None:
                mic = d
    if monitor is None:
        for d in devs:
            if d['max_output_channels'] > 0 and not _is_cable_name(d['name']) and default_out is not None \
                    and int(d['index']) == default_out:
                monitor = d
                break
    if monitor is None:
        for d in devs:
            if d['max_output_channels'] > 0 and not _is_cable_name(d['name']):
                monitor = d
                break
    if preferred_mic_name:
        for d in devs:
            if d['max_input_channels'] > 0 and d['name'] == preferred_mic_name and not _is_cable_name(d['name']):
                mic = d
                break
    if mic is None and default_in is not None:
        for d in devs:
            if d['max_input_channels'] > 0 and int(d['index']) == default_in and not _is_cable_name(d['name']):
                mic = d
                break
    if mic is None:
        mics = list_real_mics()
        if mics:
            mic = next(d for d in devs if int(d['index']) == mics[0][0])
    info['monitor'] = int(monitor['index']) if monitor else None
    info['monitor_name'] = monitor['name'] if monitor else None
    info['mic'] = int(mic['index']) if mic else None
    info['mic_name'] = mic['name'] if mic else None
    return info


# --------------------------------------------------------------------------- #
#  Linux: micrófono virtual «RisaMic» vía PipeWire/PulseAudio (module-pipe-source)
# --------------------------------------------------------------------------- #
def _linux_unload_stale_sources(fifo_path):
    try:
        out = subprocess.run(['pactl', 'list', 'short', 'modules'], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=5).stdout.decode('utf-8', 'replace')
        for line in out.splitlines():
            parts = line.split('\t')
            if len(parts) >= 3 and 'module-pipe-source' in parts[1] and \
                    ('RisaMic' in parts[2] or Path(fifo_path).name in parts[2]):
                subprocess.run(['pactl', 'unload-module', parts[0].strip()], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


def linux_start_pipe_source(fifo_path):
    """Crea la fuente virtual «RisaMic» (micrófono). Devuelve el id de módulo de pactl o None."""
    if not shutil.which('pactl'):
        return None
    _linux_unload_stale_sources(fifo_path)
    try:
        if os.path.exists(fifo_path):
            os.remove(fifo_path)
    except Exception:
        pass
    base = ['pactl', 'load-module', 'module-pipe-source', 'source_name=RisaMic', 'file=' + fifo_path,
            'format=float32le', 'rate=48000', 'channels=2']
    for args in (base + ['source_properties=device.description=RisaMic'], base):
        try:
            r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=8)
            if r.returncode == 0:
                s = r.stdout.decode('utf-8', 'replace').strip()
                return s if s else '0'
        except Exception:
            pass
    return None


def linux_stop_pipe_source(module_id, fifo_path=None):
    if module_id and shutil.which('pactl'):
        try:
            subprocess.run(['pactl', 'unload-module', str(module_id)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=5)
        except Exception:
            pass
    if fifo_path:
        try:
            if os.path.exists(fifo_path):
                os.remove(fifo_path)
        except Exception:
            pass


# --------------------------------------------------------------------------- #
#  Motor de audio
# --------------------------------------------------------------------------- #
class Track:
    __slots__ = ('path', 'name', 'data', 'length', 'pos_cable', 'pos_mon', 'done_cable', 'done_mon')

    def __init__(self, path, name, data):
        self.path = path
        self.name = name
        self.data = data
        self.length = int(data.shape[0])
        self.pos_cable = 0
        self.pos_mon = 0
        self.done_cable = False
        self.done_mon = False


class MemeEngine:
    """Mezcla en tiempo real: micrófono real + pistas de sonido -> micrófono virtual, y pistas -> monitor local.

    En Linux (linux_fifo) la mezcla se escribe en un FIFO que alimenta la fuente «RisaMic» de
    PipeWire/PulseAudio; en Windows/macOS se reproduce en el dispositivo de cable virtual.
    """

    def __init__(self, mic_index, cable_index, monitor_index, linux_fifo=None):
        self.mic_index = mic_index
        self.cable_index = cable_index
        self.monitor_index = monitor_index
        self.linux_mode = linux_fifo is not None
        self.linux_fifo = linux_fifo
        self.linux_module_id = None
        self._linux_thread = None
        self._linux_stop = None
        self._linux_file = None
        self.lock = threading.Lock()
        self.tracks = []
        self.ring = np.zeros((RING, CHANNELS), dtype=np.float32)
        self.ring_r = 0
        self.ring_w = 0
        self.ring_n = 0
        self.prefill = PREFILL
        self._last_mic = np.zeros(CHANNELS, dtype=np.float32)
        self.mic_gain = 1.0
        self.meme_gain = 1.0
        self.mon_gain = 1.0
        self.mic_enabled = True
        self.has_mic = mic_index is not None
        self.has_monitor = monitor_index is not None
        self.running = False
        self.streams = []
        self.in_stream = self.cable_stream = self.mon_stream = None
        self.out_peak = 0.0
        self.mic_peak = 0.0
        self.xruns_out = 0
        self.xruns_in = 0
        self.overflows = 0
        self.underruns = 0
        self.skips = 0
        self.started_at = 0.0

    # ---------- callbacks PortAudio ----------
    def _mic_cb(self, indata, frames, time_info, status):
        if status:
            self.xruns_in += 1
        n = int(frames)
        if n <= 0:
            return
        with self.lock:
            if self.ring_n + n > RING:
                drop = self.ring_n + n - RING
                self.ring_r = (self.ring_r + drop) % RING
                self.ring_n -= drop
                self.overflows += 1
            w = self.ring_w
            end = w + n
            if end <= RING:
                self.ring[w:end] = indata[:n]
            else:
                first = RING - w
                self.ring[w:] = indata[:first]
                self.ring[:n - first] = indata[first:n]
            self.ring_w = end % RING
            self.ring_n += n
            self.mic_peak = float(np.max(np.abs(indata[:n])))

    def _cable_cb(self, outdata, frames, time_info, status):
        if status:
            self.xruns_out += 1
        n = int(frames)
        out = self._mix_cable(n)
        outdata[:n] = out

    def _mix_cable(self, n):
        """Produce n frames de la mezcla (micrófono + pistas) para el micrófono virtual."""
        out = np.zeros((n, CHANNELS), dtype=np.float32)
        with self.lock:
            # ---- micrófono (con compensación de deriva de reloj) ----
            if not self.has_mic:
                pass
            elif self.prefill > 0:
                self.prefill -= n
            else:
                avail = self.ring_n
                if avail > MAX_RING:
                    skip = avail - (PREFILL + 480)
                    self.ring_r = (self.ring_r + skip) % RING
                    self.ring_n -= skip
                    avail = self.ring_n
                    self.skips += 1
                if self.mic_enabled and self.mic_gain > 1e-4:
                    take = avail if avail < n else n
                    if take > 0:
                        r = self.ring_r
                        if r + take <= RING:
                            seg = self.ring[r:r + take]
                        else:
                            seg = np.concatenate((self.ring[r:], self.ring[:(r + take) % RING]), axis=0)
                        g = self.mic_gain
                        if g == 1.0:
                            out[:take] = seg
                            self._last_mic[:] = seg[take - 1]
                        else:
                            out[:take] = seg * g
                            self._last_mic[:] = out[take - 1]
                        self.ring_r = (r + take) % RING
                        self.ring_n -= take
                    if take < n:
                        self.underruns += 1
                        out[take:n] = self._last_mic
                else:
                    take = avail if avail < n else n
                    self.ring_r = (self.ring_r + take) % RING
                    self.ring_n -= take
            # ---- pistas de sonido ----
            mg = self.meme_gain
            for tr in self.tracks:
                if tr.done_cable:
                    continue
                p = tr.pos_cable
                rem = tr.length - p
                k = n if rem >= n else rem
                if k > 0:
                    if mg == 1.0:
                        out[:k] += tr.data[p:p + k]
                    else:
                        out[:k] += tr.data[p:p + k] * mg
                tr.pos_cable = p + n
                if tr.pos_cable >= tr.length:
                    tr.done_cable = True
            if self.tracks:
                self.tracks = [t for t in self.tracks if not (t.done_cable and t.done_mon)]
        # limitador de pico suave: si la suma supera el fondo de escala, se atenúa el bloque (sin clipping)
        pk = float(np.max(np.abs(out))) if n else 0.0
        if pk > 1.0:
            out *= (1.0 / pk)
        self.out_peak = pk if pk < 1.0 else 1.0
        return out

    def _linux_loop(self):
        """Reloj maestro en Linux: escribe bloques de 10 ms de la mezcla al FIFO del micrófono virtual."""
        try:
            f = open(self.linux_fifo, 'wb', buffering=0)
        except Exception:
            return
        self._linux_file = f
        block_s = BLOCK / float(SR)
        next_t = time.perf_counter()
        try:
            while self._linux_stop is not None and not self._linux_stop.is_set():
                out = self._mix_cable(BLOCK)
                try:
                    f.write(np.ascontiguousarray(out, dtype='<f4').tobytes())
                except Exception:
                    break
                next_t += block_s
                delay = next_t - time.perf_counter()
                if delay > 0:
                    self._linux_stop.wait(delay)
                elif delay < -0.2:
                    next_t = time.perf_counter()
        finally:
            try:
                f.close()
            except Exception:
                pass
            self._linux_file = None

    def _mon_cb(self, outdata, frames, time_info, status):
        n = int(frames)
        out = np.zeros((n, CHANNELS), dtype=np.float32)
        with self.lock:
            mg = self.meme_gain * self.mon_gain
            for tr in self.tracks:
                if tr.done_mon:
                    continue
                p = tr.pos_mon
                rem = tr.length - p
                k = n if rem >= n else rem
                if k > 0:
                    if mg == 1.0:
                        out[:k] += tr.data[p:p + k]
                    else:
                        out[:k] += tr.data[p:p + k] * mg
                tr.pos_mon = p + n
                if tr.pos_mon >= tr.length:
                    tr.done_mon = True
        pk = float(np.max(np.abs(out))) if n else 0.0
        if pk > 1.0:
            out *= (1.0 / pk)
        outdata[:n] = out

    # ---------- ciclo de vida ----------
    def _close_streams(self):
        for s in self.streams:
            try:
                s.stop()
            except Exception:
                pass
        for s in self.streams:
            try:
                s.close()
            except Exception:
                pass
        self.streams = []
        self.in_stream = self.cable_stream = self.mon_stream = None

    def start(self):
        import sounddevice as sd
        if self.linux_mode:
            self.linux_module_id = linux_start_pipe_source(self.linux_fifo)
            if not self.linux_module_id:
                self.linux_module_id = None
                raise RuntimeError('NO_PACTL')
        elif self.cable_index is None:
            raise RuntimeError('NO_CABLE')
        if not self.linux_mode:
            try:
                self.cable_stream = sd.OutputStream(device=self.cable_index, samplerate=SR, channels=CHANNELS,
                                                    dtype='float32', blocksize=BLOCK, latency='low',
                                                    callback=self._cable_cb)
                self.streams.append(self.cable_stream)
            except Exception as e:
                self._close_streams()
                raise RuntimeError(str(e))
        if self.mic_index is not None:
            try:
                self.in_stream = sd.InputStream(device=self.mic_index, samplerate=SR, channels=CHANNELS,
                                                dtype='float32', blocksize=BLOCK, latency='low',
                                                callback=self._mic_cb)
                self.streams.append(self.in_stream)
            except Exception as e:
                self._close_streams()
                if self.linux_mode:
                    linux_stop_pipe_source(self.linux_module_id, self.linux_fifo)
                    self.linux_module_id = None
                raise RuntimeError(str(e))
        else:
            self.has_mic = False
        if self.monitor_index is not None:
            try:
                self.mon_stream = sd.OutputStream(device=self.monitor_index, samplerate=SR, channels=CHANNELS,
                                                  dtype='float32', blocksize=BLOCK, latency='low',
                                                  callback=self._mon_cb)
                self.streams.append(self.mon_stream)
            except Exception:
                self.mon_stream = None
                self.has_monitor = False
        try:
            if not self.linux_mode:
                self.cable_stream.start()
            if self.mon_stream is not None:
                try:
                    self.mon_stream.start()
                except Exception:
                    self.has_monitor = False
            if self.in_stream is not None:
                self.in_stream.start()
            if self.linux_mode:
                self._linux_stop = threading.Event()
                self._linux_thread = threading.Thread(target=self._linux_loop, daemon=True)
                self._linux_thread.start()
        except Exception as e:
            self._close_streams()
            if self.linux_mode:
                linux_stop_pipe_source(self.linux_module_id, self.linux_fifo)
                self.linux_module_id = None
            raise RuntimeError(str(e))
        self.running = True
        self.started_at = time.time()

    def stop(self):
        self.running = False
        if self._linux_stop is not None:
            try:
                self._linux_stop.set()
            except Exception:
                pass
        if self._linux_thread is not None:
            try:
                self._linux_thread.join(timeout=1.0)
            except Exception:
                pass
            self._linux_thread = None
        self._close_streams()
        if self.linux_mode and self.linux_module_id:
            linux_stop_pipe_source(self.linux_module_id, self.linux_fifo)
            self.linux_module_id = None
        with self.lock:
            self.tracks = []
            self.ring_n = 0
            self.ring_r = self.ring_w = 0
            self.prefill = PREFILL
            self._last_mic[:] = 0.0

    def healthy(self):
        if not self.running:
            return False
        if self.linux_mode:
            return self._linux_thread is not None and self._linux_thread.is_alive()
        return all(bool(getattr(s, 'active', False)) for s in self.streams)

    # ---------- control ----------
    def play(self, path, name, data, overlap=False):
        tr = Track(path, name, data)
        with self.lock:
            if not overlap:
                self.tracks = []
            if not self.has_monitor:
                tr.done_mon = True
                tr.pos_mon = tr.length
            self.tracks.append(tr)
        return tr

    def stop_all(self):
        with self.lock:
            self.tracks = []

    def set_gains(self, mic=None, meme=None, mon=None):
        if mic is not None:
            self.mic_gain = float(mic)
        if meme is not None:
            self.meme_gain = float(meme)
        if mon is not None:
            self.mon_gain = float(mon)

    def now_playing(self):
        with self.lock:
            return [t for t in self.tracks if not t.done_cable]

    def stats(self):
        return {'xruns_out': self.xruns_out, 'xruns_in': self.xruns_in, 'overflows': self.overflows,
                'underruns': self.underruns, 'skips': self.skips,
                'fill': self.ring_n, 'out_peak': self.out_peak, 'mic_peak': self.mic_peak}


# --------------------------------------------------------------------------- #
#  Icono de RisaMic
# --------------------------------------------------------------------------- #
def make_icon_image(size=256):
    from PIL import Image, ImageDraw
    S = int(size)
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    grad = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / max(1, S - 1)
        r = int(0x6d + (0xdb - 0x6d) * t)
        g = int(0x28 + (0x27 - 0x28) * t)
        b = int(0xd9 + (0x77 - 0xd9) * t)
        gd.line([(0, y), (S, y)], fill=(r, g, b, 255))
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.23), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    cx = S * 0.43
    w = S * 0.092
    # micrófono
    d.rounded_rectangle([cx - w, S * 0.20, cx + w, S * 0.545], radius=w, fill=(255, 255, 255, 255))
    d.arc([cx - S * 0.19, S * 0.33, cx + S * 0.19, S * 0.685], start=0, end=180,
          fill=(255, 255, 255, 255), width=max(2, int(S * 0.052)))
    d.rounded_rectangle([cx - S * 0.028, S * 0.685, cx + S * 0.028, S * 0.80], radius=S * 0.028, fill=(255, 255, 255, 255))
    d.rounded_rectangle([cx - S * 0.145, S * 0.79, cx + S * 0.145, S * 0.85], radius=S * 0.03, fill=(255, 255, 255, 255))
    # ondas de sonido (cian)
    ww = max(2, int(S * 0.045))
    for R in (S * 0.24, S * 0.35):
        d.arc([cx - R, S * 0.42 - R, cx + R, S * 0.42 + R], start=-40, end=40,
              fill=(103, 232, 249, 255), width=ww)
    # destello amarillo
    d.ellipse([S * 0.76, S * 0.10, S * 0.87, S * 0.21], fill=(253, 224, 71, 255))
    return img


def make_icon_file(dest=None):
    img = make_icon_image(256)
    dest = Path(dest) if dest else resource('assets', 'icon.ico')
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format='ICO', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return str(dest)


# --------------------------------------------------------------------------- #
#  Utilidades del sistema: lanzar app, autostart, abrir carpeta, DPI, instalar VB-Cable
# --------------------------------------------------------------------------- #
def open_in_file_manager(path):
    try:
        if IS_WIN:
            os.startfile(str(path))
        elif IS_MAC:
            subprocess.Popen(['open', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(['xdg-open', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def install_vbcable_windows(exe_path):
    """Lanza el instalador de VB-CABLE con elevación (UAC). Solo Windows."""
    if not IS_WIN or not Path(exe_path).exists():
        return False
    try:
        r = ctypes.windll.shell32.ShellExecuteW(None, 'runas', str(exe_path), '-i -h', str(Path(exe_path).parent), 1)
    except Exception:
        r = 0
    return int(r) > 32


def _win_startup_lnk():
    base = os.environ.get('APPDATA') or str(Path.home() / 'AppData' / 'Roaming')
    return Path(base) / r'Microsoft\Windows\Start Menu\Programs\Startup\RisaMic.lnk'


def _mac_plist():
    return Path.home() / 'Library' / 'LaunchAgents' / 'com.risamic.app.plist'


def _linux_desktop():
    base = os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base) / 'autostart' / 'risamic.desktop'


def _launch_cmd():
    """Devuelve (comando_para_autostart, directorio_de_trabajo)."""
    if getattr(sys, 'frozen', False):
        exe = str(Path(sys.executable).resolve())
        return exe, str(Path(exe).parent)
    script = Path(__file__).resolve().parent.parent / 'run_risamic.py'
    exe = Path(sys.executable)
    if IS_WIN:
        pw = exe.with_name('pythonw.exe')
        return '"%s" "%s"' % (pw if pw.exists() else exe, script), str(script.parent)
    return '%s "%s"' % (exe, script), str(script.parent)


def shortcut_target():
    """(target, arguments, working_dir, icon_location) para crear el acceso directo de Windows."""
    if getattr(sys, 'frozen', False):
        exe = str(Path(sys.executable).resolve())
        return exe, '', str(Path(exe).parent), exe + ',0'
    script = Path(__file__).resolve().parent.parent / 'run_risamic.py'
    exe = Path(sys.executable)
    pw = exe.with_name('pythonw.exe')
    target = str(pw if pw.exists() else exe)
    ico = resource('assets', 'icon.ico')
    icon = (str(ico) + ',0') if Path(ico).exists() else target
    return target, '"%s"' % script, str(script.parent), icon


def create_shortcut(lnk_path, description=APP_NAME):
    """Crea un acceso directo .lnk (solo Windows)."""
    if not IS_WIN:
        return
    target, args, workdir, icon = shortcut_target()
    lnk = str(lnk_path).replace("'", "''")
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$s = $ws.CreateShortcut('%s'); "
        "$s.TargetPath = '%s'; $s.Arguments = '%s'; $s.WorkingDirectory = '%s'; "
        "$s.IconLocation = '%s'; $s.Description = '%s'; $s.Save()"
        % (lnk, target.replace("'", "''"), args.replace("'", "''"), workdir.replace("'", "''"),
           icon.replace("'", "''"), description.replace("'", "''"))
    )
    subprocess.run(['powershell', '-NoProfile', '-Command', ps], creationflags=CREATE_NO_WINDOW,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def set_autostart(enabled):
    """Activa/desactiva el inicio automático con el usuario en Windows, macOS o Linux."""
    try:
        if IS_WIN:
            lnk = _win_startup_lnk()
            if enabled:
                lnk.parent.mkdir(parents=True, exist_ok=True)
                create_shortcut(lnk, APP_NAME)
            else:
                try:
                    lnk.unlink()
                except FileNotFoundError:
                    pass
        elif IS_MAC:
            plist = _mac_plist()
            if enabled:
                cmd, _ = _launch_cmd()
                plist.parent.mkdir(parents=True, exist_ok=True)
                args_xml = ''.join('<string>%s</string>' % a.replace('&', '&amp;').replace('<', '&lt;')
                                   for a in _split_cmd(cmd))
                plist.write_text(
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0"><dict><key>Label</key><string>com.risamic.app</string>'
                    '<key>ProgramArguments</key><array>%s</array><key>RunAtLoad</key><true/></dict></plist>\n'
                    % args_xml, encoding='utf-8')
            else:
                try:
                    plist.unlink()
                except FileNotFoundError:
                    pass
        else:
            des = _linux_desktop()
            if enabled:
                cmd, workdir = _launch_cmd()
                des.parent.mkdir(parents=True, exist_ok=True)
                des.write_text('[Desktop Entry]\nType=Application\nName=%s\nExec=%s\nPath=%s\n'
                               'X-GNOME-Autostart-enabled=true\n' % (APP_NAME, cmd, workdir), encoding='utf-8')
            else:
                try:
                    des.unlink()
                except FileNotFoundError:
                    pass
    except Exception:
        pass


def _split_cmd(cmd):
    import shlex
    try:
        return shlex.split(cmd)
    except Exception:
        return [cmd]


def autostart_enabled():
    try:
        if IS_WIN:
            return _win_startup_lnk().exists()
        if IS_MAC:
            return _mac_plist().exists()
        return _linux_desktop().exists()
    except Exception:
        return False


def enable_dpi():
    if not IS_WIN:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
