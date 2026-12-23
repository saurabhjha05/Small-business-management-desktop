# Installation and local operation

The existing builds were designed for Windows 10/11 x64. The target shop uses a basic processor, 4 GB RAM and a hard disk; performance on that exact machine still requires verification. Android companion support starts at Android 8.0 (API 26).

## Windows v0.6.2

1. In the old Windows app, select **Settings → Back up now**. Finish any pending jobs. Use its Start menu shortcut to stop the old service. Disable the old sign-in startup entry if enabled.
2. Download the [Windows x64 installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.6.2/Saurabh-Stationery-Setup-0.6.2.exe) and run it under the same Windows login. On the **Original shop logo** page, check the selected .ico or browse to the file. Setup looks for Saurabh-Stationery(2).ico or Saurabh-Stationery (2).ico beside the installer, in Downloads and on the desktop. If you renamed the file, use Browse. The file stays on the PC. Leave the field empty to keep the existing icon. Choose your preferred shortcuts. The installer includes Python, the offline model and the desktop modules.
3. Start **Saurabh Stationery 0.6.2**. Confirm your rates and transactions before entering new sales. For testing, use **Practice 0.6.2** instead.
4. Use **Passport Photos → Offline** or **Online**. The first business launch attempts to import the encrypted Cutout Labs key from the separate photo editor if there is no existing key. Use **Settings → Online background removal** to check or replace it.

The installed app uses the existing per-user Data and Practice folders described below. It creates a separate before-0.6.2.db snapshot in Backups when it detects an existing shop.db. A portable Private database is not automatically imported. If the ledger appears empty unexpectedly, stop and check the original data location before entering new sales.

The Start menu has separate stop shortcuts for the business and practice services. Closing a browser window leaves the service running. The patch reuses the 0.6 installation directory. Stop the service before reinstalling any previous build. Do not run two versions against the same shop at once.

## Dashboard and phone

The main cash reminder works while the shop service is running. Use the **Reminders** page to pause or resume. When you close the browser, the shop service can still show a Windows reminder. Stopping the service or switching off the PC pauses delivery. A missed check is shown once on the next launch.

Android v0.4 needs no update for this dashboard. Existing phone pairing uses the stored Windows data, certificate and token. The phone may briefly show the shop as unavailable while the service restarts. If the PC has moved to another address or the saved connection has been reset, open Settings and pair again.

## Windows v0.3

After obtaining the installer from the release assets, launch it and choose whether to create a shortcut and start the local service at Windows sign-in. Click Install. The bundled runtime and model do not need a separate Python installation.

Open Saurabh Stationery using the desktop or Start menu shortcut. The normal service uses `http://127.0.0.1:8741/`. The separate v0.3 practice mode uses `http://127.0.0.1:8745/`. The program can launch with an Edge or Chrome application window where available.

## Portable v0.2

Use Extract All on the download. Open `Start.cmd` for ordinary sales or `Preview.cmd` for practice data. Keep the console open. The practice server uses port 8743.

## Phone pairing

Connect the Android phone and computer to the same private shop Wi-Fi. Open Settings in the Windows application, select Pair phone and compare the displayed certificate fingerprint. Enter the computer address, fingerprint and temporary pairing code in the Android app. Do not forward the server port to the public Internet. Payment alerts are optional and should be checked against the original merchant app.

## Data and backup

The installer stores business data under the Windows user's local application data folder in `Saurabh Stationery/Data` and practice data in `Saurabh Stationery/Practice`. Back up the database to a separate protected storage device regularly. For migration from the portable application, stop both services, preserve the original files and copy the portable business data into an empty destination. Never overwrite an existing ledger blindly.

Uninstallation is designed to retain business and practice records. Closing the Windows app window does not stop the local server; use the Start menu's Stop background service shortcut when needed.

## Printers and background removal

Test page size, duplex support, output and physical photo dimensions on the actual printer. Preview mode provides a combined PDF and lets the Windows/browser print dialog handle the printer choice. With a physical printer, driver support determines direct print behaviour. Confirm payment separately from a print submission.

Offline portrait matting requires no API key. For optional online processing, add your own provider key in Settings. Only use customer photos with authorization. Clear temporary files after use.

## Android installation

Use the APK from a trusted release and leave Play Protect enabled. The application requests Internet and network state permissions. Notification listener access is optional and subject to Android security controls. The speech recognition service may process audio online. Never grant unnecessary access to an unfamiliar application.
