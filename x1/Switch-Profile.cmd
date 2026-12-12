@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "EFI\OC\Kexts\AirportItlwm-X1-Tahoe.kext\Contents\Info.plist" goto failed
if not exist "EFI\OC\config.plist" goto failed
if not exist "Profiles\Daily\config.plist" goto failed
echo OneXMac X1 Air v13 - change only "%CD%\EFI\OC\config.plist"
echo 1   Daily - panel rotation support, IntelXe + BE201
echo 2   NoWiFi - same display, Wi-Fi off
echo 3   External - 1080p, rotation support, Wi-Fi on
echo 4   Setup - v12.1 external 1080p, no scaling, Wi-Fi off
echo 5   Rescue - no IntelXeFB, Wi-Fi off
echo 6   Original - original v12 config
echo Q   Cancel
choice /c 123456Q /n /m "Select: "
set "selection=%errorlevel%"
set "name="
if "%selection%"=="1" set "name=Daily"
if "%selection%"=="2" set "name=NoWiFi"
if "%selection%"=="3" set "name=External"
if "%selection%"=="4" set "name=Setup"
if "%selection%"=="5" set "name=Rescue"
if "%selection%"=="6" set "name=Original"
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
echo Could not switch. Check the extracted v13 USB files before booting.
pause
popd
exit /b 1
