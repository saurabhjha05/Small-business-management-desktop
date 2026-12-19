@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
title Saurabh Stationery - Private Android Signing
echo.
echo Saurabh Stationery 0.4 - release signing
echo This creates a private signing key on this PC only.
echo Keep your key and its password safe for all future updates.
echo.
set "UNSIGNED=%~dp0Saurabh-Stationery-0.4-unsigned.apk"
set "OUTPUT=%~dp0Saurabh-Stationery-0.4.apk"
set "KEYDIR=%LOCALAPPDATA%\SaurabhStationery\Signing"
set "KEYFILE=%KEYDIR%\saurabh-stationery-release.p12"
set "KEYTOOL="
set "SIGNER="
if not exist "%UNSIGNED%" (
  echo ERROR: Extract the entire signing kit ZIP before running this file.
  goto failed
)
if exist "%JAVA_HOME%\bin\keytool.exe" set "KEYTOOL=%JAVA_HOME%\bin\keytool.exe"
if not defined KEYTOOL if exist "%ProgramFiles%\Android\Android Studio\jbr\bin\keytool.exe" set "KEYTOOL=%ProgramFiles%\Android\Android Studio\jbr\bin\keytool.exe"
if not defined KEYTOOL for /f "delims=" %%I in ('where keytool.exe 2^>nul') do if not defined KEYTOOL set "KEYTOOL=%%I"
if not defined KEYTOOL for /d %%D in ("%ProgramFiles%\Java\jdk*" "%ProgramFiles%\Eclipse Adoptium\jdk*" "%ProgramFiles%\Microsoft\jdk*") do if exist "%%~fD\bin\keytool.exe" set "KEYTOOL=%%~fD\bin\keytool.exe"
if not defined KEYTOOL if exist "%USERPROFILE%\Documents\Codex\2026-12-18\i-want-to-build-a-website" for /r "%USERPROFILE%\Documents\Codex\2026-12-18\i-want-to-build-a-website" %%I in (keytool.exe) do if not defined KEYTOOL if exist "%%~fI" set "KEYTOOL=%%~fI"
if not defined KEYTOOL (
  echo ERROR: Java JDK was not found. Install Android Studio and its bundled JDK.
  goto tools_missing
)
for %%I in ("%KEYTOOL%") do set "JAVA=%%~dpIjava.exe"
if not exist "%JAVA%" (
  echo ERROR: java.exe not found alongside keytool.exe.
  goto tools_missing
)
for %%S in ("%ANDROID_SDK_ROOT%" "%ANDROID_HOME%" "%LOCALAPPDATA%\Android\Sdk") do if exist "%%~fS\build-tools\35.0.0\lib\apksigner.jar" set "SIGNER=%%~fS\build-tools\35.0.0\lib\apksigner.jar"
if not defined SIGNER for %%S in ("%ANDROID_SDK_ROOT%" "%ANDROID_HOME%" "%LOCALAPPDATA%\Android\Sdk") do if exist "%%~fS\build-tools" for /d %%D in ("%%~fS\build-tools\*") do if exist "%%~fD\lib\apksigner.jar" set "SIGNER=%%~fD\lib\apksigner.jar"
if not defined SIGNER if exist "%USERPROFILE%\Documents\Codex\2026-12-18\i-want-to-build-a-website" for /r "%USERPROFILE%\Documents\Codex\2026-12-18\i-want-to-build-a-website" %%I in (apksigner.jar) do if not defined SIGNER if exist "%%~fI" set "SIGNER=%%~fI"
if not defined SIGNER (
  echo ERROR: Android APK signing tool not found.
  goto tools_missing
)
if exist "%OUTPUT%" (
  echo An output APK already exists. Verifying it without replacing it.
  "%JAVA%" -jar "%SIGNER%" verify --verbose --print-certs "%OUTPUT%"
  if errorlevel 1 goto failed
  goto done
)
if not exist "%KEYDIR%" mkdir "%KEYDIR%"
if not exist "%KEYDIR%" goto failed
if exist "%KEYFILE%" goto sign
echo A new permanent key will be created here:
echo "%KEYFILE%"
echo Enter a strong password when prompted. Save it privately.
echo The password will not appear while typing.
echo.
"%KEYTOOL%" -genkeypair -alias saurabh-stationery -keyalg RSA -keysize 3072 -validity 10950 -storetype PKCS12 -keystore "%KEYFILE%" -dname "CN=Saurabh Stationery"
if errorlevel 1 goto failed
if not exist "%KEYFILE%" goto failed
:sign
echo.
echo Signing release. Enter your signing-key password.
"%JAVA%" -jar "%SIGNER%" sign --ks "%KEYFILE%" --ks-key-alias saurabh-stationery --out "%OUTPUT%" "%UNSIGNED%"
if errorlevel 1 goto failed
"%JAVA%" -jar "%SIGNER%" verify --verbose --print-certs "%OUTPUT%"
if errorlevel 1 goto failed
:done
echo.
echo SUCCESS: Signature verified.
echo APK: "%OUTPUT%"
echo PRIVATE KEY: "%KEYFILE%"
echo Back up the private key and password separately. Do not share or upload the key.
echo You may share the signed APK file.
echo.
explorer.exe /select,"%OUTPUT%"
pause
exit /b 0
:tools_missing
echo.
echo Install the free Android Studio from https://developer.android.com/studio
echo In SDK Manager, install Android SDK Build-Tools 35.0.0.
echo Then double-click this file again.
:failed
echo.
echo Signing not completed. Do not install an unsigned or unverified APK.
echo Keep any existing private key. Do not delete it.
pause
exit /b 1
