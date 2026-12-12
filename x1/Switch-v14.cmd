@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "EFI\OC\Tools\X1Layout.efi" goto failed
if not exist "EFI\OC\config.plist" goto failed
if not exist "Profiles\Start\config.plist" goto failed
echo OneXMac v14 - only changes "%CD%\EFI\OC\config.plist"
echo 1  Start     Original screen mode, IntelXe, no Wi-Fi
echo 2  Panel     Try IntelXeFB before login - before GPU install ONLY
echo 3  Daily     Start + BE201 Wi-Fi on Tahoe 26.4 or later
echo 4  Both      Panel + BE201 - before GPU install ONLY
echo 5  Rescue    No IntelXe, no IntelXeFB, no Wi-Fi
echo 6  Original  Exact v12 config, 5 second picker
echo 7  Fit       Optional firmware 1200x1600 test, no Wi-Fi
echo Q  Cancel
choice /c 1234567Q /n /m "Select: "
set "selection=%errorlevel%"
set "name="
if "%selection%"=="1" set "name=Start"
if "%selection%"=="2" set "name=Panel"
if "%selection%"=="3" set "name=Daily"
if "%selection%"=="4" set "name=Both"
if "%selection%"=="5" set "name=Rescue"
if "%selection%"=="6" set "name=Original"
if "%selection%"=="7" set "name=Fit"
if not defined name goto cancel
if not exist "Profiles\%name%\config.plist" goto failed
copy /b /y "Profiles\%name%\config.plist" "EFI\OC\config.plist" >nul || goto failed
fc /b "Profiles\%name%\config.plist" "EFI\OC\config.plist" >nul || goto failed
echo Selected %name%. Safely eject the USB before rebooting.
pause
:cancel
popd
exit /b 0
:failed
echo Check the full v14 USB. Do not boot if the copy failed.
pause
popd
exit /b 1
