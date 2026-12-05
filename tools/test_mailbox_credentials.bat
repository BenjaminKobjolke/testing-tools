@echo off
REM Checks the mailbox settings: log in, send a mail to itself, wait for it, delete it.
REM Usage: tools\test_mailbox_credentials.bat [--env-file PATH] [--timeout 120]
REM Without arguments it uses the .env in the project root, if there is one.
set ARGS=%*
if "%~1"=="" if exist "%~dp0..\.env" set ARGS=--env-file "%~dp0..\.env"
call "%~dp0..\start.bat" mailbox selftest %ARGS%
set RESULT=%ERRORLEVEL%
echo.
if %RESULT% neq 0 (
    echo Mailbox credentials test FAILED, exit code %RESULT%
) else (
    echo Mailbox credentials test passed
)
exit /b %RESULT%
