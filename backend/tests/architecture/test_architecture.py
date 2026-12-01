"""Module and slice boundaries that import-linter wildcards can't express cleanly.

Any file under `<modules_root>/<module>/` may import another module only through a feature's
`local_endpoint.py`, and a file inside `features/<slice>/` may not import a sibling slice. Import
direction between modules is enforced separately by import-linter's `layers` contract.

A slice's `handler.py` reaches other modules only through its unit of work, which wraps the local
endpoints; it may import just their DTO types (names ending in `DTO`) for annotations.
"""

import ast
from pathlib import Path

MODULES = Path(__file__).resolve().parents[2] / "app" / "modules"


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
            if not (len(base) == 3 and base[:2] == ["app", "modules"]):
                modules.append(".".join(base))  # `from app.modules.x import n`: only n matters
            modules += [".".join([*base, a.name]) for a in node.names]
    return modules


def find_violations(modules_root: Path) -> list[str]:
    violations: list[str] = []
    for path in modules_root.rglob("*.py"):
        parts = path.relative_to(modules_root).parts
        if len(parts) < 2:  # modules/__init__.py
            continue
        module = parts[0]
        slice_name = parts[2] if len(parts) >= 4 and parts[1] == "features" else None
        package = ["app", "modules", *parts[:-1]]
        offending: set[str] = set()
        for imported in _imported_modules(ast.parse(path.read_text()), package):
            segs = imported.split(".")
            if segs[:2] != ["app", "modules"] or len(segs) < 3:
                continue
            if len(segs) == 3:  # `import app.modules.x` / `from app.modules import x`
                if segs[2] != module:  # the module root gives access to everything in it
                    offending.add(imported)
                continue
            other, sub = segs[2], segs[3]
            if other != module:
                if sub == "features" and len(segs) <= 5:
                    continue  # a bare `features` / slice package: what's under it is checked
                if not (sub == "features" and segs[5] == "local_endpoint"):
                    # only a feature's local_endpoint is importable
                    offending.add(".".join(segs[: 6 if sub == "features" else 4]))
                elif path.name == "handler.py" and len(segs) == 7 and not segs[6].endswith("DTO"):
                    offending.add(imported)  # handlers call other modules via their unit of work
            elif slice_name is not None and sub == "features" and len(segs) >= 5:
                if segs[4] != slice_name:  # sibling slice of the same module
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


def test_allows_cross_module_local_endpoint_import_and_own_slice(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "registration/features/register/unit_of_work.py",
        "from app.modules.auth.features.create_password_credential.local_endpoint import x\n"
        "from app.modules.users.features.get_user import local_endpoint\n"
        "from app.modules.registration.features.register import schemas\n",
    )
    assert find_violations(tmp_path) == []


