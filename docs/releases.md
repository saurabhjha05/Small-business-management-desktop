# Release history

## v0.6.3 — Windows in-place update

[Windows installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.6.3/Saurabh-Stationery-Setup-0.6.3.exe) · [Upgrade guide](installation.md)

- Includes the original icon for setup, Windows shortcuts and the dashboard.
- Keeps the 0.6 installation folder and stops running 0.6 services during setup. Settings links to future releases.
- Limits cash reminders to 1 PM and 8 PM IST, with no snooze or overnight prompts.

## v0.6.2 — Windows branding and time checks

[Windows installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.6.2/Saurabh-Stationery-Setup-0.6.2.exe) · [Upgrade guide](installation.md)

- Setup now prefers Saurabh-Stationery(2).ico over the earlier copy. It uses fresh icon paths for the Windows shortcuts and browser to avoid cached artwork. The installer itself retains its default icon.
- The clock, calendar and greeting all use Asia/Kolkata. Night begins at 10 PM and ends at 5 AM. Morning, afternoon and evening begin at 5 AM, noon and 5 PM.
- Automated checks cover live time changes in a non-Indian browser timezone, accounting, backups, Windows icon import with a test file and phone reconnection.


## v0.6.1 — Windows greeting and logo

[Windows installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.6.1/Saurabh-Stationery-Setup-0.6.1.exe) · [Upgrade guide](installation.md)

- The dashboard says “Good night” between 10 PM and 5 AM IST. It refreshes the greeting when the window regains focus.
- Select an original Windows icon during setup for the app sidebar, browser tab and Windows shortcuts. Setup uses a local copy and keeps the previous icon if none is selected.
- The Android companion and pairing protocol are unchanged.

## v0.6 — Windows dashboard and cash reminders

[Windows installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.6/Saurabh-Stationery-Setup-0.6.exe) · [Upgrade guide](installation.md) · [All 200 tips](../desktop/Growth-tips.md)

- Six-hour cash check with snooze, pause and direct cash billing.
- Local IST clock and greeting, Stationery shortcut and notebook-and-pencil logo.
- Offline business tips for Uttam Nagar replace Ask MEENA on desktop. Turn any tip into a reminder.
- The Android v0.4 pairing interface is unchanged. Keep your existing app.

## v0.5 — Windows desktop

[Download the Windows installer](https://github.com/saurabhjha05/Small-business-management-desktop/releases/download/v0.5/Saurabh-Stationery-Setup-0.5.exe). See the [upgrade guide](installation.md) before switching versions.

- Passport Photos now has two direct actions, Offline and Online. Offline runs MODNet locally. Online uses a saved Cutout Labs key and asks before sending the image.
- The full image fits the frame by default. Include, Erase and Undo let the operator correct individual areas.
- The installer includes billing, printing, reports and separate practice mode. It can reuse a saved photo-studio key under the same Windows login.
- The Windows installer is unsigned. No live customer photos or production API credentials are used by the build tests.
- This is a Windows release. The Android release remains v0.4.

## v0.3 — Desktop installer and MEENA companion

Expected assets:

- `Saurabh-Stationery-Setup-0.3.exe` (93,801,472 bytes)
- `MEENA-0.3.apk` (222,180 bytes)
- `Saurabh-Stationery.ico`

### Highlights

- Per-user Windows installer with custom icon, desktop and Start menu shortcuts.
- Optional startup at sign-in and no console during normal use.
- Business and practice databases are separated; program reinstall and uninstall are designed to preserve records.
- Matching Android icon and branding, practice mode and transaction review.
- APK retains the earlier signing certificate for in-place updates.

### Validation

Isolated installer tests passed for installation, shortcuts, background startup, reinstallation, and removal while retaining the test database. APK v2 and v3 signatures and archive alignment were verified. Real Android installation, Google Play Protect assessment, specific printer drivers and shop computer performance remain outstanding.

## v0.2 — Portable Windows build

Expected asset:

- `Saurabh-Stationery-0.2.zip` (88,507,680 bytes)

### Highlights

- Direct Windows launch and separate guided practice mode.
- MODNet offline portrait segmentation with optional online background removal.
- Combined PDF preview and bounded worker execution for print processing.
- Editable rates, ledger, reports, Excel export, reminders and backups.

### Validation

Local tests verified PDF combination, A4 passport photo output, ledger calculations, payment matching and export. Complete online background removal and physical printer output were not verified.
