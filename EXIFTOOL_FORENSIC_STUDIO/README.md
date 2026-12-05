<div align="center">

<img src="assets/icons/app.png" width="120" alt="ExifTool Forensic Studio icon">

# EXIFTOOL FORENSIC STUDIO

**A read-only digital-forensics metadata workbench for Windows 10/11, powered by ExifTool.**

Dark black + neon-green interface · PySide6 · ExifTool 13.65 · SHA-256 evidence integrity

**Author: Rajatava Ghosh aka Raxed Ontto**

[GitHub: RaxingR](https://github.com/RaxingR) · [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/) · [Repository](https://github.com/RaxingR/ExifTool_Forensic_windowsapp)

</div>

---

## Overview

ExifTool Forensic Studio is a personal project that wraps an existing **ExifTool 13.65** installation in a
professional desktop application for analysts and students of digital forensics. It extracts and organises
file metadata, shows GPS and timestamp information with the right caveats, hashes evidence, processes folders
in batch, and writes forensic-style reports.

**Design principles**

- **Read-only.** Evidence files are only ever opened for reading. ExifTool is called with a fixed allow-list of
  read options; any write/overwrite/delete option is rejected before a process starts.
- **No invented data.** Missing metadata is shown as *not present*. GPS is never guessed. Nothing is simulated.
- **No overclaiming.** Metadata is treated as a *claim*. Reports and pages state that metadata alone does not prove
  authenticity, that embedded GPS is not a verified location, and that file-system times change on copy.
- **Responsive.** Hashing, ExifTool runs, folder scans and batch jobs run on background workers.
- **Safe execution.** `subprocess` with argument lists only (never `shell=True`), no console window, Unicode paths
  passed through a UTF-8 argument file.

## Features

| Page | What it does |
|---|---|
| **Dashboard** | Engine status, files analysed this session, last file, SHA-256 integrity status, quick actions, history (SQLite) |
| **Metadata Explorer** | Full extraction (`-json -G0:1 -a -u -s`), tree grouped by EXIF / GPS / IPTC / XMP / MakerNotes / File System / ICC Profile …, search, category and topic filters (Camera / Image / Software information), copy, export, image preview |
| **Image Forensics** | Dimensions, format, colour profile, camera, lens, exposure, capture time, software/editing indicators, GPS summary |
| **Video / Audio Metadata** | Container, codec, duration, frame rate, tags, creation dates, embedded GPS notice, complete tag table |
| **GPS & Location** | Decimal + DMS coordinates, altitude, direction, GPS time, map links only when valid coordinates exist |
| **Camera Information** | Body, lens, exposure and shooting parameters, MakerNotes |
| **Timestamp Analysis** | DateTimeOriginal, CreateDate, ModifyDate, FileCreateDate, FileModifyDate, MetadataDate…, chronological comparison and neutral observations |
| **Hash & Integrity** | SHA-256 (+ optional MD5 / SHA-1), chunked reading, compare two files, verify against a known hash, export hash reports |
| **Batch Processing** | Files or whole folders, progress, per-file status, combined and individual reports (TXT / CSV / JSON / HTML / PDF) |
| **Report Generator** | Case number, investigator, notes, limitations statement, live preview, export to TXT / CSV / JSON / HTML / PDF |
| **Settings** | ExifTool path, theme (dark green default / light), export folder, integrity options, history, error log viewer |
| **About** | Version info, credits, keyboard shortcuts, help |

**Integrity check:** every analysis hashes the file with SHA-256 *before* running ExifTool and again *afterwards*;
the dashboard shows whether the two hashes are identical.

### Keyboard shortcuts

`Ctrl+O` open file · `Ctrl+Shift+O` add folder to batch · `F5` re-analyse · `Ctrl+F` search tags ·
`Ctrl+E` reports · `Ctrl+Shift+C` copy SHA-256 · `Ctrl+T` toggle theme · `Ctrl+,` settings ·
`Ctrl+1…9` / `Alt+1…4` jump to pages · `F1` help · `Ctrl+Q` quit

## Requirements

- Windows 10/11 x64
- 64-bit Python 3.11 – 3.13 (to build)
- ExifTool 13.65 for Windows (`exiftool.exe` **and** the `exiftool_files` folder), e.g. at
  `C:\Users\PC\Desktop\exiftool-13.65_64`

## Build the Windows application

```bat
build_windows.bat
:: or, if ExifTool lives elsewhere:
build_windows.bat "D:\tools\exiftool-13.65_64"
```

The script checks Python, installs dependencies in a local `.venv`, checks ExifTool, removes stale `build`/`dist`,
builds with PyInstaller (**onedir, windowed – no console window**), copies `exiftool.exe` and the whole
`exiftool_files` folder, verifies the output (including running the bundled `exiftool.exe -ver`) and prints the
final location:

```
dist/
└── ExifToolForensicStudio/
    ├── ExifToolForensicStudio.exe      <- launch this (double-click)
    ├── exiftool.exe
    ├── exiftool_files/
    └── _internal/
```

> **Only launch the executable from `dist\ExifToolForensicStudio\`.** Never run anything from the `build` folder and
> never move the `.exe` out of its folder – `_internal` and `exiftool_files` must stay beside it.

Run from source during development: `run_from_source.bat` (or `python main.py` inside the virtual environment).

## How the ExifTool engine is found

1. Path configured in **Settings** (file or folder)
2. Next to the application (`exiftool.exe` + `exiftool_files`) – this is what the packaged build uses
3. `C:\Users\PC\Desktop\exiftool-13.65_64`
4. `EXIFTOOL_PATH` environment variable, then `PATH`

The version and engine status are shown on the Dashboard, in Settings, and in the status bar.

## Project structure

```
EXIFTOOL_FORENSIC_STUDIO/
├── main.py                 application entry point
├── app_info.py             name, version, author, links
├── requirements.txt
├── build_windows.bat       one-click Windows build
├── run_from_source.bat
├── core/                   Qt-free logic (unit-tested)
│   ├── exiftool_engine.py  safe, read-only ExifTool wrapper
│   ├── metadata_parser.py  JSON -> categorised entries
│   ├── gps_analysis.py     coordinate parsing / validation
│   ├── timestamp_analysis.py
│   ├── hash_engine.py      chunked SHA-256 / MD5 / SHA-1
│   ├── report_engine.py    TXT / CSV / JSON / HTML / PDF
│   ├── analysis.py         hash -> extract -> verify pipeline
│   ├── history_db.py       SQLite history
│   ├── file_handler.py, settings_store.py, summaries.py, models.py, paths.py, logging_setup.py, pdf_export.py
├── ui/                     PySide6 interface (one module per page)
├── assets/icons/           app.ico / app.png
├── tests/                  unit tests for the core
├── tools/                  icon generator and development checks
├── database/  logs/        (runtime data is stored under %LOCALAPPDATA%\ExifToolForensicStudio)
```

Settings, the history database and logs live in `%LOCALAPPDATA%\ExifToolForensicStudio`.

## Troubleshooting

**"Failed to load Python DLL" / `python3xx.dll` missing**
- You are running the exe from the wrong place (the `build` folder, or a copy moved out of `dist\ExifToolForensicStudio`).
  Launch `dist\ExifToolForensicStudio\ExifToolForensicStudio.exe` and keep `_internal` next to it.
- Antivirus quarantined files in `_internal`. Restore them / add an exclusion, then rebuild.
- Mixed 32/64-bit Python. Use 64-bit Python and rebuild.

**`VCRUNTIME140.dll` / `MSVCP140.dll` missing**
- Install the *Microsoft Visual C++ Redistributable 2015-2022 (x64)*: <https://aka.ms/vs/17/release/vc_redist.x64.exe>, then restart the app.

**"Could not load the Qt platform plugin 'windows'"** – rebuild cleanly with `build_windows.bat` and run from `dist`; do not copy the exe alone.

**ExifTool not found / not ready** – Settings → set the path to `exiftool.exe` and keep the `exiftool_files` folder beside it.

**Windows SmartScreen warning** – the exe is unsigned. Choose *More info → Run anyway* if you built it yourself.

**Anything else** – Settings → *Error log* (or `%LOCALAPPDATA%\ExifToolForensicStudio\logs`).

## Development

```bash
python -m unittest discover -s tests -v   # unit tests for the non-GUI core
python tools/check_names.py .             # static check for undefined names
python tools/smoke_ui_stub.py             # Qt-less construction check of every page
```

The unit tests use hand-written fixtures that imitate ExifTool JSON output and a stand-in executable for the
subprocess layer; they do not replace testing against a real ExifTool install and the real Qt GUI.

## Limitations and forensic disclaimer

- Metadata can be edited, stripped, copied or fabricated; it does not prove authenticity.
- Embedded timestamps, device and software names and GPS coordinates are claims made by the file and are not
  independently verified. Embedded GPS is not a verified physical location.
- File-system timestamps change when files are copied, extracted, downloaded or moved.
- A matching hash proves byte-identical content only.
- Work from verified copies and follow your organisation's evidence-handling procedures.
- Opening a map link sends the coordinates to a third-party website (you are asked first).

## Credits

- **Author:** Rajatava Ghosh aka Raxed Ontto – [GitHub @RaxingR](https://github.com/RaxingR) · [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/)
- **ExifTool** by Phil Harvey – <https://exiftool.org>. ExifTool is a separate program under its own licence; this project
  runs it as an external process and does not modify it.
- Built with [PySide6 / Qt for Python](https://doc.qt.io/qtforpython-6/) and [PyInstaller](https://pyinstaller.org).

> Choose and add a licence file before publishing the repository publicly.
