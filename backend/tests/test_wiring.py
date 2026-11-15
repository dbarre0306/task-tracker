"""App wiring that is easy to forget when adding a module or entity."""

import ast
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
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
