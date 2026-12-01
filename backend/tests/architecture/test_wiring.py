"""App wiring that is easy to forget when adding a module or entity."""

import ast
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
MODULES = BACKEND / "app" / "modules"
ENV = BACKEND / "migrations" / "env.py"


def test_soft_delete_listener_is_registered_by_bootstrap() -> None:
    # Fresh interpreter: importing soft_delete here would register the listener by itself.
    code = (
        "import sys, app.bootstrap\n"
        "assert 'app.persistence.soft_delete' in sys.modules, 'soft_delete never imported'"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, capture_output=True)
    assert result.returncode == 0, result.stderr.decode()


def _imported(env_path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(env_path.read_text())):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names |= {f"{node.module}.{a.name}" for a in node.names}
    return names


def missing_table_imports(modules_root: Path, env_path: Path) -> list[str]:
    """Modules with a persistence/tables.py that Alembic's env.py does not import."""
    imported = _imported(env_path)
    return [
        f"app.modules.{path.parent.parent.name}.persistence.tables"
        for path in sorted(modules_root.glob("*/persistence/tables.py"))
        if f"app.modules.{path.parent.parent.name}.persistence.tables" not in imported
    ]


def test_env_imports_every_module_tables() -> None:
    assert missing_table_imports(MODULES, ENV) == []


def test_detects_module_tables_missing_from_env(tmp_path: Path) -> None:
    (tmp_path / "billing" / "persistence").mkdir(parents=True)
    (tmp_path / "billing" / "persistence" / "tables.py").write_text("")
    env = tmp_path / "env.py"
    env.write_text("from app.modules.users.persistence import tables\n")
    assert missing_table_imports(tmp_path, env) == ["app.modules.billing.persistence.tables"]


def test_accepts_module_tables_imported_via_from_import(tmp_path: Path) -> None:
    (tmp_path / "billing" / "persistence").mkdir(parents=True)
    (tmp_path / "billing" / "persistence" / "tables.py").write_text("")
    env = tmp_path / "env.py"
    env.write_text("from app.modules.billing.persistence import tables as _t\n")
    assert missing_table_imports(tmp_path, env) == []


APP = BACKEND / "app"


def bare_get_session_uses(app_root: Path) -> list[str]:
    """`Depends(get_session...)` outside session.py. Only `SessionDep` (scope="function") may be
    used: a bare Depends has request scope, i.e. a second session committed after the response."""
    offenders: list[str] = []
    for path in sorted(app_root.rglob("*.py")):
        if path.name == "session.py" and path.parent.name == "persistence":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if (
                isinstance(node, ast.Call)
                and getattr(node.func, "id", getattr(node.func, "attr", None)) == "Depends"
                and node.args
                and getattr(node.args[0], "id", getattr(node.args[0], "attr", None))
                == "get_session"
            ):
                offenders.append(f"{path.relative_to(app_root)}:{node.lineno}")
    return offenders


def test_get_session_is_only_used_through_session_dep() -> None:
    assert bare_get_session_uses(APP) == []


def test_detects_bare_depends_get_session(tmp_path: Path) -> None:
    (tmp_path / "x.py").write_text(
        "from fastapi import Depends\n"
        "from app.persistence.session import get_session\n"
        "async def dep(session=Depends(get_session)): ...\n"
    )
    assert bare_get_session_uses(tmp_path) == ["x.py:3"]


def test_allows_session_dep(tmp_path: Path) -> None:
    (tmp_path / "x.py").write_text(
        "from app.persistence.session import SessionDep\nasync def dep(session: SessionDep): ...\n"
    )
    assert bare_get_session_uses(tmp_path) == []


def _endpoint_files(module_dir: Path) -> list[Path]:
    features = module_dir / "features"
    return sorted([*features.glob("*/rpc_endpoint.py"), *features.glob("*/endpoint.py")])


def router_wiring_problems(modules_root: Path) -> list[str]:
    """Modules whose `routers.py` is missing, superfluous, or omits one of their HTTP slices."""
    problems: list[str] = []
    for module_dir in sorted(p for p in modules_root.iterdir() if (p / "__init__.py").exists()):
        endpoints = _endpoint_files(module_dir)
        routers = module_dir / "routers.py"
        if not endpoints:
            if routers.exists():
                problems.append(f"{module_dir.name}: routers.py but no HTTP slice")
            continue
        if not routers.exists():
            problems.append(f"{module_dir.name}: HTTP slices but no routers.py")
            continue
        imported = _imported(routers)
        problems += [
            f"{module_dir.name}: routers.py does not import {e.parent.name}"
            for e in endpoints
            if f"app.modules.{module_dir.name}.features.{e.parent.name}.{e.stem}" not in imported
        ]
    return problems


def test_every_http_slice_is_listed_in_its_modules_routers() -> None:
    assert router_wiring_problems(MODULES) == []


def test_detects_http_module_without_routers(tmp_path: Path) -> None:
    slice_dir = tmp_path / "billing" / "features" / "pay"
    slice_dir.mkdir(parents=True)
    (tmp_path / "billing" / "__init__.py").write_text("")
    (slice_dir / "rpc_endpoint.py").write_text("")
    assert router_wiring_problems(tmp_path) == ["billing: HTTP slices but no routers.py"]


def test_detects_unlisted_slice_and_superfluous_routers(tmp_path: Path) -> None:
    slice_dir = tmp_path / "billing" / "features" / "pay"
    slice_dir.mkdir(parents=True)
    (tmp_path / "billing" / "__init__.py").write_text("")
    (slice_dir / "rpc_endpoint.py").write_text("")
    (tmp_path / "billing" / "routers.py").write_text("ROUTERS = []\n")
    (tmp_path / "audit").mkdir()
    (tmp_path / "audit" / "__init__.py").write_text("")
    (tmp_path / "audit" / "routers.py").write_text("")
    assert router_wiring_problems(tmp_path) == [
        "audit: routers.py but no HTTP slice",
        "billing: routers.py does not import pay",
    ]
