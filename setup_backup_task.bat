@echo off
rem =============================================
rem setup_backup_task.bat（DBバックアップを毎日自動で動かす登録）
rem 更新日: 2026-11-20
rem 変更履歴:
rem   2026-11-20 v0.3 毎日動かす時刻を 09:30 → 10:00 に。
rem   2026-11-20 v0.2 09:30 にパソコンが寝ていた・電源が切れていた日は、次に起動したときにすぐ動くようにした（StartWhenAvailable）。
rem                   電池で動いているノートでも止めない。
rem   2026-10-25 v0.1 新規作成。db_backup.py を毎日 10:00 に動かすよう、Windows のタスク スケジューラに登録する。
rem 使い方:
rem   登録 … このファイルを黒い画面で実行（時刻を変えるときは  setup_backup_task.bat 21:00  のように指定）
rem   解除 … setup_backup_task.bat /remove
rem =============================================
setlocal
chcp 932 >nul
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"
set "TASK=CardManagement_DB_Backup"
set "TMPF=%TEMP%\card_management_python.txt"
set "AT=10:00"
if /i "%~1"=="/remove" goto remove
if not "%~1"=="" set "AT=%~1"

echo.
echo === DBバックアップを毎日 %AT% に動かすよう登録します ===
echo.
echo [1/3] db_backup.py を確かめています ...
if not exist "%APPDIR%\db_backup.py" goto err_nofile
echo       OK

echo [2/3] Python を探しています ...
set "PY="
if exist "%TMPF%" del "%TMPF%"
python -c "import sys;print(sys.executable)" > "%TMPF%" 2>nul
set /p PY=<"%TMPF%"
if not defined PY py -c "import sys;print(sys.executable)" > "%TMPF%" 2>nul
if not defined PY set /p PY=<"%TMPF%"
if exist "%TMPF%" del "%TMPF%"
if not defined PY goto err_nopython
set "PYW=%PY:python.exe=pythonw.exe%"
if not exist "%PYW%" set "PYW=%PY%"
echo       OK : %PYW%

echo [3/3] タスク スケジューラに登録しています ...
schtasks /create /f /sc daily /st %AT% /tn "%TASK%" /tr "\"%PYW%\" \"%APPDIR%\db_backup.py\"" >nul
if errorlevel 1 goto err_task
powershell -NoProfile -Command "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Set-ScheduledTask -TaskName '%TASK%' -Settings $s | Out-Null" >nul 2>nul
echo       OK : タスク名 %TASK%（毎日 %AT%。その時刻に動けなかった日は、次に起動したときに動きます）
echo.
choice /c YN /m "今すぐ1回バックアップしてみますか"
if errorlevel 2 goto end
"%PY%" "%APPDIR%\db_backup.py"
echo.
echo アプリのタブの行の右端に「バックアップ更新」が出ます（アプリを開き直すと反映されます）。
goto end

:err_nofile
echo       [エラー] "%APPDIR%\db_backup.py" が見つかりません。
goto end
:err_nopython
echo       [エラー] python が見つかりません。
goto end
:err_task
echo       [エラー] タスクを登録できませんでした。黒い画面を「管理者として実行」して、もう一度試してください。
goto end

:remove
schtasks /delete /f /tn "%TASK%" >nul 2>nul
if errorlevel 1 (echo 登録されていません。) else (echo 毎日のバックアップを解除しました。)

:end
echo.
pause
endlocal
