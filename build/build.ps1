# Build reproducible de RisaMic (Windows x64)
# Uso:  powershell -ExecutionPolicy Bypass -File build\build.ps1
# Requisitos: Python 3.11 + paquetes (sounddevice, numpy, pillow, pystray, pyinstaller),
#             Inno Setup 6 (tools\InnoSetup\ISCC.exe), redist\ffmpeg (LGPL) y redist\vbcable.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Output '== 1/4 Icono =='
if (Test-Path 'run_risamic.py') { python run_risamic.py --make-icon } else { python -m risamic --make-icon }

Write-Output '== 2/4 Autoprueba desde codigo fuente =='
python run_risamic.py --selftest

Write-Output '== 3/4 PyInstaller =='
python -m PyInstaller --noconfirm --clean RisaMic.spec

Write-Output '== 4/4 Instalador Inno Setup =='
$iscc = Join-Path $root 'tools\InnoSetup\ISCC.exe'
if (-not (Test-Path $iscc)) { throw "No se encuentra $iscc (instala Inno Setup 6 en tools\InnoSetup)" }
& $iscc (Join-Path $root 'installer\RisaMic.iss') | Out-Host
if ($LASTEXITCODE -ne 0) { throw 'ISCC fallo' }

$setup = Join-Path $root ('dist_installer\RisaMic_Setup_' + ((Select-String -Path 'installer\RisaMic.iss' -Pattern '#define MyAppVersion "([^"]+)"').Matches[0].Groups[1].Value) + '.exe')
Write-Output ("LISTO: " + $setup)
