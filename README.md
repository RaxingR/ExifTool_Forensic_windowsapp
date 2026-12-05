<div align="center">

<img src="assets/icons/app.png" width="120" alt="ExifTool Forensic Studio icon">

# EXIFTOOL FORENSIC STUDIO

**A read-only digital-forensics metadata workbench for Windows, powered by ExifTool.**

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![Python](https://img.shields.io/badge/python-3.11%E2%80%933.13-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![GUI](https://img.shields.io/badge/GUI-PySide6-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)
![Engine](https://img.shields.io/badge/ExifTool-13.65-0B1F10?style=flat-square&labelColor=080D0A&color=39FF14)

**Author: Rajatava Ghosh aka Raxed Ontto**

[GitHub @RaxingR](https://github.com/RaxingR) &nbsp;·&nbsp; [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/) &nbsp;·&nbsp; [Repository](https://github.com/RaxingR/ExifTool_Forensic_windowsapp)

</div>

---

## About

**ExifTool Forensic Studio** is a personal cybersecurity project by **Rajatava Ghosh aka Raxed Ontto**. It wraps an
existing **ExifTool 13.65** installation in a desktop application with a dark black and neon-green interface, built for
digital-forensics learners and analysts who need to inspect file metadata quickly and report on it properly.

It extracts and organises metadata, reviews GPS and timestamps with the right caveats, hashes evidence, processes whole
folders in batch, and exports forensic-style reports.

### Design principles

| Principle | What it means |
|---|---|
| **Read-only** | Evidence files are only opened for reading. ExifTool is run with a fixed allow-list of read options; write, overwrite and delete options are rejected before a process starts. Reports refuse to overwrite an evidence file. |
| **No invented data** | Missing metadata is shown as *not present*. GPS is never guessed. No simulated results or fake statistics. |
| **No overclaiming** | Metadata is treated as a *claim*. The app and every report state that metadata alone does not prove authenticity. |
| **Responsive** | Hashing, ExifTool runs, folder scans and batch jobs run on background workers. |
| **Safe execution** | `subprocess` with argument lists only (never `shell=True`), no console window, Unicode paths passed through a UTF-8 argument file. |
| **Offline** | The app makes no network calls. A map link opens your browser only after you confirm. |

## Features

| Page | Highlights |
|---|---|
| **Dashboard** | ExifTool engine status, files analysed this session, last file, SHA-256 integrity status, quick actions, recent history (SQLite) |
| **Metadata Explorer** | Full extraction (`-json -G0:1 -a -u -s`), tree grouped by EXIF / GPS / IPTC / XMP / MakerNotes / File System / ICC Profile and more, live search, category and topic filters (Camera / Image / Software information), copy values, export, image preview |
| **Image Forensics** | Dimensions, format, colour profile, camera, lens, exposure, capture time, software and editing indicators, GPS summary |
| **Video / Audio Metadata** | Container, codec, duration, frame rate, tags, creation dates, embedded-location notice, full tag table |
| **GPS & Location** | Decimal and DMS coordinates, altitude, direction, GPS time; map links only when valid coordinates exist |
| **Camera Information** | Body, lens, exposure and shooting parameters, MakerNotes |
| **Timestamp Analysis** | DateTimeOriginal, CreateDate, ModifyDate, FileCreateDate, FileModifyDate, MetadataDate; chronological comparison and neutral observations |
| **Hash & Integrity** | SHA-256 plus optional MD5 / SHA-1, chunked reading, compare two files, verify against a known hash, export hash reports |
| **Batch Processing** | Files or whole folders, progress, per-file status, combined and individual reports |
| **Report Generator** | Case number, investigator, notes, limitations statement, live preview; TXT / CSV / JSON / HTML / PDF |
| **Settings** | ExifTool path, dark/light theme, export folder, integrity options, history, error-log viewer |
| **About** | Version, credits, keyboard shortcuts, help |

**Evidence-integrity check:** every analysis hashes the file with SHA-256 *before* running ExifTool and again
*afterwards*. The dashboard shows whether the two hashes are identical.

### Keyboard shortcuts

| Keys | Action | Keys | Action |
|---|---|---|---|
| `Ctrl+O` | Open file | `Ctrl+T` | Toggle theme |
| `Ctrl+Shift+O` | Add folder to batch | `Ctrl+,` | Settings |
| `F5` | Re-analyse | `Ctrl+1…9` / `Alt+1…4` | Jump to pages |
| `Ctrl+F` | Search tags | `F1` | Help |
| `Ctrl+E` | Reports | `Ctrl+Q` | Quit |
| `Ctrl+Shift+C` | Copy SHA-256 | | |

## Requirements

- Windows 10 / 11 (x64)
- 64-bit Python 3.11 – 3.13 (only needed to build)
- ExifTool 13.65 for Windows: `exiftool.exe` **and** the `exiftool_files` folder
  (default location used by this project: `C:\Users\PC\Desktop\exiftool-13.65_64`)

## Build and run

```bat
git clone https://github.com/RaxingR/ExifTool_Forensic_windowsapp.git
cd ExifTool_Forensic_windowsapp

build_windows.bat
:: ExifTool somewhere else?
build_windows.bat "D:\tools\exiftool-13.65_64"
```

`build_windows.bat` checks Python, installs dependencies into a local `.venv`, checks ExifTool, removes stale
`build` / `dist` folders, builds with PyInstaller (**onedir, windowed, no console window**), copies `exiftool.exe` and the
complete `exiftool_files` folder, verifies the output (including running the bundled `exiftool.exe -ver`) and prints the
final location:

```
dist/
└── ExifToolForensicStudio/
    ├── ExifToolForensicStudio.exe     <- double-click this
    ├── exiftool.exe
    ├── exiftool_files/
    └── _internal/
```

> **Launch only `dist\ExifToolForensicStudio\ExifToolForensicStudio.exe`.** Never run anything from the `build` folder,
> and never move the `.exe` out of its folder: `_internal` and `exiftool_files` must stay beside it.

Run from source while developing: `run_from_source.bat`, or `python main.py` inside the virtual environment.

### How the ExifTool engine is located

1. The path set in **Settings** (a file or a folder)
2. Next to the application (`exiftool.exe` + `exiftool_files`), which is what the packaged build uses
3. `C:\Users\PC\Desktop\exiftool-13.65_64`
4. The `EXIFTOOL_PATH` environment variable, then `PATH`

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

Settings, the history database and logs are stored in `%LOCALAPPDATA%\ExifToolForensicStudio`.

## Troubleshooting

<details>
<summary><b>"Failed to load Python DLL" / python3xx.dll missing</b></summary>

- You are running the exe from the wrong place (the `build` folder, or a copy moved out of `dist\ExifToolForensicStudio`).
  Launch `dist\ExifToolForensicStudio\ExifToolForensicStudio.exe` and keep `_internal` beside it.
- Antivirus quarantined a file inside `_internal`. Restore it or add an exclusion, then rebuild.
- Mixed 32-bit / 64-bit Python. Use 64-bit Python and rebuild.
</details>

<details>
<summary><b>VCRUNTIME140.dll / MSVCP140.dll missing</b></summary>

Install the *Microsoft Visual C++ Redistributable 2015-2022 (x64)*: <https://aka.ms/vs/17/release/vc_redist.x64.exe>,
then start the app again.
</details>

<details>
<summary><b>"Could not load the Qt platform plugin 'windows'"</b></summary>

Rebuild cleanly with `build_windows.bat` and run from `dist`. Do not copy the exe on its own.
</details>

<details>
<summary><b>ExifTool not found / not ready</b></summary>

Open **Settings**, point it to `exiftool.exe`, and keep the `exiftool_files` folder next to it.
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

The unit tests use hand-written fixtures that imitate ExifTool's JSON output and a stand-in executable for the subprocess
layer. They do not replace testing against a real ExifTool install and the real Qt interface.

## Limitations and forensic disclaimer

- Metadata can be edited, stripped, copied or fabricated. It does not prove that a file is authentic.
- Embedded timestamps, device and software names and GPS coordinates are claims made by the file and are not
  independently verified. Embedded GPS is not a verified physical location.
- File-system timestamps change when files are copied, extracted, downloaded or moved.
- A matching hash proves byte-identical content only, not where, when or by whom a file was created.
- Work from verified copies and follow your organisation's evidence-handling procedures.

## Credits

- **Author:** Rajatava Ghosh aka Raxed Ontto
  &nbsp;·&nbsp; [GitHub @RaxingR](https://github.com/RaxingR)
  &nbsp;·&nbsp; [LinkedIn](https://www.linkedin.com/in/rajatava-ghosh-265aa6316/)
- **ExifTool** by Phil Harvey: <https://exiftool.org>. It is a separate program under its own licence; this project runs it
  as an external process and does not modify it.
- Built with [PySide6 (Qt for Python)](https://doc.qt.io/qtforpython-6/) and [PyInstaller](https://pyinstaller.org).

## Licence

No licence has been chosen yet. Add a `LICENSE` file before sharing the repository publicly; until then, all rights are reserved by the author.
