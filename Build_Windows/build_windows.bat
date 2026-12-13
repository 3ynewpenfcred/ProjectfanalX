@echo off
setlocal

set "PROJECT_DIR=%~dp0..\Source\Frontend"
set "APK_SOURCE=%PROJECT_DIR%\app\build\outputs\apk\debug\app-debug.apk"
set "APK_DEST=%~dp0Biomechanics-App-debug.apk"

pushd "%PROJECT_DIR%" || exit /b 1
call gradlew.bat :app:assembleDebug
if errorlevel 1 (
    popd
    exit /b 1
)
popd

if not exist "%APK_SOURCE%" (
    echo Build completed, but APK was not found: "%APK_SOURCE%"
    exit /b 1
)

copy /Y "%APK_SOURCE%" "%APK_DEST%" >nul
if errorlevel 1 exit /b 1

echo APK created: "%APK_DEST%"
exit /b 0
