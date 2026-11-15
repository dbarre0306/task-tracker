"""Module and slice boundaries that import-linter wildcards can't express cleanly.

Inside `<modules_root>/<module>/features/<slice>/` a file may not import another slice, and may
not import another module's `features` package. Importing a lower module's `domain` or
`persistence` is allowed (import-linter's `layers` contract enforces the direction).
"""

import ast
from pathlib import Path

MODULES = Path(__file__).resolve().parent.parent / "app" / "modules"


def _imported_modules(tree: ast.AST, package: list[str]) -> list[str]:
    """Absolute dotted names a file imports. `from pkg import name` also yields `pkg.name`
    (name may be a submodule/slice) and relative imports are resolved against `package`."""
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                if node.module:
                    base = [*base, *node.module.split(".")]
            elif node.module:
                base = node.module.split(".")
            else:
                continue
            modules.append(".".join(base))
            modules += [".".join([*base, a.name]) for a in node.names]
    return modules


def find_violations(modules_root: Path) -> list[str]:
    violations: list[str] = []
    for path in modules_root.rglob("*.py"):
        parts = path.relative_to(modules_root).parts
        if len(parts) < 4 or parts[1] != "features":  # module/features/slice/file.py
            continue
        module, slice_name = parts[0], parts[2]
        package = ["app", "modules", *parts[:-1]]
        offending: set[str] = set()
        for imported in _imported_modules(ast.parse(path.read_text()), package):
            segs = imported.split(".")
            if segs[:2] != ["app", "modules"] or len(segs) < 5 or segs[3] != "features":
                continue
            if segs[2] != module or segs[4] != slice_name:
                offending.add(".".join(segs[:5]))
        violations += [f"{path.relative_to(modules_root)} imports {m}" for m in sorted(offending)]
    return violations


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_real_tree_has_no_violations() -> None:
    assert find_violations(MODULES) == []


def test_detects_slice_importing_other_slice(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.auth.features.logout import x\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_detects_cross_module_features_import(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "registration/features/register/handler.py",
        "from app.modules.auth.features.login import handler\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_allows_importing_lower_module_persistence_and_own_slice(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "registration/features/register/endpoint.py",
        "from app.modules.auth.persistence.unit_of_work import get_uow\n"
        "from app.modules.registration.features.register import handler\n",
    )
    assert find_violations(tmp_path) == []


def test_detects_from_features_package_import_of_sibling_slice(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.auth.features import logout\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_detects_relative_import_of_sibling_slice(tmp_path: Path) -> None:
    _write(tmp_path, "auth/features/login/handler.py", "from ..logout import handler\n")
    assert len(find_violations(tmp_path)) == 1


def test_allows_relative_import_within_own_slice(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/endpoint.py",
        "from . import handler\nfrom .schemas import X\n",
    )
    assert find_violations(tmp_path) == []
