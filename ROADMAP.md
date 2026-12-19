# Hoja de ruta de RisaMic

RisaMic es gratis y de código abierto (MIT). Esto es lo que viene después.

## Estado actual (v1.0.0)

- ✅ Windows 10/11 x64: instalador, VB-CABLE integrado, probado en real.
- 🧪 macOS y Linux: código multiplataforma + binarios automáticos en cada Release vía GitHub Actions.
  **Pendiente de probar en Mac/Linux reales** — si lo pruebas, cuéntanos qué tal en *Issues*.
  - macOS: usa BlackHole 2ch (`brew install blackhole-2ch`) y los atajos requieren permiso de Accesibilidad.
  - Linux: usa PipeWire/PulseAudio (`pactl`); los atajos globales pueden no funcionar en Wayland puro
    (usa X11/XWayland).

## Próximos pasos

### Plataformas y empaquetado
- [ ] Probar y pulir macOS (permisos, icono en barra de menús, app firmada/notarizada si es posible).
- [ ] Probar y pulir Linux (PipeWire, Wayland, AppImage/.deb, integración de bandeja).
- [ ] Empaquetar macOS como `.dmg`/`.app` con icono `.icns`.
- [ ] Reducir el tamaño del instalador sustituyendo FFmpeg por decodificadores ligeros
      (libsndfile/miniaudio) — hoy ~70 MB por FFmpeg.

### Producto
- [ ] Atajos configurables y más de 9 (o pads por perfil/juego) + «pulsar para hablar».
- [ ] Edición de sonidos: recortar, volumen por sonido, favoritos, etiquetas, orden manual.
- [ ] Grabador rápido (grabar tu voz o un sonido de la app) y conversión a mp3/wav.
- [ ] Efectos de voz/ecualizador opcionales.
- [ ] Más idiomas (pt, fr, it): el sistema i18n ya está listo.
- [ ] Autoactualización integrada (WinSparkle/Velopack/AutoUpdater) leyendo `UPDATE_URL`.
- [ ] Bandeja nativa Win32 (sustituir pystray).
- [ ] Atajos y pruebas automáticas en CI de la lógica de mezcla.

### Comunidad
- [ ] Plantillas de *Issues* y guía de contribución.
- [ ] Packs de sonidos libres (CC0 / creados por la comunidad) descargables desde la web.
- [ ] Capturas, GIF/vídeo demo y página de la web con los enlaces de donación opcionales.
