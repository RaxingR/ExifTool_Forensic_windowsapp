"""Tiny static check: report names that are used but never defined (would raise NameError at runtime)."""
import builtins
import pathlib
import symtable
import sys

BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}
problems = 0


def walk(table, module_names, path):
    global problems
    for sym in table.get_symbols():
        if table.get_type() == "function" and sym.is_global() and sym.is_referenced():
            n = sym.get_name()
            if n not in module_names and n not in BUILTINS:
                print(f"{path}: undefined name '{n}' in {table.get_name()}")
                problems += 1
    for child in table.get_children():
        walk(child, module_names, path)


for f in sorted(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").rglob("*.py")):
    if any(part in (".venv", "build", "dist") for part in f.parts):
        continue
    src = f.read_text(encoding="utf-8")
    top = symtable.symtable(src, str(f), "exec")
    names = {s.get_name() for s in top.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    # class bodies / module-level references
    for sym in top.get_symbols():
        if sym.is_referenced() and not (sym.is_assigned() or sym.is_imported() or sym.is_namespace()) \
                and sym.get_name() not in BUILTINS:
            print(f"{f}: undefined module-level name '{sym.get_name()}'")
            problems += 1
    walk(top, names, f)
print("problems:", problems)
sys.exit(1 if problems else 0)
