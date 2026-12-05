"""Central application metadata."""

APP_NAME = "ExifTool Forensic Studio"
APP_TITLE = "EXIFTOOL FORENSIC STUDIO"
APP_EXE_NAME = "ExifToolForensicStudio"
APP_VERSION = "1.0.0"
ORG_NAME = "ExifToolForensicStudio"

AUTHOR = "Rajatava Ghosh"
AUTHOR_ALIAS = "Raxed Ontto"
AUTHOR_CREDIT = "Rajatava Ghosh aka Raxed Ontto"
GITHUB_USER = "RaxingR"
GITHUB_PROFILE_URL = "https://github.com/RaxingR"
REPO_URL = "https://github.com/RaxingR/ExifTool_Forensic_windowsapp"
LINKEDIN_URL = "https://www.linkedin.com/in/rajatava-ghosh-265aa6316/"
EXIFTOOL_SITE = "https://exiftool.org"

TARGET_EXIFTOOL_VERSION = "13.65"
DEFAULT_EXIFTOOL_DIR = r"C:\Users\PC\Desktop\exiftool-13.65_64"

FORENSIC_DISCLAIMER = [
    "Metadata is data embedded in or attached to a file. It is easy to edit, strip, "
    "copy or fabricate, and this report does not prove that a file is authentic, "
    "unaltered, or that its metadata is true.",
    "Embedded timestamps, device names, software names and GPS coordinates are "
    "claims made by the file. They have not been independently verified by this tool.",
    "File-system timestamps (created / modified / accessed) change when files are "
    "copied, extracted, downloaded or moved and must not be treated as capture times.",
    "GPS coordinates shown are the values stored in the file. They are not "
    "independently verified physical locations.",
    "A matching SHA-256 hash shows that two files are byte-identical; it does not "
    "show where, when or by whom a file was created.",
    "This tool only reads files. Original evidence files are never modified. "
    "Always work from verified copies and follow your organisation's evidence-handling procedures.",
]
