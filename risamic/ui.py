# -*- coding: utf-8 -*-
"""Interfaz de RisaMic (tkinter)."""
import os
import sys
import gc
import time
import queue
import shutil
import ctypes
import webbrowser
import threading
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np

from . import (__version__, APP_NAME, WEBSITE_URL, SOUNDS_URL, VBCABLE_URL, UPDATE_URL, GITHUB_URL,
               BLACKHOLE_URL, IS_WIN, IS_MAC, IS_LINUX)
from .i18n import tr, get_lang, set_lang
from .paths import resource, default_library_dir
from .core import (SR, CHANNELS, AUDIO_EXTS, decode_audio, find_ffmpeg, MissingFFmpegError,
                   list_real_mics, resolve_devices, MemeEngine, make_icon_image,
                   set_autostart, autostart_enabled, open_in_file_manager, cable_info_ok,
                   install_vbcable_windows)

# --------------------------------------------------------------------------- #
#  Paleta y utilidades
# --------------------------------------------------------------------------- #
BG = '#0e1120'
CARD = '#191d31'
ROW = '#20253d'
ROW_HOVER = '#2a3052'
CARD2 = '#262c4a'
ACCENT = '#7c5cff'
GOOD = '#22d3a6'
DANGER = '#ff5d7a'
WARN = '#ffb454'
TEXT = '#eef1ff'
MUTED = '#8f96b8'
INPUT_BG = '#262c4a'


def _center_window(win, w, h):
    try:
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x = max(0, (sw - int(w)) // 2)
        y = max(0, (sh - int(h)) // 2 - 24)
        win.geometry('%dx%d+%d+%d' % (int(w), int(h), int(x), int(y)))
    except Exception:
        pass


def _ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split('.'))
    except Exception:
        return (0,)


class ModernSlider(tk.Canvas):
    """Deslizador horizontal con aspecto moderno (pista redondeada + pulgar)."""

    def __init__(self, parent, variable, from_=0, to=100, command=None, bg=BG, accent=ACCENT,
                 track=CARD2, thumb='white', height=30):
        super().__init__(parent, bg=bg, height=height, highlightthickness=0, bd=0, cursor='hand2')
        self.var = variable
        self.lo = from_
        self.hi = to
        self.command = command
        self.accent = accent
        self.track = track
        self.thumb = thumb
        self._hover = False
        self.bind('<Configure>', lambda e: self._redraw())
        self.bind('<Button-1>', self._on_press)
        self.bind('<B1-Motion>', self._on_drag)
        self.bind('<ButtonRelease-1>', lambda e: self._redraw())
        self.bind('<Enter>', lambda e: (setattr(self, '_hover', True), self._redraw()))
        self.bind('<Leave>', lambda e: (setattr(self, '_hover', False), self._redraw()))
        self.var.trace_add('write', lambda *a: self._redraw())

    def _redraw(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1:
            return
        self.delete('all')
        pad = 11
        cy = h / 2.0
        self.create_line(pad, cy, w - pad, cy, width=6, capstyle='round', fill=self.track)
        try:
            v = float(self.var.get())
        except Exception:
            v = self.lo
        v = max(self.lo, min(self.hi, v))
        x = pad + (w - 2 * pad) * (v - self.lo) / max(1.0, float(self.hi - self.lo))
        if x > pad + 2:
            self.create_line(pad, cy, x, cy, width=6, capstyle='round', fill=self.accent)
        r = 9 if self._hover else 8
        self.create_oval(x - r, cy - r, x + r, cy + r, fill=self.thumb, outline=self.accent, width=3)

    def _set_from_x(self, x):
        w = self.winfo_width()
        pad = 11
        t = (x - pad) / max(1.0, float(w - 2 * pad))
        t = max(0.0, min(1.0, t))
        v = int(round(self.lo + t * (self.hi - self.lo)))
        if v != self.var.get():
            self.var.set(v)
            if self.command:
                self.command(v)
        self._redraw()

    def _on_press(self, event):
        self._set_from_x(event.x)

    def _on_drag(self, event):
        self._set_from_x(event.x)


# --------------------------------------------------------------------------- #
#  Visor de texto (EULA / privacidad)
# --------------------------------------------------------------------------- #
class TextViewer(tk.Toplevel):
    def __init__(self, parent, title, text, scale=1.0):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG)
        w, h = int(720 * scale), int(600 * scale)
        _center_window(self, w, h)
        self.transient(parent)
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill='both', expand=True, padx=14, pady=(14, 8))
        txt = tk.Text(wrap, bg=CARD, fg=TEXT, font=('Segoe UI', 9), wrap='word', relief='flat', bd=0,
                      insertbackground=TEXT, padx=14, pady=12)
        txt.pack(side='left', fill='both', expand=True)
        sb = ttk.Scrollbar(wrap, orient='vertical', command=txt.yview)
        sb.pack(side='right', fill='y')
        txt.configure(yscrollcommand=sb.set)
        txt.insert('1.0', text)
        txt.configure(state='disabled')
        btns = tk.Frame(self, bg=BG)
        btns.pack(fill='x', padx=14, pady=(0, 14))
        b = tk.Button(btns, text=tr('dlg_close'), command=self.destroy, bg=CARD2, fg=TEXT, activebackground=ACCENT,
                      activeforeground='white', relief='flat', bd=0, highlightthickness=0, padx=16, pady=6,
                      font=('Segoe UI', 10), cursor='hand2')
        b.pack(side='right')
        self.grab_set()


def read_legal(filename):
    try:
        return resource('legal', filename).read_text(encoding='utf-8')
    except Exception:
        return '(documento no disponible)'


# --------------------------------------------------------------------------- #
#  Selector de idioma (solo la primera vez)
# --------------------------------------------------------------------------- #
class LanguageChooser(tk.Toplevel):
    def __init__(self, root):
        super().__init__(root)
        self.choice = None
        self.title(APP_NAME)
        self.configure(bg=BG)
        self.resizable(False, False)
        _center_window(self, 430, 220)
        self.protocol('WM_DELETE_WINDOW', lambda: self._pick(None))
        tk.Label(self, text=APP_NAME, bg=BG, fg=TEXT, font=('Segoe UI', 20, 'bold')).pack(pady=(22, 2))
        tk.Label(self, text='Elige tu idioma · Choose your language', bg=BG, fg=MUTED,
                 font=('Segoe UI', 10)).pack(pady=(0, 16))
        row = tk.Frame(self, bg=BG)
        row.pack()
        for label, code in (('Español', 'es'), ('English', 'en')):
            b = tk.Button(row, text=label, command=lambda c=code: self._pick(c), bg=CARD2, fg=TEXT,
                          activebackground=ACCENT, activeforeground='white', relief='flat', bd=0,
                          highlightthickness=0, padx=26, pady=9, font=('Segoe UI Semibold', 11), cursor='hand2')
            b.pack(side='left', padx=8)
        self.grab_set()
        self.wait_window()

    def _pick(self, lang):
        self.choice = lang
        try:
            self.grab_release()
            self.destroy()
        except Exception:
            pass


