@echo off
uv run --project "%~dp0." testing-tools %*
exit /b %ERRORLEVEL%
