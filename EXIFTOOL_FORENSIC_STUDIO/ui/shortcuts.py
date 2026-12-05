"""Single source of truth for keyboard shortcuts (used by the window and the Help page)."""

SHORTCUTS = [
    ("Ctrl+O", "Open a file for analysis", "open_file"),
    ("Ctrl+Shift+O", "Add a folder to the batch queue", "open_folder"),
    ("F5", "Re-analyse the current file", "reanalyse"),
    ("Ctrl+F", "Search metadata tags", "search"),
    ("Ctrl+E", "Export / generate a report", "export"),
    ("Ctrl+Shift+C", "Copy SHA-256 of the current file", "copy_sha"),
    ("Ctrl+T", "Toggle dark / light theme", "theme"),
    ("Ctrl+,", "Open Settings", "settings"),
    ("Ctrl+1 … Ctrl+9", "Go to page 1–9 (sidebar order)", ""),
    ("Alt+1 … Alt+4", "Go to pages 10–13", ""),
    ("F1", "Open Help", "help"),
    ("Ctrl+Q", "Quit", "quit"),
]
