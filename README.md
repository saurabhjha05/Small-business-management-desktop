# Small Business Management Desktop App

A local-first point-of-service and business management application for small retail shops, stationery stores and print service providers. Originally developed as **Saurabh Stationery**, with **MEENA** as the optional Android companion.

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-blue)
![Mobile](https://img.shields.io/badge/companion-Android%208%2B-green)
![Data](https://img.shields.io/badge/data-SQLite-003B57)
![Deployment](https://img.shields.io/badge/deployment-local--first-09846b)

## Overview

Small retail shops need dependable tools for everyday work. This project brings document printing, passport-photo preparation, checkout, sales tracking and cash reconciliation into a single lightweight desktop interface. The desktop computer hosts a local service and keeps the business ledger in SQLite. A paired Android phone can submit entries over the shop's private Wi-Fi network.

The application is designed around low-cost operation, large readable controls and minimal typing. Most core workflows do not depend on a cloud server or a recurring software subscription.

## Windows photo update

The [Windows build](https://github.com/saurabhjha05/Small-business-management-desktop/actions/workflows/portrait.yml?query=branch%3Adesktop-portrait-fix) tests the photo editor in the main desktop app and in a separate photo-only mode. Sign in to GitHub and open a successful run to download the **Saurabh-Stationery-Photo-Studio-Windows-x64** artifact. Extract the entire ZIP before running **Start-Photos.cmd**. This opens the same editor on port 8747 with separate settings under `%LOCALAPPDATA%\StationeryPhotoStudio`. Existing installations and shop records are unchanged. See [photo instructions](desktop/Photos.txt).

By default, the app keeps the whole photo inside the print border, including after rotation. Switching print sizes or selecting **Fit photo** resets framing. Manually zoom or pan for a tighter composition. Check the preview before printing. **Include** restores original pixels, **Erase** removes unwanted background and **Undo** reverses up to five strokes.

Offline portrait detail uses two MODNet passes on the CPU. Fast mode uses one. Online processing requires an explicit selection and confirmation. [Cutout Labs](https://www.cutoutlabs.com/docs) and [Clear Backdrop](https://clearbackdrop.com/api) have separate keys in Settings. Cutout Labs supports a key check without a photo. Review its [privacy notice](https://www.cutoutlabs.com/privacy) before uploading identifiable photos.

## Source code

Use the [desktop source on this branch](desktop/) for the portrait update. The historical Shop-source.zip predates these changes. On Windows x64 with Python 3.12 and a fresh virtual environment, run the following commands from the desktop directory.

```powershell
python -m pip install -r requirements.txt
python portrait.py
python shop.py --photos
```

The setup command downloads the pinned MODNet weights and verifies their SHA-256 digest. Offline removal requires no downloads after setup. To run the complete source app on port 8741, stop any other instance on that port and run `python shop.py`. It defaults to a separate `Private` directory in the source folder. Keep existing business records separate from development copies.

The [Android manifest](android/app/src/main/AndroidManifest.xml) declares version 0.1. The snapshot excludes Gradle build files, installer sources, model weights, and bundled dependencies. It has not been verified against the v0.2 or v0.3 builds. The feature descriptions below cover the wider pilot project.

## Features

| Module | Capabilities |
| --- | --- |
| Print centre | PDF queue, page ranges, copy counts, batch assembly, colour and duplex options, editable quotes and PDF preview |
| Passport photo studio | Offline portrait segmentation, manual crop and colour adjustments, A4 layouts, Word and PDF export |
| Sales and billing | Quick transactions, cash and UPI tracking, expenses, receipts and editable service prices |
| Daily closing | Opening and closing cash, expected balance, discrepancy tracking and database backups |
| Reports | Category-level sales trends, item quantities and Excel export |
| MEENA Android companion | Voice or typed entries, editable transaction suggestions and confirmation |
| Payment review | Optional Paytm for Business and Google Pay for Business notification parsing with human verification |
| Reminders | Custom tasks and school-season supply planning |

## Architecture

```mermaid
flowchart TD
    A[Windows desktop interface] --> B[Local Python HTTP service]
    C[MEENA Android companion] -->|Paired HTTPS over shop Wi-Fi| B
    B --> D[(SQLite ledger)]
    B --> E[PDF and print processing]
    B --> F[Offline portrait model]
    E --> G[Windows printer drivers]
    D --> H[Excel reports and backups]
```

| Layer | Technology |
| --- | --- |
| Interface | HTML, CSS, vanilla JavaScript |
| Desktop | Python, Windows printer APIs, C# installer |
| Storage | SQLite |
| PDF and photo processing | pypdf, PDFium, Pillow, python-docx |
| Portrait matting | MODNet, ONNX Runtime |
| Reporting | openpyxl |
| Mobile | Native Java Android application |

## Releases

The release history documents the previously built versions. Binary assets have yet to be uploaded to GitHub.

- **v0.2** — Portable Windows package, guided practice mode, offline portrait model and bounded print processing.
- **v0.3** — Windows installer, custom application icon, per-user desktop and Start menu shortcuts, optional startup at sign-in, and separated business and practice databases.
- **MEENA v0.3** — Matching branding, practice mode, voice entry and optional merchant payment alerts.

See [release notes](docs/releases.md) for tested features, artifact names and remaining validation.

## Installation and use

When the assets are published, download the matching build from [Releases](https://github.com/saurabhjha05/Small-business-management-desktop/releases).

- Windows v0.2: extract the entire portable ZIP, then run `Start.cmd` for the business ledger or `Preview.cmd` for practice.
- Windows v0.3: run the installer, choose desktop shortcut and sign-in startup preferences, click **Install**, then **Open shop**.
- Android v0.3: install the signed APK on an Android 8.0+ device. Keep Play Protect enabled. Use **Try without a PC** or pair with the shop computer.

See the [installation guide](docs/installation.md) for local service addresses, backups and device requirements.

## Privacy and security

- Business records are stored locally, with separate practice data.
- Pairing requires the same trusted shop Wi-Fi and the displayed certificate fingerprint and time-limited code.
- Merchant notifications are optional and require explicit Android permission. Treat notifications as review suggestions and verify payments independently.
- The offline portrait model processes images locally. Online background removal is optional and requires the shop owner's own API key. Online services and speech providers may have usage constraints or charges.
- Never commit actual shop records, customer documents, API credentials, pairing secrets, Android signing keys or personal information.

## Project status and limitations

This is a pilot developed for a real small-business workflow. Portable builds have been tested locally for PDF assembly, Word/PDF photo generation, ledger operations, alerts and export. Installer logic has been tested in an isolated Windows folder for shortcut creation, startup, reinstallation and data retention. Physical printer driver testing, Android device testing and Play Protect assessment remain pending.

The Windows installer has no commercial code-signing certificate. The Android package was signed with a private signing key, and the update signature was verified; this does not guarantee Google Play Protect approval.

## Third-party components

The application uses third-party libraries and model weights with their respective licenses. MODNet portrait matting is distributed under Apache 2.0 upstream. See [MODNet](https://github.com/ZHKKKe/MODNet) and [ONNX conversion](https://huggingface.co/Xenova/modnet). The original packages contain dependency notices. Third-party licenses must accompany redistributions as applicable.

A project license has not yet been selected by the repository owner. Public visibility alone does not establish permission to redistribute the original project code.

## Author

Made by [Saurabh Jha](https://github.com/saurabhjha05), inspired by the daily operations of a family-run stationery shop.
