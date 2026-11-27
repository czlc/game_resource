@echo off
rem Opens the asset browser with delete enabled (tools/serve_browse.py). Close this window to stop.
chcp 65001 >nul
cd /d "%~dp0"
title 资源浏览
python tools\serve_browse.py --open
if errorlevel 1 pause
