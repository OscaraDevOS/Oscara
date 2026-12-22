@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Oscara Beta 8.1 - Reassemble and check the ISO
echo This creates an ISO in this folder. It does not write to a USB drive.
if exist "oscara-os-1.0-beta.8.1-amd64.iso" goto verify
if exist "oscara-os-1.0-beta.8.1-amd64.iso.partial" (
  echo A previous .partial file exists. Move it away and try again.
  goto failed
)
for %%F in (oscara-os-1.0-beta.8.1-amd64.iso.part01 oscara-os-1.0-beta.8.1-amd64.iso.part02 oscara-os-1.0-beta.8.1-amd64.iso.part03 oscara-os-1.0-beta.8.1-amd64.iso.part04 oscara-os-1.0-beta.8.1-amd64.iso.part05 oscara-os-1.0-beta.8.1-amd64.iso.part06 oscara-os-1.0-beta.8.1-amd64.iso.part07 oscara-os-1.0-beta.8.1-amd64.iso.part08 oscara-os-1.0-beta.8.1-amd64.iso.part09 oscara-os-1.0-beta.8.1-amd64.iso.part10 oscara-os-1.0-beta.8.1-amd64.iso.part11 oscara-os-1.0-beta.8.1-amd64.iso.part12) do if not exist "%%F" (
  echo Missing %%F. Extract the whole ZIP into one folder first.
  goto failed
)
copy /b oscara-os-1.0-beta.8.1-amd64.iso.part01+oscara-os-1.0-beta.8.1-amd64.iso.part02+oscara-os-1.0-beta.8.1-amd64.iso.part03+oscara-os-1.0-beta.8.1-amd64.iso.part04+oscara-os-1.0-beta.8.1-amd64.iso.part05+oscara-os-1.0-beta.8.1-amd64.iso.part06+oscara-os-1.0-beta.8.1-amd64.iso.part07+oscara-os-1.0-beta.8.1-amd64.iso.part08+oscara-os-1.0-beta.8.1-amd64.iso.part09+oscara-os-1.0-beta.8.1-amd64.iso.part10+oscara-os-1.0-beta.8.1-amd64.iso.part11+oscara-os-1.0-beta.8.1-amd64.iso.part12 oscara-os-1.0-beta.8.1-amd64.iso.partial
if errorlevel 1 goto failed
powershell.exe -NoProfile -NonInteractive -Command "if ((Get-FileHash -LiteralPath 'oscara-os-1.0-beta.8.1-amd64.iso.partial' -Algorithm SHA256 -ErrorAction Stop).Hash -ne '4d0ee5db3736d979b09ecaac9988595a41cfb5923e5f75a89f95b01d3610b4f8') {exit 1}"
if errorlevel 1 goto failed
ren "oscara-os-1.0-beta.8.1-amd64.iso.partial" "oscara-os-1.0-beta.8.1-amd64.iso"
if errorlevel 1 goto failed
goto success
:verify
powershell.exe -NoProfile -NonInteractive -Command "if ((Get-FileHash -LiteralPath 'oscara-os-1.0-beta.8.1-amd64.iso' -Algorithm SHA256 -ErrorAction Stop).Hash -ne '4d0ee5db3736d979b09ecaac9988595a41cfb5923e5f75a89f95b01d3610b4f8') {exit 1}"
if errorlevel 1 goto failed
:success
echo SHA-256 verified. Ready to use:
echo oscara-os-1.0-beta.8.1-amd64.iso
pause
exit /b 0
:failed
echo Assembly or verification failed. Do not boot an unverified image.
echo Check the parts, available space and PowerShell, then try again.
pause
exit /b 1
