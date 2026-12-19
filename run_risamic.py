# -*- coding: utf-8 -*-
"""Lanzador de RisaMic (también es el script de entrada para PyInstaller)."""
import sys

from risamic.__main__ import main

if __name__ == '__main__':
    sys.exit(main())
