@echo off
rem 文字化けを防ぐために、文字コードをUTF-8に設定する
chcp 65001 > nul

rem このバッチファイルがある場所を基準にパスを設定
set SCRIPT_DIR=%~dp0

rem ポータブルPythonでrun.pyを実行
"%SCRIPT_DIR%portable_python\python.exe" "%SCRIPT_DIR%run.py"

echo.
echo サーバーを終了しました。
pause