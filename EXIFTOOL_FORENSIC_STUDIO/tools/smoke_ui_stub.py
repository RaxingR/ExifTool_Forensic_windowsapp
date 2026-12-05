"""Construction smoke test WITHOUT Qt: replaces PySide6 by permissive stubs, then builds every page.

It only catches Python-level mistakes in our own code (typos, wrong attribute names, bad argument counts,
missing imports). It cannot validate real Qt behaviour - run the app on Windows for that.
"""
import os
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["EFS_DATA_DIR"] = tempfile.mkdtemp(prefix="efs_smoke_")


class _Meta(type):
    def __getattr__(cls, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub


class Stub(metaclass=_Meta):
    def __init__(self, *a, **k):
        pass

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub()

    def __call__(self, *a, **k):
        if len(a) == 1 and callable(a[0]) and not isinstance(a[0], Stub):
            return a[0]            # decorator usage (e.g. @Slot(...)) keeps the function
        return Stub()

    def __index__(self): return 0
    def __int__(self): return 0
    def __float__(self): return 0.0
    def __iter__(self): return iter(())
    def __len__(self): return 0
    def __bool__(self): return True
    def __lt__(self, o): return False
    __gt__ = __le__ = __ge__ = __lt__
    def __add__(self, o): return 0
    __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __add__
    def __or__(self, o): return self
    __ror__ = __or__
    def __eq__(self, o): return self is o
    def __hash__(self): return id(self)
    def __str__(self): return ""
    def __enter__(self): return self
    def __exit__(self, *a): return False


class _StubModule(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub


for mod in ("PySide6", "PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets"):
    m = _StubModule(mod)
    m.__path__ = []
    sys.modules[mod] = m
sys.modules["PySide6"].__version__ = "stub"
sys.modules["PySide6"].QtCore = sys.modules["PySide6.QtCore"]
sys.modules["PySide6.QtCore"].qVersion = lambda: "stub"

from ui.app_state import AppState                     # noqa: E402
from ui import theme                                  # noqa: E402
from ui.main_window import MainWindow                 # noqa: E402
from ui.about import AboutPage                        # noqa: E402

state = AppState()
win = MainWindow(state)
print("pages constructed:", len(win.pages))

# feed a realistic record through every page
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from test_core import record_from_sample              # noqa: E402

rec = record_from_sample("/tmp/x.jpg")
state.current_record = rec
state.batch_records = [rec]
for key, page in win.pages.items():
    if hasattr(page, "show_record"):
        page.show_record(rec)
for key in ("dashboard", "report"):
    win.pages[key].refresh() if hasattr(win.pages[key], "refresh") else None
win.pages["report"]._sources()
win.pages["dashboard"].refresh_history()
win.go("gps", animate=False)
win.go(3)
print("show_record on all pages OK; qss length:", len(theme.build_stylesheet("dark")), len(theme.build_stylesheet("light")))
