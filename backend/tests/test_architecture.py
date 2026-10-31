"""Slice independence: no module in a slice may import a different slice.

import-linter wildcards can't express this cleanly, so walk every file's AST.
"""

import ast
from pathlib import Path

FEATURES = Path(__file__).resolve().parent.parent / "app" / "features"


def _slice_of(path: Path) -> tuple[str, ...]:
    rel = path.relative_to(FEATURES).parts
    return rel[:2]  # (area, slice)


def _imported_modules(tree: ast.AST) -> list[str]:
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.append(node.module)
    return modules


def test_slices_do_not_import_other_slices() -> None:
    violations: list[str] = []
    for path in FEATURES.rglob("*.py"):
        parts = path.relative_to(FEATURES).parts
        if len(parts) < 3:  # area/__init__.py etc. are not inside a slice
            continue
        own = _slice_of(path)
        for module in _imported_modules(ast.parse(path.read_text())):
            segs = module.split(".")
            if segs[:2] != ["app", "features"] or len(segs) < 4:
                continue
            if tuple(segs[2:4]) != own:
                violations.append(f"{path.relative_to(FEATURES)} imports {module}")
    assert not violations, "\n".join(violations)
