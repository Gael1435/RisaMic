# -*- coding: utf-8 -*-
"""Empaqueta el resultado de PyInstaller (carpeta dist/RisaMic o RisaMic.app) en un archivo distribuible.

Uso:
    python build/package_artifact.py <windows|macos|linux> <archivo_salida>

- Termina en .zip  -> zip (Windows)
- Termina en .tar.gz / .tgz -> tar.gz (macOS/Linux; conserva enlaces simbólicos del .app)
"""
import sys
import tarfile
import zipfile
from pathlib import Path


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'linux'
    out = Path(sys.argv[2] if len(sys.argv) > 2 else 'RisaMic-%s' % name)
    dist = Path('dist')
    if name == 'macos' and (dist / 'RisaMic.app').exists():
        src = dist / 'RisaMic.app'
    else:
        src = dist / 'RisaMic'
    if not src.exists():
        print('No existe', src)
        return 1
    arcroot = src.name
    out.parent.mkdir(parents=True, exist_ok=True)
    s = str(out).lower()
    if s.endswith('.tar.gz') or s.endswith('.tgz') or s.endswith('.tar'):
        with tarfile.open(out, 'w:gz' if not s.endswith('.tar') else 'w') as tf:
            tf.add(src, arcname=arcroot)
    else:
        if not s.endswith('.zip'):
            out = out.with_suffix('.zip')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for p in src.rglob('*'):
                if p.is_file():
                    zf.write(p, Path(arcroot) / p.relative_to(src))
    print('Creado %s (%.1f MB)' % (out, out.stat().st_size / 1048576.0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
