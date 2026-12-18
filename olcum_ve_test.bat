@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% --version > perf_sonuc.txt 2>&1
%PY% perf.py >> perf_sonuc.txt 2>&1
%PY% test_senaryolari.py . "%TEMP%\bt_test.json" > test_sonuc.txt 2>&1