# --------------------------------------------------------------------------- #
#  Aplicación principal
# --------------------------------------------------------------------------- #
class RisaMicApp:
    def __init__(self, root, cfg):
        self.root = root
        self.cfg = cfg
        self.engine = None
        self.engine_error = None
        self.cache = {}
        self.durations = {}
        self.sounds = []
        self.visible = []
        self.current_track = None
        self.item_buttons = {}
        self.bad_files = set()
        self.ui_queue = queue.Queue()
        self.hot_queue = queue.Queue()
        self.hot_thread_id = 0
        self.hotkey_ids = []
        self.tray = None
        self.wizard = None
        self._pynput_listener = None
        self._tray_notified = False
        self._quitting = False
        self._level = 0.0
        self._reconnect_at = 0.0
        self._pill_state = None
        self._now_text = None
        self._hover_row = None

        self.library_dir = Path(cfg.get('library_dir') or default_library_dir())
        self._setup_fonts_and_icon()
        self._build_ui()
        self._load_sounds()
        self._setup_tray()
        self._register_hotkeys()
        self._start_engine()
        self._start_preloader()
        self._poll_ui()
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

    # ---------------- configuración ----------------
    def save_config(self):
        try:
            if self.engine is not None:
                self.cfg['mic_gain'] = round(self.engine.mic_gain, 3)
                self.cfg['meme_gain'] = round(self.engine.meme_gain, 3)
                self.cfg['mon_gain'] = round(self.engine.mon_gain, 3)
            if self.overlap_var is not None:
                self.cfg['overlap'] = bool(self.overlap_var.get())
            if self.mic_var is not None and self.mic_var.get():
                self.cfg['mic_name'] = self.mic_var.get()
            from .config import save_config
            save_config(self.cfg)
        except Exception:
            pass

    # ---------------- look & feel ----------------
    def _setup_fonts_and_icon(self):
        scale = 1.0
        try:
            scale = max(1.0, self.root.winfo_fpixels('1i') / 96.0)
        except Exception:
            pass
        self.scale = scale
        self.f_title = ('Segoe UI', 19, 'bold')
        self.f_h1 = ('Segoe UI', 15, 'bold')
        self.f_sub = ('Segoe UI', 9)
        self.f_normal = ('Segoe UI', 10)
        self.f_bold = ('Segoe UI Semibold', 10)
        self.f_small = ('Segoe UI', 9)
        self.f_item = ('Segoe UI', 10)
        self.f_pill = ('Segoe UI', 8, 'bold')
        self._icon_photo = None
        try:
            from PIL import ImageTk
            self._icon_photo = ImageTk.PhotoImage(make_icon_image(64))
            self.root.iconphoto(True, self._icon_photo)
        except Exception:
            pass
        ico = resource('assets', 'icon.ico')
        if Path(ico).exists():
            try:
                self.root.iconbitmap(str(ico))
            except Exception:
                pass
        self.root.title(APP_NAME)
        w, h = int(620 * scale), int(806 * scale)
        _center_window(self.root, w, h)
        self.root.minsize(int(540 * scale), int(640 * scale))
        self.root.configure(bg=BG)
        try:
            self.root.tk.call('tk', 'scaling', self.root.winfo_fpixels('1i') / 72.0)
        except Exception:
            pass

    def _btn(self, parent, text, cmd, bg=CARD2, fg=TEXT, font=None, padx=12, pady=6, **kw):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, activebackground=ACCENT,
                         activeforeground='white', relief='flat', bd=0, highlightthickness=0,
                         font=font or self.f_normal, padx=padx, pady=pady, cursor='hand2', **kw)

    def _link(self, parent, text, cmd, bg=BG, fg=MUTED, font=None):
        lbl = tk.Label(parent, text=text, bg=bg, fg=fg, font=font or self.f_small, cursor='hand2')
        lbl.bind('<Button-1>', lambda e: cmd())
        lbl.bind('<Enter>', lambda e: lbl.configure(fg=TEXT))
        lbl.bind('<Leave>', lambda e: lbl.configure(fg=fg))
        return lbl

    def _build_ui(self):
        root = self.root
        style = ttk.Style(root)
        try:
            style.theme_use('clam')
        except Exception:
            pass
        style.configure('Vertical.TScrollbar', background=CARD2, troughcolor=CARD, bordercolor=CARD,
                        darkcolor=CARD2, lightcolor=CARD2, arrowcolor=MUTED, gripcount=0,
                        relief='flat', borderwidth=0, arrowsize=int(12 * self.scale))
        style.map('Vertical.TScrollbar', background=[('active', ROW_HOVER), ('pressed', ACCENT)],
                  arrowcolor=[('active', TEXT)])
        style.configure('TCombobox', fieldbackground=CARD2, background=CARD2, foreground=TEXT,
                        arrowcolor=TEXT, bordercolor=CARD2, lightcolor=CARD2, darkcolor=CARD2,
                        selectbackground=CARD2, selectforeground=TEXT)
        style.map('TCombobox',
                  fieldbackground=[('readonly', CARD2), ('!disabled', CARD2)],
                  foreground=[('readonly', TEXT), ('!disabled', TEXT)],
                  selectbackground=[('readonly', CARD2), ('!disabled', CARD2)],
                  selectforeground=[('readonly', TEXT), ('!disabled', TEXT)],
                  background=[('readonly', CARD2), ('active', CARD2), ('!disabled', CARD2)],
                  arrowcolor=[('readonly', TEXT), ('!disabled', TEXT)],
                  bordercolor=[('readonly', CARD2), ('focus', ACCENT), ('!disabled', CARD2)])
        root.option_add('*TCombobox*Listbox.background', CARD2)
        root.option_add('*TCombobox*Listbox.foreground', TEXT)
        root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)

        # ---------- cabecera ----------
        head = tk.Frame(root, bg=BG)
        head.pack(fill='x', padx=18, pady=(14, 8))
        if self._icon_photo is not None:
            tk.Label(head, image=self._icon_photo, bg=BG).pack(side='left', padx=(0, 10))
        tt = tk.Frame(head, bg=BG)
        tt.pack(side='left', fill='x', expand=True)
        tk.Label(tt, text=APP_NAME, bg=BG, fg=TEXT, font=self.f_title).pack(anchor='w')
        tk.Label(tt, text=tr('tagline'), bg=BG, fg=MUTED, font=self.f_sub).pack(anchor='w')
        right = tk.Frame(head, bg=BG)
        right.pack(side='right', anchor='n')
        self.pill = tk.Label(right, text=tr('pill_connecting'), bg=CARD2, fg=WARN, font=self.f_pill, padx=8, pady=5)
        self.pill.pack(anchor='e')
        lrow = tk.Frame(right, bg=BG)
        lrow.pack(anchor='e', pady=(6, 0))
        self._link(lrow, tr('link_about'), self.open_about, bg=BG).pack(side='left')
        tk.Label(lrow, text='  ·  ', bg=BG, fg=MUTED, font=self.f_small).pack(side='left')
        self._link(lrow, tr('link_quit'), self.quit_app, bg=BG).pack(side='left')

        # ---------- banner de error ----------
        self.banner = tk.Frame(root, bg='#3a1f2b')
        self.banner_lbl = tk.Label(self.banner, text='', bg='#3a1f2b', fg='#ffd7de', font=self.f_small,
                                   wraplength=int(520 * self.scale), justify='left', padx=12, pady=8)
        self.banner_lbl.pack(side='left', fill='x', expand=True)
        self.retry_btn = self._btn(self.banner, tr('banner_retry'), self._retry_engine, bg='#5c2b3d', fg='white',
                                   font=self.f_small, padx=10, pady=4)
        self.banner_visible = False

        # ---------- tarjeta de controles ----------
        card = tk.Frame(root, bg=CARD)
        card.pack(fill='x', padx=18, pady=(0, 10))
        self.sliders_card = card
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill='x', padx=14, pady=12)
        inner.columnconfigure(1, weight=1)

        self.voice_var = tk.IntVar(value=int(round(self.cfg.get('mic_gain', 1.0) * 100)))
        self.meme_var = tk.IntVar(value=int(round(self.cfg.get('meme_gain', 1.0) * 100)))
        self.mon_var = tk.IntVar(value=int(round(self.cfg.get('mon_gain', 1.0) * 100)))

        tk.Label(inner, text=tr('voice'), bg=CARD, fg=TEXT, font=self.f_bold, width=14, anchor='w').grid(row=0, column=0, sticky='w', pady=2)
        sc_v = ModernSlider(inner, self.voice_var, 0, 200, command=self._on_voice, bg=CARD, height=32)
        sc_v.grid(row=0, column=1, sticky='ew', padx=(4, 8))
        self.voice_lbl = tk.Label(inner, text='%d%%' % self.voice_var.get(), bg=CARD, fg=MUTED, font=self.f_small, width=5, anchor='e')
        self.voice_lbl.grid(row=0, column=2, sticky='e')
        self.mute_btn = self._btn(inner, tr('voice_on'), self._toggle_mute, bg=CARD2, fg=GOOD, font=self.f_small, padx=10, pady=4)
        self.mute_btn.grid(row=1, column=1, columnspan=2, sticky='w', pady=(0, 2), padx=(4, 0))

        tk.Label(inner, text=tr('memes'), bg=CARD, fg=TEXT, font=self.f_bold, width=14, anchor='w').grid(row=2, column=0, sticky='w', pady=2)
        sc_m = ModernSlider(inner, self.meme_var, 0, 150, command=self._on_meme, bg=CARD, height=32)
        sc_m.grid(row=2, column=1, sticky='ew', padx=(4, 8))
        self.meme_lbl = tk.Label(inner, text='%d%%' % self.meme_var.get(), bg=CARD, fg=MUTED, font=self.f_small, width=5, anchor='e')
        self.meme_lbl.grid(row=2, column=2, sticky='e')

        tk.Label(inner, text=tr('monitor'), bg=CARD, fg=TEXT, font=self.f_bold, width=14, anchor='w').grid(row=3, column=0, sticky='w', pady=2)
        sc_l = ModernSlider(inner, self.mon_var, 0, 150, command=self._on_mon, bg=CARD, height=32)
        sc_l.grid(row=3, column=1, sticky='ew', padx=(4, 8))
        self.mon_lbl = tk.Label(inner, text='%d%%' % self.mon_var.get(), bg=CARD, fg=MUTED, font=self.f_small, width=5, anchor='e')
        self.mon_lbl.grid(row=3, column=2, sticky='e')

        # ---------- fila: ahora suena + detener ----------
        nowf = tk.Frame(root, bg=BG)
        nowf.pack(fill='x', padx=18, pady=(0, 8))
        self.now_lbl = tk.Label(nowf, text=tr('now_idle'), bg=BG, fg=MUTED, font=self.f_bold, anchor='w')
        self.now_lbl.pack(side='left', fill='x', expand=True)
        self.meter = tk.Canvas(nowf, width=int(90 * self.scale), height=int(8 * self.scale), bg=CARD2,
                               highlightthickness=0, bd=0)
        self.meter.pack(side='left', padx=(6, 8))
        self.meter_rect = self.meter.create_rectangle(0, 0, 0, int(8 * self.scale), fill=GOOD, width=0)
        self.stop_btn = self._btn(nowf, tr('stop_btn'), self.stop_all, bg=CARD2, fg=TEXT, font=self.f_small, padx=10, pady=4)
        self.stop_btn.pack(side='right')

        # ---------- tarjeta de sonidos ----------
        mcard = tk.Frame(root, bg=CARD)
        mcard.pack(fill='both', expand=True, padx=18, pady=(0, 8))
        bar = tk.Frame(mcard, bg=CARD)
        bar.pack(fill='x', padx=12, pady=(10, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', lambda *a: self.refresh_list())
        self.search_entry = tk.Entry(bar, textvariable=self.search_var, bg=CARD2, fg=TEXT, insertbackground=TEXT,
                                     relief='flat', bd=0, highlightthickness=0, font=self.f_normal)
        self.search_entry.pack(side='left', fill='x', expand=True, ipady=6, padx=(0, 8))
        self._search_hint = tk.Label(self.search_entry, text=tr('search_hint'), bg=CARD2, fg='#6c7396', font=self.f_normal, cursor='xterm')
        self._search_hint.place(x=6, rely=0.5, anchor='w')
        self._search_hint.bind('<Button-1>', lambda e: self.search_entry.focus_set())
        self.search_var.trace_add('write', lambda *a: self._search_hint.place_forget() if self.search_var.get() else self._search_hint.place(x=6, rely=0.5, anchor='w'))
        add_btn = self._btn(bar, tr('add_audio'), self.add_audios, bg=ACCENT, fg='white', font=self.f_small, padx=10, pady=5)
        add_btn.pack(side='left', padx=(0, 6))
        folder_btn = self._btn(bar, tr('folder'), self.open_folder, bg=CARD2, fg=TEXT, font=self.f_small, padx=10, pady=5)
        folder_btn.pack(side='left')

        listwrap = tk.Frame(mcard, bg=CARD)
        listwrap.pack(fill='both', expand=True, padx=(8, 4), pady=(0, 6))
        self.canvas = tk.Canvas(listwrap, bg=CARD, highlightthickness=0, bd=0)
        self.canvas.pack(side='left', fill='both', expand=True)
        sb = ttk.Scrollbar(listwrap, orient='vertical', command=self.canvas.yview)
        sb.pack(side='right', fill='y', padx=(2, 2))
        self.canvas.configure(yscrollcommand=sb.set)
        self.list_inner = tk.Frame(self.canvas, bg=CARD)
        self._canvas_win = self.canvas.create_window((0, 0), window=self.list_inner, anchor='nw')
        self.list_inner.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self._canvas_win, width=e.width))
        root.bind_all('<MouseWheel>', self._on_wheel)

        # ---------- pie ----------
        foot = tk.Frame(root, bg=BG)
        foot.pack(fill='x', padx=18, pady=(0, 12))
        row1 = tk.Frame(foot, bg=BG)
        row1.pack(fill='x')
        tk.Label(row1, text=tr('mic_label'), bg=BG, fg=MUTED, font=self.f_small).pack(side='left')
        self.mic_var = tk.StringVar(value=self.cfg.get('mic_name') or '')
        self.mic_box = ttk.Combobox(row1, textvariable=self.mic_var, state='readonly', font=self.f_small, width=32)
        self.mic_box.pack(side='left', padx=6)
        self.mic_box.bind('<<ComboboxSelected>>', self._on_mic_changed)
        self.overlap_var = tk.BooleanVar(value=bool(self.cfg.get('overlap', False)))
        tk.Checkbutton(row1, text=tr('overlap'), variable=self.overlap_var, command=self.save_config,
                       bg=BG, fg=MUTED, activebackground=BG, activeforeground=TEXT, selectcolor=CARD2,
                       highlightthickness=0, bd=0, font=self.f_small).pack(side='right')
        row2 = tk.Frame(foot, bg=BG)
        row2.pack(fill='x', pady=(4, 0))
        self.autostart_var = tk.BooleanVar(value=autostart_enabled())
        tk.Checkbutton(row2, text=tr('autostart'), variable=self.autostart_var, command=self._on_autostart,
                       bg=BG, fg=MUTED, activebackground=BG, activeforeground=TEXT, selectcolor=CARD2,
                       highlightthickness=0, bd=0, font=self.f_small).pack(side='left')
        self.hint_lbl = tk.Label(row2, text='', bg=BG, fg=MUTED, font=self.f_small, anchor='e')
        self.hint_lbl.pack(side='right')
        tip_key = 'tip' if IS_WIN else ('tip_mac' if IS_MAC else 'tip_linux')
        self.tip_lbl = tk.Label(foot, text=tr(tip_key), bg=BG, fg=MUTED, font=self.f_small, justify='left',
                                anchor='w', wraplength=int(575 * self.scale))
        self.tip_lbl.pack(fill='x', pady=(6, 0))

    # ---------------- sliders / mandos ----------------
    def _on_voice(self, v):
        if self.engine is not None:
            self.engine.set_gains(mic=float(v) / 100.0)
        self.voice_lbl.configure(text='%d%%' % int(float(v)))

    def _on_meme(self, v):
        if self.engine is not None:
            self.engine.set_gains(meme=float(v) / 100.0)
        self.meme_lbl.configure(text='%d%%' % int(float(v)))

    def _on_mon(self, v):
        if self.engine is not None:
            self.engine.set_gains(mon=float(v) / 100.0)
        self.mon_lbl.configure(text='%d%%' % int(float(v)))

    def _toggle_mute(self):
        if self.engine is None:
            return
        self.engine.mic_enabled = not self.engine.mic_enabled
        self._update_mute_btn()

    def _update_mute_btn(self):
        if self.engine is None:
            return
        if self.engine.mic_enabled:
            self.mute_btn.configure(text=tr('voice_on'), fg=GOOD)
        else:
            self.mute_btn.configure(text=tr('voice_muted'), fg=WARN)

    def _on_autostart(self):
        try:
            set_autostart(bool(self.autostart_var.get()))
        except Exception as e:
            self.autostart_var.set(autostart_enabled())
            self._set_banner(tr('err_autostart', e))

    def _on_mic_changed(self, event=None):
        name = self.mic_var.get()
        self.cfg['mic_name'] = name
        self.save_config()
        self._restart_engine(preferred_mic=name)

    # ---------------- motor ----------------
    def _start_engine(self):
        self._stop_engine()
        self.engine_error = None
        info = resolve_devices(self.cfg.get('mic_name', ''))
        self.device_info = info
        try:
            mics = list_real_mics()
            names = [n for _, n in mics]
            self.mic_box.configure(values=names)
            if info['mic_name'] in names:
                self.mic_var.set(info['mic_name'])
            elif names:
                self.mic_var.set(names[0])
        except Exception:
            pass
        if not cable_info_ok(info):
            if info.get('linux_mode'):
                self.engine_error = 'NO_PACTL'
                self._set_banner(tr('err_no_pactl'))
            else:
                self.engine_error = 'NO_CABLE'
                self._set_banner(tr('err_no_cable'))
            return
        try:
            eng = MemeEngine(info['mic'], info['cable'], info['monitor'], linux_fifo=info.get('linux_fifo'))
            eng.set_gains(mic=self.voice_var.get() / 100.0, meme=self.meme_var.get() / 100.0, mon=self.mon_var.get() / 100.0)
            eng.start()
            self.engine = eng
            self._clear_banner()
            self._update_mute_btn()
            self.current_track = None
        except Exception as e:
            self.engine_error = str(e)
            self.engine = None
            if str(e) == 'NO_PACTL':
                self._set_banner(tr('err_no_pactl'))
            else:
                self._set_banner(tr('err_engine', e))

    def _stop_engine(self):
        if self.engine is not None:
            try:
                self.engine.stop()
            except Exception:
                pass
            self.engine = None

    def _restart_engine(self, preferred_mic=None):
        if preferred_mic is not None:
            self.cfg['mic_name'] = preferred_mic
        self._start_engine()

    def _retry_engine(self):
        self._reconnect_at = 0.0
        self._start_engine()

    def _set_banner(self, text):
        self.banner_lbl.configure(text=text)
        if not self.banner_visible:
            self.banner.pack(fill='x', padx=18, pady=(0, 10), before=self.sliders_card)
            self.banner_visible = True
        self.retry_btn.pack(side='right', padx=8)

    def _clear_banner(self):
        if self.banner_visible:
            self.banner.pack_forget()
            self.banner_visible = False

    # ---------------- sonidos ----------------
    def _load_sounds(self):
        try:
            self.library_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        files = []
        try:
            for p in self.library_dir.iterdir():
                if p.is_file() and p.suffix.lower() in AUDIO_EXTS and not p.name.startswith('.'):
                    files.append(p)
        except Exception:
            pass
        files.sort(key=lambda p: p.stem.lower())
        self.sounds = files
        self.refresh_list()

    def _display_name(self, path):
        return path.stem.replace('_', ' ').strip() or path.name

    def _dur_text(self, dur):
        if not dur:
            return ''
        secs = max(1, int(round(dur)))
        return '  ·  %d:%02d' % (secs // 60, secs % 60)

    def _row_text(self, path, q=''):
        idx = self.sounds.index(path)
        if path in self.bad_files:
            return tr('bad_file', self._display_name(path))
        dur_txt = self._dur_text(self.durations.get(path))
        badge = ('   [Ctrl+Alt+%d]' % (idx + 1)) if (idx < 9 and not q) else ''
        return '  ▶  %s%s%s' % (self._display_name(path), dur_txt, badge)

    def refresh_list(self):
        for w in self.list_inner.winfo_children():
            w.destroy()
        self.item_buttons = {}
        q = self.search_var.get().strip().lower()
        self.visible = [p for p in self.sounds if q in self._display_name(p).lower()] if q else list(self.sounds)
        if not self.sounds:
            tk.Label(self.list_inner, text=tr('empty_title'), bg=CARD, fg=TEXT, font=self.f_bold, pady=6).pack(pady=(42, 4))
            tk.Label(self.list_inner, text=tr('empty_hint'), bg=CARD, fg=MUTED, font=self.f_normal,
                     justify='center', pady=4).pack()
            lnk = self._link(self.list_inner, tr('empty_link'), lambda: webbrowser.open(SOUNDS_URL), bg=CARD, fg='#9db4ff',
                             font=self.f_small)
            lnk.pack(pady=(10, 0))
            self._update_hint()
            return
        if not self.visible:
            tk.Label(self.list_inner, text=tr('no_results'), bg=CARD, fg=MUTED, font=self.f_small, pady=24).pack(fill='x')
            self._update_hint()
            return
        for path in self.visible:
            btn = tk.Button(self.list_inner, text=self._row_text(path, q), anchor='w', bg=ROW, fg=TEXT,
                            activebackground=ACCENT, activeforeground='white', relief='flat', bd=0,
                            highlightthickness=0, padx=int(12 * self.scale), pady=int(8 * self.scale),
                            font=self.f_item, cursor='hand2', command=lambda p=path: self.play_path(p))
            btn.pack(fill='x', padx=6, pady=2)
            btn.bind('<Enter>', lambda e, b=btn, p=path: self._row_hover(b, p, True))
            btn.bind('<Leave>', lambda e, b=btn, p=path: self._row_hover(b, p, False))
            self.item_buttons[path] = btn
        self._apply_highlight()
        self._update_hint()
        self.canvas.yview_moveto(0)

    def _update_hint(self):
        n = len(self.sounds)
        if n == 0:
            txt = tr('hint_folder', str(self.library_dir))
        else:
            txt = tr('hint_n', n, '' if n == 1 else 's')
        try:
            self.hint_lbl.configure(text=txt)
        except Exception:
            pass

    def _row_hover(self, btn, path, entering):
        if self.current_track is not None and getattr(self.current_track, 'path', None) == path:
            return
        try:
            btn.configure(bg=ROW_HOVER if entering else ROW)
        except Exception:
            pass

    def _apply_highlight(self):
        cur = getattr(self.current_track, 'path', None)
        for p, b in self.item_buttons.items():
            try:
                if p == cur:
                    b.configure(bg=ACCENT, fg='white')
                else:
                    b.configure(bg=ROW, fg=TEXT)
            except Exception:
                pass

    def _on_wheel(self, event):
        try:
            w = self.root.winfo_containing(event.x_root, event.y_root)
            if w is not None and str(w).startswith(str(self.canvas)):
                self.canvas.yview_scroll(int(-event.delta / 120) * 3, 'units')
        except Exception:
            pass

    def _update_item_button(self, path):
        btn = self.item_buttons.get(path)
        if btn is None:
            return
        q = self.search_var.get().strip().lower()
        try:
            btn.configure(text=self._row_text(path, q))
        except Exception:
            pass

    def play_path(self, path):
        data = self.cache.get(path)
        if data is None:
            try:
                data = decode_audio(path)
            except MissingFFmpegError:
                self._set_banner(tr('err_no_ffmpeg'))
                return
            except Exception as e:
                self.bad_files.add(path)
                self._update_item_button(path)
                self._set_banner(tr('err_decode', self._display_name(path), e))
                return
            self.cache[path] = data
            self.durations[path] = len(data) / SR
            self.bad_files.discard(path)
            self._update_item_button(path)
        if self.engine is None or not self.engine.healthy():
            self._start_engine()
            if self.engine is None:
                return
        tr_ = self.engine.play(path, self._display_name(path), data, overlap=bool(self.overlap_var.get()))
        self.current_track = tr_
        self._apply_highlight()

    def play_index(self, idx):
        if 0 <= idx < len(self.sounds):
            self.play_path(self.sounds[idx])

    def stop_all(self):
        if self.engine is not None:
            self.engine.stop_all()
        self.current_track = None
        self._apply_highlight()

    def play_test_tone(self):
        if self.engine is None or not self.engine.healthy():
            self._start_engine()
        if self.engine is None:
            return
        t = np.arange(int(SR * 0.8), dtype=np.float32) / SR
        env = np.minimum(1.0, np.minimum(t / 0.02, (0.8 - t) / 0.06)).astype(np.float32)
        tone = (0.5 * np.sin(2 * np.pi * 659.25 * t) * env).astype(np.float32)
        data = np.ascontiguousarray(np.stack([tone, tone], axis=1))
        self.engine.play(Path('__test__'), 'Test', data, overlap=False)

    def add_audios(self):
        exts = ' '.join('*' + e for e in sorted(AUDIO_EXTS))
        files = filedialog.askopenfilenames(title=tr('add_title'),
                                             filetypes=[(tr('add_filter'), exts), (tr('add_all'), '*.*')])
        if not files:
            return
        copied = 0
        for f in files:
            try:
                src = Path(f)
                dst = self.library_dir / src.name
                i = 2
                while dst.exists() and dst.resolve() != src.resolve():
                    dst = self.library_dir / ('%s (%d)%s' % (src.stem, i, src.suffix))
                    i += 1
                if dst.resolve() != src.resolve():
                    shutil.copy2(src, dst)
                    copied += 1
            except Exception:
                pass
        if copied:
            self._load_sounds()
            self._start_preloader()

    def open_folder(self):
        try:
            self.library_dir.mkdir(parents=True, exist_ok=True)
            open_in_file_manager(self.library_dir)
        except Exception:
            pass

    def _start_preloader(self):
        def worker():
            for path in list(self.sounds):
                if path in self.cache or path in self.bad_files:
                    continue
                try:
                    data = decode_audio(path)
                    self.cache[path] = data
                    self.durations[path] = len(data) / SR
                    self.ui_queue.put(('decoded', path))
                except Exception:
                    self.bad_files.add(path)
                    self.ui_queue.put(('bad', path))
        threading.Thread(target=worker, daemon=True).start()

    # ---------------- acerca de ----------------
    def open_about(self):
        AboutDialog(self)

    # ---------------- asistente inicial ----------------
    def start_onboarding(self):
        if self.wizard is not None:
            try:
                self.wizard.lift()
                return
            except Exception:
                pass
        self.wizard = OnboardingWizard(self)

    def on_onboarding_finished(self):
        self.wizard = None
        self.show_window()
        if self.engine is None:
            self._start_engine()

    # ---------------- bandeja ----------------
    def _setup_tray(self):
        try:
            import pystray
            from pystray import Menu, MenuItem
            menu = Menu(
                MenuItem(tr('tray_open', APP_NAME), lambda icon, item: self.root.after(0, self.show_window), default=True),
                MenuItem(tr('tray_stop'), lambda icon, item: self.root.after(0, self.stop_all)),
                MenuItem(tr('tray_quit'), lambda icon, item: self.root.after(0, self.quit_app)),
            )
            self.tray = pystray.Icon(APP_NAME, make_icon_image(64), tr('tray_tip', APP_NAME), menu)
            threading.Thread(target=self.tray.run, daemon=True).start()
        except Exception:
            self.tray = None

    def show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes('-topmost', True)
            self.root.after(250, lambda: self.root.attributes('-topmost', False))
            self.root.focus_force()
        except Exception:
            pass

    def on_close(self):
        try:
            self.save_config()
        except Exception:
            pass
        self.root.withdraw()
        if not self._tray_notified and self.tray is not None:
            self._tray_notified = True
            try:
                self.tray.notify(tr('tray_notify'), APP_NAME)
            except Exception:
                pass
        elif self.tray is None:
            self.quit_app()

    def quit_app(self):
        if self._quitting:
            return
        self._quitting = True
        try:
            self.save_config()
        except Exception:
            pass
        try:
            self._stop_engine()
        except Exception:
            pass
        try:
            if IS_WIN and self.hot_thread_id:
                ctypes.windll.user32.PostThreadMessageW(self.hot_thread_id, 0x0012, 0, 0)
        except Exception:
            pass
        try:
            if self._pynput_listener is not None:
                self._pynput_listener.stop()
        except Exception:
            pass
        try:
            if self.tray is not None:
                self.tray.visible = False
                self.tray.stop()
        except Exception:
            pass
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass

    # ---------------- atajos globales ----------------
    def _register_hotkeys(self):
        if IS_WIN:
            self._register_hotkeys_windows()
        else:
            self._register_hotkeys_pynput()

    def _register_hotkeys_windows(self):
        from ctypes import wintypes

        def worker():
            try:
                k32 = ctypes.windll.kernel32
                u = ctypes.windll.user32
                self.hot_thread_id = int(k32.GetCurrentThreadId())
                MOD = 0x0001 | 0x0002 | 0x4000  # ALT | CONTROL | NOREPEAT
                vks = [0x31 + i for i in range(9)] + [0x30]
                for i, vk in enumerate(vks):
                    hid = 0x4D4D + i
                    if u.RegisterHotKey(None, hid, MOD, vk):
                        self.hotkey_ids.append(hid)
                msg = wintypes.MSG()
                while True:
                    r = u.GetMessageW(ctypes.byref(msg), None, 0, 0)
                    if r <= 0:
                        break
                    if msg.message == 0x0312:
                        idx = int(msg.wParam) - 0x4D4D
                        if 0 <= idx <= 9:
                            self.hot_queue.put(idx)
                for hid in self.hotkey_ids:
                    u.UnregisterHotKey(None, hid)
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()

    def _register_hotkeys_pynput(self):
        """Atajos globales en macOS/Linux con pynput (Ctrl+Alt+1…9 y Ctrl+Alt+0).
        Nota: en Linux con Wayland los atajos globales de terceros pueden no estar permitidos;
        funcionan en X11/XWayland. En macOS requieren permiso de Accesibilidad."""
        try:
            from pynput import keyboard

            def make(idx):
                return lambda: self.hot_queue.put(idx)

            mapping = {}
            for i, ch in enumerate('123456789'):
                mapping['<ctrl>+<alt>+%s' % ch] = make(i)
            mapping['<ctrl>+<alt>+0'] = make(9)
            # En macOS se usa Cmd (⌘) además de Ctrl por comodidad
            if IS_MAC:
                for i, ch in enumerate('123456789'):
                    mapping['<cmd>+<alt>+%s' % ch] = make(i)
                mapping['<cmd>+<alt>+0'] = make(9)
            listener = keyboard.GlobalHotKeys(mapping)
            listener.daemon = True
            listener.start()
            self._pynput_listener = listener
        except Exception:
            self._pynput_listener = None

    def _drain_hotkeys(self):
        try:
            while True:
                idx = self.hot_queue.get_nowait()
                if 0 <= idx < 9:
                    self.play_index(idx)
                elif idx == 9:
                    self.stop_all()
        except queue.Empty:
            pass

    # ---------------- bucle de interfaz ----------------
    def _poll_ui(self):
        if self._quitting:
            return
        try:
            self._drain_queue()
            self._drain_hotkeys()
            self._refresh_status()
        except Exception:
            pass
        try:
            self.root.after(50, self._poll_ui)
        except Exception:
            pass

    def _drain_queue(self):
        try:
            while True:
                kind, path = self.ui_queue.get_nowait()
                self._update_item_button(path)
        except queue.Empty:
            pass

    def _set_pill(self, state):
        if state == self._pill_state:
            return
        self._pill_state = state
        if state == 'live':
            self.pill.configure(text=tr('pill_live'), bg='#123c33', fg=GOOD)
        elif state == 'offline':
            self.pill.configure(text=tr('pill_offline'), bg='#3f1e2b', fg=DANGER)
        else:
            self.pill.configure(text=tr('pill_connecting'), bg=CARD2, fg=WARN)

    def _refresh_status(self):
        eng = self.engine
        # si faltaban micrófono o monitor al arrancar, reintentar cada ~5 s (conexión en caliente)
        self._ticks = getattr(self, '_ticks', 0) + 1
        if self._ticks % 100 == 0 and eng is not None and eng.healthy() and \
                (eng.mic_index is None or (eng.monitor_index is None and not eng.has_monitor)):
            try:
                info = resolve_devices(self.cfg.get('mic_name', ''))
                if (eng.mic_index is None and info['mic'] is not None) or \
                        (eng.monitor_index is None and info['monitor'] is not None):
                    self._start_engine()
                    eng = self.engine
            except Exception:
                pass
        if eng is not None and not eng.healthy() and not self._quitting:
            self._stop_engine()
            self._reconnect_at = time.time() + 1.0
        if self.engine is None and self.engine_error is None and self._reconnect_at > 0 and time.time() >= self._reconnect_at:
            self._reconnect_at = time.time() + 2.0
            try:
                self._start_engine()
            except Exception:
                pass
        if self.engine is not None and self.engine.healthy():
            self._set_pill('live')
        elif self.engine_error:
            self._set_pill('offline')
        else:
            self._set_pill('connecting')
        if self.engine is not None:
            playing = self.engine.now_playing()
            if playing:
                extra = ('  +%d' % (len(playing) - 1)) if len(playing) > 1 else ''
                txt = tr('now_prefix', playing[0].name, extra)
                if txt != self._now_text:
                    self._now_text = txt
                    self.now_lbl.configure(text=txt, fg=TEXT)
            elif self._now_text != tr('now_idle'):
                self._now_text = tr('now_idle')
                self.now_lbl.configure(text=self._now_text, fg=MUTED)
            if self.current_track is not None and self.current_track not in self.engine.tracks:
                self.current_track = None
                self._apply_highlight()
            self._level = max(self.engine.out_peak, self._level * 0.82)
            try:
                self.meter.coords(self.meter_rect, 0, 0, int(90 * self.scale * min(1.0, self._level * 1.15)),
                                  int(8 * self.scale))
            except Exception:
                pass
        else:
            if self._now_text != tr('now_idle'):
                self._now_text = tr('now_idle')
                self.now_lbl.configure(text=self._now_text, fg=MUTED)


# --------------------------------------------------------------------------- #
#  Acerca de
# --------------------------------------------------------------------------- #
class AboutDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self._upd_q = None
        self.title(tr('about_title', APP_NAME))
        self.configure(bg=BG)
        self.resizable(False, False)
        _center_window(self, int(580 * app.scale), int(590 * app.scale))
        try:
            self.transient(app.root)
            self.grab_set()
        except Exception:
            pass
        wrap = int(520 * app.scale)

        top = tk.Frame(self, bg=BG)
        top.pack(fill='x', padx=24, pady=(20, 4))
        try:
            from PIL import ImageTk
            self._photo = ImageTk.PhotoImage(make_icon_image(56))
            tk.Label(top, image=self._photo, bg=BG).pack(side='left', padx=(0, 12))
        except Exception:
            self._photo = None
        tf = tk.Frame(top, bg=BG)
        tf.pack(side='left')
        tk.Label(tf, text=APP_NAME, bg=BG, fg=TEXT, font=app.f_h1).pack(anchor='w')
        tk.Label(tf, text='v' + __version__, bg=BG, fg=MUTED, font=app.f_small).pack(anchor='w')

        tk.Label(self, text=tr('about_desc'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                 wraplength=wrap).pack(fill='x', padx=24, pady=(8, 8))
        tk.Label(self, text=tr('about_credits'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                 wraplength=wrap).pack(fill='x', padx=24, pady=(0, 4))
        tk.Label(self, text=tr('about_ffmpeg') + '  ' + tr('about_libs'), bg=BG, fg=MUTED, font=app.f_small,
                 justify='left', wraplength=wrap).pack(fill='x', padx=24, pady=(0, 10))

        links = tk.Frame(self, bg=BG)
        links.pack(fill='x', padx=24, pady=(0, 10))
        for text, fn in ((tr('about_website'), lambda: webbrowser.open(WEBSITE_URL)),
                         (tr('about_view_eula'), lambda: TextViewer(self, 'EULA', read_legal('EULA_ES.txt' if get_lang() == 'es' else 'EULA_EN.txt'), app.scale)),
                         (tr('about_view_privacy'), lambda: TextViewer(self, tr('about_view_privacy'), read_legal('PRIVACY_ES.txt' if get_lang() == 'es' else 'PRIVACY_EN.txt'), app.scale))):
            b = app._btn(links, text, fn, bg=CARD2, fg=TEXT, font=app.f_small, padx=10, pady=5)
            b.pack(side='left', padx=(0, 6))

        langf = tk.Frame(self, bg=BG)
        langf.pack(fill='x', padx=24, pady=(0, 8))
        tk.Label(langf, text=tr('about_lang'), bg=BG, fg=MUTED, font=app.f_small).pack(side='left')
        self._lang_var = tk.StringVar(value=get_lang())
        for label, code in (('Español', 'es'), ('English', 'en')):
            tk.Radiobutton(langf, text=label, value=code, variable=self._lang_var, command=self._lang_changed,
                           bg=BG, fg=TEXT, activebackground=BG, activeforeground=TEXT, selectcolor=CARD2,
                           highlightthickness=0, bd=0, font=app.f_small).pack(side='left', padx=(8, 0))
        tk.Label(langf, text=tr('about_lang_note'), bg=BG, fg=MUTED, font=app.f_small).pack(side='left', padx=(8, 0))

        updf = tk.Frame(self, bg=BG)
        updf.pack(fill='x', padx=24, pady=(0, 8))
        app._btn(updf, tr('about_updates'), self.check_updates, bg=CARD2, fg=TEXT, font=app.f_small, padx=10, pady=5).pack(side='left')
        self.upd_lbl = tk.Label(updf, text='', bg=BG, fg=MUTED, font=app.f_small, justify='left', wraplength=int(300 * app.scale))
        self.upd_lbl.pack(side='left', padx=(10, 0))

        row = tk.Frame(self, bg=BG)
        row.pack(fill='x', padx=24, pady=(0, 18), side='bottom')
        app._btn(row, tr('dlg_close'), self.destroy, bg=ACCENT, fg='white', font=app.f_bold, padx=16, pady=6).pack(side='right')

    def _lang_changed(self):
        self.app.cfg['lang'] = self._lang_var.get()
        self.app.save_config()

    def check_updates(self):
        if not UPDATE_URL:
            self.upd_lbl.configure(text=tr('about_updates_channel', WEBSITE_URL), fg=MUTED)
            return
        self.upd_lbl.configure(text='…', fg=MUTED)
        self._upd_q = queue.Queue()

        def worker():
            try:
                import urllib.request
                import json as _json
                with urllib.request.urlopen(UPDATE_URL, timeout=8) as r:
                    data = _json.loads(r.read().decode('utf-8'))
                self._upd_q.put(('ok', data))
            except Exception as e:
                self._upd_q.put(('err', str(e)))

        threading.Thread(target=worker, daemon=True).start()
        self._poll_upd()

    def _poll_upd(self):
        try:
            kind, data = self._upd_q.get_nowait()
        except queue.Empty:
            try:
                self.after(100, self._poll_upd)
            except Exception:
                pass
            return
        if kind == 'ok' and isinstance(data, dict):
            newest = str(data.get('version', ''))
            if _ver_tuple(newest) > _ver_tuple(__version__):
                self.upd_lbl.configure(text=tr('about_update_available', newest), fg=GOOD)
            else:
                self.upd_lbl.configure(text=tr('about_up_to_date', __version__), fg=MUTED)
        else:
            self.upd_lbl.configure(text=tr('about_check_error'), fg=DANGER)


# --------------------------------------------------------------------------- #
#  Asistente de configuración inicial
# --------------------------------------------------------------------------- #
class OnboardingWizard(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.scale = app.scale
        self.step = 0
        self.total = 3
        self.eula_var = tk.BooleanVar(value=False)
        self._installing = False
        self._install_start = 0.0
        self._icon_photo = None
        self.title(tr('ob_window_title', APP_NAME))
        self.configure(bg=BG)
        self.resizable(False, False)
        _center_window(self, int(660 * self.scale), int(590 * self.scale))
        try:
            self.transient(app.root)
            self.grab_set()
        except Exception:
            pass
        self.protocol('WM_DELETE_WINDOW', self._close_x)

        self.step_lbl = tk.Label(self, text='', bg=BG, fg=MUTED, font=app.f_small)
        self.step_lbl.pack(anchor='w', padx=24, pady=(16, 0))
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill='both', expand=True, padx=24, pady=(6, 6))
        self.nav = tk.Frame(self, bg=BG)
        self.nav.pack(fill='x', padx=24, pady=(6, 18))
        self.back_btn = app._btn(self.nav, tr('ob_back'), self._back, bg=CARD2, fg=TEXT, font=app.f_normal, padx=14, pady=7)
        self.back_btn.pack(side='left')
        self.next_btn = app._btn(self.nav, tr('ob_next'), self._next, bg=ACCENT, fg='white', font=app.f_bold, padx=18, pady=7)
        self.next_btn.pack(side='right')
        self._render()

    def _render(self):
        for w in self.body.winfo_children():
            w.destroy()
        self._status_lbl = None
        self.step_lbl.configure(text=tr('ob_step', self.step + 1, self.total))
        self.back_btn.configure(state='normal' if self.step > 0 else 'disabled')
        self.next_btn.configure(text=tr('ob_finish', APP_NAME) if self.step == 2 else tr('ob_next'))
        if self.step == 0:
            self._build_welcome()
        elif self.step == 1:
            self._build_audio()
        else:
            self._build_done()
        self._update_nav_state()

    def _update_nav_state(self):
        if self.step == 0 and not self.eula_var.get():
            self.next_btn.configure(state='disabled', bg=CARD2, fg=MUTED)
        elif self.step == 1 and self._installing:
            self.next_btn.configure(state='disabled', bg=CARD2, fg=MUTED)
        else:
            self.next_btn.configure(state='normal', bg=ACCENT, fg='white')

    # ---- paso 0 ----
    def _build_welcome(self):
        app = self.app
        try:
            from PIL import ImageTk
            self._icon_photo = ImageTk.PhotoImage(make_icon_image(84))
            tk.Label(self.body, image=self._icon_photo, bg=BG).pack(anchor='w', pady=(4, 6))
        except Exception:
            self._icon_photo = None
        tk.Label(self.body, text=tr('ob_welcome_title', APP_NAME), bg=BG, fg=TEXT, font=app.f_title).pack(anchor='w')
        tk.Label(self.body, text=tr('ob_welcome_text'), bg=BG, fg=MUTED, font=app.f_normal, justify='left',
                 wraplength=int(590 * self.scale)).pack(anchor='w', pady=(8, 16))
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill='x', pady=(4, 8))
        self._eula_chk = tk.Checkbutton(row, variable=self.eula_var, command=self._update_nav_state, bg=BG,
                                        activebackground=BG, selectcolor=CARD2, highlightthickness=0, bd=0)
        self._eula_chk.pack(side='left', anchor='n')
        lbl = tk.Label(row, text=tr('ob_eula_check'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                       wraplength=int(520 * self.scale), cursor='hand2')
        lbl.pack(side='left', padx=(6, 0))
        lbl.bind('<Button-1>', lambda e: self._toggle_eula())
        links = tk.Frame(self.body, bg=BG)
        links.pack(anchor='w', pady=(10, 0))
        app._link(links, tr('about_view_eula'), lambda: TextViewer(self, 'EULA', read_legal('EULA_ES.txt' if get_lang() == 'es' else 'EULA_EN.txt'), app.scale),
                  bg=BG, fg='#9db4ff', font=app.f_small).pack(side='left')
        tk.Label(links, text='   ·   ', bg=BG, fg=MUTED, font=app.f_small).pack(side='left')
        app._link(links, tr('about_view_privacy'), lambda: TextViewer(self, tr('about_view_privacy'), read_legal('PRIVACY_ES.txt' if get_lang() == 'es' else 'PRIVACY_EN.txt'), app.scale),
                  bg=BG, fg='#9db4ff', font=app.f_small).pack(side='left')

    def _toggle_eula(self):
        self.eula_var.set(not self.eula_var.get())
        self._update_nav_state()

    # ---- paso 1 ----
    def _build_audio(self):
        app = self.app
        tk.Label(self.body, text=tr('ob_audio_title'), bg=BG, fg=TEXT, font=app.f_h1).pack(anchor='w', pady=(4, 10))
        info = resolve_devices(app.cfg.get('mic_name', ''))
        found = cable_info_ok(info)
        wrap = int(590 * self.scale)
        if IS_WIN:
            if found:
                tk.Label(self.body, text=tr('ob_cable_ok'), bg=BG, fg=GOOD, font=app.f_bold, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
                test_b = app._btn(self.body, tr('ob_test_sound'), self.app.play_test_tone, bg=ACCENT, fg='white',
                                  font=app.f_bold, padx=16, pady=7)
                test_b.pack(anchor='w', pady=(0, 12))
                tk.Label(self.body, text=tr('ob_discord_hint'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
            else:
                tk.Label(self.body, text=tr('ob_cable_missing'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 12))
                brow = tk.Frame(self.body, bg=BG)
                brow.pack(anchor='w', pady=(0, 10))
                inst_b = app._btn(brow, tr('ob_install_cable'), self._install_cable, bg=ACCENT, fg='white',
                                  font=app.f_bold, padx=16, pady=7)
                inst_b.pack(side='left')
                if self._installing:
                    inst_b.configure(state='disabled', bg=CARD2, fg=MUTED)
                re_b = app._btn(brow, tr('ob_recheck'), self._recheck, bg=CARD2, fg=TEXT, font=app.f_small, padx=12, pady=7)
                re_b.pack(side='left', padx=(8, 0))
                self._status_lbl = tk.Label(self.body, text=tr('ob_installing') if self._installing else '', bg=BG,
                                            fg=WARN, font=app.f_normal, justify='left', wraplength=wrap)
                self._status_lbl.pack(anchor='w', pady=(2, 8))
                app._link(self.body, 'www.vb-cable.com', lambda: webbrowser.open(VBCABLE_URL), bg=BG, fg='#9db4ff',
                          font=app.f_small).pack(anchor='w', pady=(0, 8))
                tk.Label(self.body, text=tr('ob_no_cable_warn'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 8))
            tk.Label(self.body, text=tr('ob_cable_note'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                     wraplength=wrap).pack(anchor='w', side='bottom', pady=(8, 0))
        elif IS_MAC:
            if found:
                tk.Label(self.body, text=tr('ob_mac_ok'), bg=BG, fg=GOOD, font=app.f_bold, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
                test_b = app._btn(self.body, tr('ob_test_sound'), self.app.play_test_tone, bg=ACCENT, fg='white',
                                  font=app.f_bold, padx=16, pady=7)
                test_b.pack(anchor='w', pady=(0, 12))
                tk.Label(self.body, text=tr('ob_mac_hint'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
            else:
                tk.Label(self.body, text=tr('ob_mac_missing'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 12))
                brow = tk.Frame(self.body, bg=BG)
                brow.pack(anchor='w', pady=(0, 10))
                dl_b = app._btn(brow, tr('ob_mac_download'), lambda: webbrowser.open(BLACKHOLE_URL), bg=ACCENT, fg='white',
                                font=app.f_bold, padx=16, pady=7)
                dl_b.pack(side='left')
                re_b = app._btn(brow, tr('ob_recheck'), self._recheck, bg=CARD2, fg=TEXT, font=app.f_small, padx=12, pady=7)
                re_b.pack(side='left', padx=(8, 0))
                tk.Label(self.body, text=tr('ob_mac_brew'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(2, 8))
                tk.Label(self.body, text=tr('ob_no_cable_warn'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 8))
            tk.Label(self.body, text=tr('ob_mac_note'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                     wraplength=wrap).pack(anchor='w', side='bottom', pady=(8, 0))
        else:
            if found:
                tk.Label(self.body, text=tr('ob_linux_ok'), bg=BG, fg=GOOD, font=app.f_bold, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
                test_b = app._btn(self.body, tr('ob_test_sound'), self.app.play_test_tone, bg=ACCENT, fg='white',
                                  font=app.f_bold, padx=16, pady=7)
                test_b.pack(anchor='w', pady=(0, 12))
                tk.Label(self.body, text=tr('ob_linux_hint'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 10))
            else:
                tk.Label(self.body, text=tr('ob_linux_missing'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 12))
                re_b = app._btn(self.body, tr('ob_recheck'), self._recheck, bg=CARD2, fg=TEXT, font=app.f_normal, padx=14, pady=7)
                re_b.pack(anchor='w', pady=(0, 10))
                tk.Label(self.body, text=tr('ob_no_cable_warn'), bg=BG, fg=MUTED, font=app.f_small, justify='left',
                         wraplength=wrap).pack(anchor='w', pady=(0, 8))

    def _install_cable(self):
        exe = resource('redist', 'vbcable', 'VBCABLE_Setup_x64.exe')
        if not install_vbcable_windows(exe):
            self._set_status(tr('ob_install_fail'), DANGER)
            return
        self._installing = True
        self._install_start = time.time()
        self._set_status(tr('ob_installing'), WARN)
        self._update_nav_state()
        self.after(1400, self._poll_install)

    def _recheck(self):
        if self._installing:
            return
        self._render()

    def _set_status(self, text, color):
        try:
            if self._status_lbl is not None:
                self._status_lbl.configure(text=text, fg=color)
        except Exception:
            pass

    def _poll_install(self):
        if not self.winfo_exists():
            return
        info = resolve_devices(self.app.cfg.get('mic_name', ''))
        if info['cable'] is not None:
            self._installing = False
            self.app._retry_engine()
            self._render()
            return
        if time.time() - self._install_start > 90:
            self._installing = False
            self._set_status(tr('ob_install_fail'), DANGER)
            self._update_nav_state()
            return
        self.after(1400, self._poll_install)

    # ---- paso 2 ----
    def _build_done(self):
        app = self.app
        tk.Label(self.body, text=tr('ob_done_title'), bg=BG, fg=TEXT, font=app.f_h1).pack(anchor='w', pady=(4, 10))
        tk.Label(self.body, text=tr('ob_done_text'), bg=BG, fg=TEXT, font=app.f_normal, justify='left',
                 wraplength=int(590 * self.scale)).pack(anchor='w', pady=(0, 12))
        tk.Label(self.body, text=tr('ob_done_tip'), bg=BG, fg=MUTED, font=app.f_normal, justify='left',
                 wraplength=int(590 * self.scale)).pack(anchor='w', pady=(0, 14))
        app._btn(self.body, tr('ob_open_folder'), self.app.open_folder, bg=CARD2, fg=TEXT, font=app.f_normal,
                 padx=14, pady=7).pack(anchor='w')

    # ---- navegación ----
    def _next(self):
        if self.step == 0:
            if not self.eula_var.get():
                return
            self.step = 1
            self._render()
        elif self.step == 1:
            self.step = 2
            self._render()
        else:
            self._finish()

    def _back(self):
        if self.step > 0:
            self.step -= 1
            self._render()

    def _finish(self):
        self.app.cfg['onboarding_done'] = True
        self.app.save_config()
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()
        self.app.on_onboarding_finished()

    def _close_x(self):
        self.app.cfg['onboarding_done'] = True
        self.app.save_config()
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()
        self.app.on_onboarding_finished()
