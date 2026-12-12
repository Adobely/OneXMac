@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "EFI\OC\Tools\X1Layout.efi" goto failed
if not exist "EFI\OC\config.plist" goto failed
if not exist "Profiles\InstallQHD\config.plist" goto failed
echo OneXMac v14.1 - only changes "%CD%\EFI\OC\config.plist"
echo 1   Install QHD   2560x1440   1x   Wi-Fi off
echo 2   Install HD    1920x1080   1x   Wi-Fi off
echo 3   Desktop QHD   2560x1440        Wi-Fi off
echo 4   Desktop HD    1920x1080        Wi-Fi off
echo 5   Desktop QHD   2560x1440        Wi-Fi on (Tahoe 26.4+)
echo 6   Desktop HD    1920x1080        Wi-Fi on (Tahoe 26.4+)
echo Q   Cancel
choice /c 123456Q /n /m "Select: "
set "selection=%errorlevel%"
set "name="
if "%selection%"=="1" set "name=InstallQHD"
if "%selection%"=="2" set "name=InstallHD"
if "%selection%"=="3" set "name=QHD"
if "%selection%"=="4" set "name=HD"
if "%selection%"=="5" set "name=QHDWiFi"
if "%selection%"=="6" set "name=HDWiFi"
if not defined name goto cancel
if not exist "Profiles\%name%\config.plist" goto failed
copy /b /y "Profiles\%name%\config.plist" "EFI\OC\config.plist" >nul || goto failed
fc /b "Profiles\%name%\config.plist" "EFI\OC\config.plist" >nul || goto failed
echo Selected %name%. Eject the USB before rebooting.
pause
:cancel
popd
exit /b 0
:failed
echo Check the v14.1 USB. Do not boot if the copy failed.
pause
popd
exit /b 1
