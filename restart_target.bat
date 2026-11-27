@echo off
REM Wrapper so --restart-cmd works from PowerShell/cmd without depending on `bash`
REM resolving to WSL. Invokes Git Bash by full path and runs restart_target.sh,
REM which lives next to this file (%~dp0 = this batch file's own directory).
"C:\Program Files\Git\bin\bash.exe" "%~dp0restart_target.sh"
