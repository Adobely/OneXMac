@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "EFI\OC\Tools\X1Modes.efi" goto failed
if not exist "EFI\OC\config.plist" goto failed
if not exist "Profiles\Original\config.plist" goto failed
echo OneXMac v12.1 - Change only "%CD%\EFI\OC\config.plist"
echo 1   External - 1920x1080, native-only IntelXeFB
echo 2   External - Max, native-only IntelXeFB
echo 3   Internal - 1600x2560 portrait, disconnect the external monitor
echo 4   Setup only - Max, firmware display without IntelXeFB
echo 5   Restore original v12 config
echo Q   Cancel
choice /c 12345Q /n /m "Select: "
set "selection=%errorlevel%"
set "name="
if "%selection%"=="1" set "name=External-1080p"
if "%selection%"=="2" set "name=External-Max"
if "%selection%"=="3" set "name=Internal-portrait"
if "%selection%"=="4" set "name=Setup-GOP"
if "%selection%"=="5" set "name=Original"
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
echo Could not switch. Check the extracted v12.1 USB files before booting.
pause
popd
exit /b 1