def test_detects_handler_importing_a_local_endpoint_function(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.users.features.get_user.local_endpoint import get_user\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_allows_handler_importing_a_dto_and_unit_of_work_importing_a_local_endpoint(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.users.features.get_user.local_endpoint import UserDTO\n",
    )
    _write(
        tmp_path,
        "auth/features/login/unit_of_work.py",
        "from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user\n",
    )
    assert find_violations(tmp_path) == []


def test_detects_cross_module_handler_import(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.users.features.get_user.handler import handle\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_detects_cross_module_api_import(tmp_path: Path) -> None:
    _write(tmp_path, "auth/features/login/handler.py", "from app.modules.users.api import X\n")
    assert len(find_violations(tmp_path)) == 1


def test_detects_cross_module_persistence_import(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.users.persistence.repository import SqlUserRepository\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_detects_cross_module_domain_import_statement(tmp_path: Path) -> None:
    _write(tmp_path, "auth/persistence/repositories/x.py", "import app.modules.users.domain.user\n")
    assert len(find_violations(tmp_path)) == 1


def test_detects_from_package_import_of_private_subpackage(tmp_path: Path) -> None:
    _write(
        tmp_path, "auth/features/login/handler.py", "from app.modules.users import persistence\n"
    )
    assert len(find_violations(tmp_path)) == 1


def test_detects_cross_module_import_in_module_tests(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "registration/persistence/tests/test_x.py",
        "from app.modules.users.persistence.repository import SqlUserRepository\n",
    )
    assert len(find_violations(tmp_path)) == 1


def test_allows_own_module_internals_and_top_level_test_helpers(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/persistence/tests/test_x.py",
        "from app.modules.auth.persistence.repositories.refresh_tokens import X\n"
        "from app.bootstrap import start_mappers\n"
        "from tests.helpers.db import insert_user\n",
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
        "auth/features/login/rpc_endpoint.py",
        "from . import handler\nfrom .schemas import X\n",
    )
    assert find_violations(tmp_path) == []


def handler_classes(modules_root: Path) -> list[str]:
    """Classes in a slice's `handler.py` that act as the handler (named `*Handler` or defining
    `handle`). A handler is the module-level `async def handle(cmd, ..., uow)`; commands and
    results are plain dataclasses and don't count."""
    found: list[str] = []
    for path in sorted(modules_root.glob("*/features/*/handler.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.ClassDef):
                continue
            has_handle = any(
                isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name == "handle"
                for n in node.body
            )
            if node.name.endswith("Handler") or has_handle:
                found.append(f"{path.relative_to(modules_root)} defines class {node.name}")
    return found


def test_handlers_are_functions_not_classes() -> None:
    assert handler_classes(MODULES) == []


def test_detects_handler_class_named_handler(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "users/features/get_user/handler.py",
        "class GetUserHandler:\n    def __init__(self, uow): ...\n",
    )
    assert len(handler_classes(tmp_path)) == 1


def test_detects_handler_class_with_handle_method(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "users/features/get_user/handler.py",
        "class Anything:\n    async def handle(self, cmd): ...\n",
    )
    assert len(handler_classes(tmp_path)) == 1


def test_allows_handle_function_and_command_dataclasses(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "users/features/get_user/handler.py",
        "class GetUser: ...\nclass GetUserResult: ...\nasync def handle(cmd, uow): ...\n",
    )
    assert handler_classes(tmp_path) == []


LINTER = Path(__file__).resolve().parents[2] / ".importlinter"


def uncovered_by_linter(modules_root: Path, linter_text: str) -> list[str]:
    """Module packages (and their domain/features/persistence subpackages) that .importlinter
    does not name, i.e. that a new module would silently escape."""
    missing: list[str] = []
    for module in sorted(p for p in modules_root.iterdir() if (p / "__init__.py").exists()):
        names = [f"app.modules.{module.name}"] + [
            f"app.modules.{module.name}.{sub.name}"
            for sub in sorted(module.iterdir())
            if sub.is_dir() and (sub / "__init__.py").exists() and sub.name != "tests"
        ]
        missing += [n for n in names if n not in linter_text]
    return missing


def test_importlinter_names_every_module_and_subpackage() -> None:
    assert uncovered_by_linter(MODULES, LINTER.read_text()) == []


def test_detects_module_missing_from_importlinter(tmp_path: Path) -> None:
    (tmp_path / "billing" / "domain").mkdir(parents=True)
    (tmp_path / "billing" / "__init__.py").write_text("")
    (tmp_path / "billing" / "domain" / "__init__.py").write_text("")
    assert uncovered_by_linter(tmp_path, "app.modules.users") == [
        "app.modules.billing",
        "app.modules.billing.domain",
    ]


def test_detects_module_root_import_statement(tmp_path: Path) -> None:
    _write(tmp_path, "auth/persistence/repositories/x.py", "import app.modules.users\n")
    assert len(find_violations(tmp_path)) == 1


def test_detects_from_modules_import_other_module(tmp_path: Path) -> None:
    _write(tmp_path, "auth/persistence/repositories/x.py", "from app.modules import users\n")
    assert len(find_violations(tmp_path)) == 1


def test_detects_star_import_from_other_module(tmp_path: Path) -> None:
    _write(tmp_path, "auth/persistence/repositories/x.py", "from app.modules.users import *\n")
    assert len(find_violations(tmp_path)) == 1


def test_allows_from_other_module_import_features_package(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "auth/features/login/handler.py",
        "from app.modules.users.features import get_user\n",
    )
    assert find_violations(tmp_path) == []


def test_allows_importing_own_module_root(tmp_path: Path) -> None:
    _write(tmp_path, "auth/persistence/repositories/x.py", "import app.modules.auth\n")
    assert find_violations(tmp_path) == []
