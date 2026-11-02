@echo off
rem =============================================
rem setup_autostart.bat（Card Management の自動起動の登録）
rem 更新日: 2026-10-15
rem 変更履歴:
rem   2026-10-15 v0.2 エラー対策。Python の場所を for /f の中で調べるのをやめ、一時ファイルに書き出して読む形にした
rem                   （for /f の中の括弧で止まることがあるため）。python が無ければ py でも探す。
rem                   括弧のブロックをやめて goto で分岐し、各手順の結果を [1/4] のように表示する。
rem   2026-10-15 v0.1 新規作成。Windows にサインインしたら Card Management が自動で起動するよう、
rem                   スタートアップに「Card Management」のショートカットを作る（黒い画面は出さない pythonw で起動）。
rem 使い方:
rem   登録 … このファイルをダブルクリック
rem   解除 … 黒い画面で  setup_autostart.bat /remove
rem =============================================
setlocal
chcp 932 >nul
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LNK=%STARTUP%\Card Management.lnk"
set "TMPF=%TEMP%\card_management_python.txt"

if /i "%~1"=="/remove" goto remove

echo.
echo === Card Management の自動起動を登録します ===
echo フォルダ : %APPDIR%
echo.

echo [1/4] Card Management.py を確かめています ...
if not exist "%APPDIR%\Card Management.py" goto err_nofile
echo       OK

echo [2/4] Python を探しています ...
set "PY="
if exist "%TMPF%" del "%TMPF%"
python -c "import sys;print(sys.executable)" > "%TMPF%" 2>nul
set /p PY=<"%TMPF%"
if not defined PY py -c "import sys;print(sys.executable)" > "%TMPF%" 2>nul
if not defined PY set /p PY=<"%TMPF%"
if exist "%TMPF%" del "%TMPF%"
if not defined PY goto err_nopython
set "PYW=%PY:python.exe=pythonw.exe%"
if not exist "%PYW%" goto err_nopythonw
echo       OK : %PYW%

echo [3/4] config.env を確かめています ...
if not exist "%APPDIR%\config.env" echo       [注意] config.env がありません。DB のパスワードを書いた config.env を同じフォルダに置いてください。
if exist "%APPDIR%\config.env" findstr /c:"ここにPostgreSQLのパスワード" "%APPDIR%\config.env" >nul
if exist "%APPDIR%\config.env" if not errorlevel 1 echo       [注意] config.env の DB_PASSWORD がまだ書かれていません。
echo       OK

echo [4/4] スタートアップにショートカットを作っています ...
if not exist "%STARTUP%" goto err_nostartup
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut($env:LNK); $s.TargetPath=$env:PYW; $s.Arguments=[char]34+$env:APPDIR+'\Card Management.py'+[char]34; $s.WorkingDirectory=$env:APPDIR; $s.Description='Card Management'; $s.Save()"
if errorlevel 1 goto err_lnk
if not exist "%LNK%" goto err_lnk
echo       OK : %LNK%
echo.
echo 登録しました。次に Windows にサインインしたときから、Card Management が自動で起動します。
echo PostgreSQL の準備ができるまで、アプリが最大60秒待ってからつなぎます。
echo.
choice /c YN /m "今すぐ Card Management を起動しますか"
if errorlevel 2 goto end
start "" "%PYW%" "%APPDIR%\Card Management.py"
goto end

:err_nofile
echo       [エラー] "%APPDIR%\Card Management.py" が見つかりません。
echo                このファイルを Card Management.py と同じフォルダに置いてから実行してください。
goto end

:err_nopython
echo       [エラー] python が見つかりません。黒い画面で python と打って動くか確かめてください。
goto end

:err_nopythonw
echo       [エラー] pythonw.exe が見つかりません。
echo                python の場所: %PY%
goto end

:err_nostartup
echo       [エラー] スタートアップのフォルダが見つかりません: %STARTUP%
goto end

:err_lnk
echo       [エラー] ショートカットを作れませんでした。上に出ている赤い文字（PowerShell のエラー）を確かめてください。
goto end

:remove
echo.
if not exist "%LNK%" goto remove_none
del "%LNK%"
echo 自動起動を解除しました。
goto end

:remove_none
echo 自動起動は登録されていません。

:end
echo.
pause
endlocal
