<div align="center">

<img src="assets/icons/app.png" width="110" alt="ExifTool Forensic Studio icon">

# EXIFTOOL FORENSIC STUDIO

### Read-only digital-forensics metadata workbench for Windows

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![Python](https://img.shields.io/badge/python-3.11%E2%80%933.13-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![GUI](https://img.shields.io/badge/GUI-PySide6-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![Engine](https://img.shields.io/badge/ExifTool-13.65-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)

**By Rajatava Ghosh aka Raxed Ontto**

[GitHub @RaxingR](https://github.com/RaxingR) · [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/) · [Repository](https://github.com/RaxingR/ExifTool_Forensic_windowsapp)

</div>

---

**Contents:** [About](#about) · [Features](#features) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Project structure](#project-structure) · [Troubleshooting](#troubleshooting) · [Development](#development) · [Limitations](#limitations-and-forensic-disclaimer) · [Credits](#credits) · [Special thanks](#special-thanks)

## About

**ExifTool Forensic Studio** turns raw [ExifTool](https://exiftool.org) output into something an analyst can actually work with:
organised metadata, GPS and timestamp review, evidence hashing, batch processing and forensic-style reports, all in a dark
black and neon-green desktop interface. It is a personal cybersecurity project by **Rajatava Ghosh aka Raxed Ontto**.

| Principle | In practice |
|---|---|
| **Read-only** | Evidence is only opened for reading. ExifTool runs with a fixed allow-list of read options; write, overwrite and delete options are blocked. Reports refuse to overwrite an evidence file. |
| **No invented data** | Missing metadata shows as *not present*. GPS is never guessed. Nothing is simulated. |
| **No overclaiming** | Metadata is treated as a claim. The app and every report say it does not prove authenticity. |
| **Responsive** | Hashing, ExifTool runs, scans and batches run on background workers. |
| **Safe execution** | `subprocess` with argument lists only (never `shell=True`), no console window, Unicode paths via a UTF-8 argument file. |
| **Offline** | No network calls. A map link opens your browser only after you confirm. |

## Features

| Page | Highlights |
|---|---|
| **Dashboard** | Engine status, files analysed this session, last file, SHA-256 integrity status, quick actions, SQLite history |
| **Metadata Explorer** | Full extraction (`-json -G0:1 -a -u -s`), tree by EXIF / GPS / IPTC / XMP / MakerNotes / File System / ICC and more, live search, category and topic filters, copy, export, image preview |
| **Image Forensics** | Dimensions, format, colour profile, camera, lens, exposure, capture time, software and editing indicators |
| **Video / Audio Metadata** | Container, codec, duration, frame rate, tags, creation dates, full tag table |
| **GPS & Location** | Decimal and DMS coordinates, altitude, direction, GPS time; map links only for valid coordinates |
| **Camera Information** | Body, lens, exposure, shooting conditions, MakerNotes |
| **Timestamp Analysis** | DateTimeOriginal, CreateDate, ModifyDate, FileCreateDate, FileModifyDate, MetadataDate; chronological comparison with neutral observations |
| **Hash & Integrity** | SHA-256 plus optional MD5 / SHA-1, chunked reads, two-file compare, verify against a known hash |
| **Batch Processing** | Files or whole folders, progress, per-file status, combined and individual reports |
| **Report Generator** | Case number, investigator, notes, limitations; TXT / CSV / JSON / HTML / PDF with live preview |
| **Settings / About** | ExifTool path, dark or light theme, export folder, integrity options, error log, shortcuts, help |

**Integrity check:** each analysis hashes the file with SHA-256 *before* ExifTool runs and again *after*; the dashboard shows
whether both hashes are identical.

<details>
<summary><b>Keyboard shortcuts</b></summary>

| Keys | Action |
|---|---|
| `Ctrl+O` | Open file |
| `Ctrl+Shift+O` | Add folder to batch |
| `F5` | Re-analyse current file |
| `Ctrl+F` | Search tags |
| `Ctrl+E` | Reports |
| `Ctrl+Shift+C` | Copy SHA-256 |
| `Ctrl+T` | Toggle theme |
| `Ctrl+,` | Settings |
| `Ctrl+1…9`, `Alt+1…4` | Jump to pages |
| `F1` | Help |
| `Ctrl+Q` | Quit |
</details>

## Quick start

**You need:** Windows 10/11 x64 · 64-bit Python 3.11–3.13 (to build) · ExifTool 13.65 for Windows (`exiftool.exe` **and** the
`exiftool_files` folder), by default in `C:\Users\PC\Desktop\exiftool-13.65_64`.

```bat
git clone https://github.com/RaxingR/ExifTool_Forensic_windowsapp.git
cd ExifTool_Forensic_windowsapp

build_windows.bat
:: ExifTool in another folder?
build_windows.bat "D:\tools\exiftool-13.65_64"
```

The script checks Python, installs dependencies in a local `.venv`, checks ExifTool, removes stale `build` and `dist` folders,
builds with PyInstaller (**onedir, windowed, no console window**), copies `exiftool.exe` and the complete `exiftool_files`
folder, verifies the result (including `exiftool.exe -ver` from the package) and prints the final location:

```
dist/
└── ExifToolForensicStudio/
    ├── ExifToolForensicStudio.exe     <- double-click this
    ├── exiftool.exe
    ├── exiftool_files/
    └── _internal/
```

> **Launch only `dist\ExifToolForensicStudio\ExifToolForensicStudio.exe`.** Never run anything from `build`, and never move the
> exe out of its folder: `_internal` and `exiftool_files` must stay beside it.

To run from source while developing, use `run_from_source.bat` (or `python main.py` inside the virtual environment).

## How it works

**Engine lookup order:** the path in Settings → next to the application → `C:\Users\PC\Desktop\exiftool-13.65_64` →
`EXIFTOOL_PATH` → `PATH`. The engine version and status appear on the Dashboard, in Settings and in the status bar.

**Pipeline per file:** validate path → SHA-256 → `exiftool -json -G0:1 -a -u -s` → categorise → SHA-256 again → compare.

**Data location:** settings, history database and logs live in `%LOCALAPPDATA%\ExifToolForensicStudio`.

## Project structure

```
ExifTool_Forensic_windowsapp/
├── main.py                  entry point
├── app_info.py              name, version, author, links
├── requirements.txt
├── build_windows.bat        one-click Windows build
├── run_from_source.bat
├── core/                    Qt-free logic (unit-tested)
│   ├── exiftool_engine.py   safe, read-only ExifTool wrapper
│   ├── metadata_parser.py   JSON -> categorised entries
│   ├── gps_analysis.py      coordinate parsing and validation
│   ├── timestamp_analysis.py
│   ├── hash_engine.py       chunked SHA-256 / MD5 / SHA-1
│   ├── report_engine.py     TXT / CSV / JSON / HTML / PDF
│   ├── analysis.py          hash -> extract -> verify pipeline
│   ├── history_db.py        SQLite history
│   └── file_handler.py, settings_store.py, summaries.py, models.py, paths.py, logging_setup.py, pdf_export.py
├── ui/                      PySide6 interface, one module per page
├── assets/icons/            app.ico, app.png
├── tests/                   unit tests for the core
└── tools/                   icon generator and development checks
```

## Troubleshooting

<details>
<summary><b>"Failed to load Python DLL" / python3xx.dll missing</b></summary>

- You are running the exe from the wrong place (`build`, or a copy moved out of `dist\ExifToolForensicStudio`). Launch it from
  `dist\ExifToolForensicStudio\` and keep `_internal` beside it.
- Antivirus quarantined a file in `_internal`. Restore it or add an exclusion, then rebuild.
- Mixed 32/64-bit Python. Use 64-bit Python and rebuild.
</details>

<details>
<summary><b>VCRUNTIME140.dll / MSVCP140.dll missing</b></summary>

Install the *Microsoft Visual C++ Redistributable 2015-2022 (x64)*: <https://aka.ms/vs/17/release/vc_redist.x64.exe>, then restart the app.
</details>

<details>
<summary><b>"Could not load the Qt platform plugin 'windows'"</b></summary>

Rebuild cleanly with `build_windows.bat` and run from `dist`. Do not copy the exe on its own.
</details>

<details>
<summary><b>ExifTool not found / not ready</b></summary>

Settings → point to `exiftool.exe`, and keep the `exiftool_files` folder next to it.
</details>

<details>
<summary><b>Windows SmartScreen warning</b></summary>

The executable is unsigned. If you built it yourself, choose *More info → Run anyway*.
</details>

Anything else: **Settings → Error log**, or `%LOCALAPPDATA%\ExifToolForensicStudio\logs`.

## Development

```bash
python -m unittest discover -s tests -v   # unit tests for the non-GUI core
python tools/check_names.py .             # static check for undefined names
python tools/smoke_ui_stub.py             # Qt-less construction check of every page
```

The unit tests use hand-written fixtures that imitate ExifTool's JSON output and a stand-in executable for the subprocess layer.
They do not replace testing with a real ExifTool install and the real Qt interface.

## Limitations and forensic disclaimer

- Metadata can be edited, stripped, copied or fabricated; it does not prove that a file is authentic.
- Embedded timestamps, device and software names and GPS coordinates are claims made by the file, not verified facts.
  Embedded GPS is not a verified physical location.
- File-system timestamps change when files are copied, extracted, downloaded or moved.
- A matching hash proves byte-identical content only.
- Work from verified copies and follow your organisation's evidence-handling procedures.

## Credits

- **Author:** Rajatava Ghosh aka Raxed Ontto · [GitHub @RaxingR](https://github.com/RaxingR) · [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/)
- **ExifTool** by Phil Harvey, <https://exiftool.org>. A separate program under its own licence; this project runs it as an
  external process and does not modify it.
- Built with [PySide6 (Qt for Python)](https://doc.qt.io/qtforpython-6/) and [PyInstaller](https://pyinstaller.org).

## Special thanks

- **wake me up 4 nights**
- **Mainak**
- **my Malkin**

Thank you for the support, the late nights and the push to finish it.

<!-- Community: add the link to your new community here once it exists. -->

## Licence

No licence has been chosen yet. Add a `LICENSE` file before sharing the repository publicly; until then, all rights are reserved by the author.
