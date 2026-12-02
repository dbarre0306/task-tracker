"""Shape rules for the read side: `app/queries/<area>/<slice>/`, one folder per query."""

import ast
from pathlib import Path

from tests.architecture.test_wiring import _imported

QUERIES = Path(__file__).resolve().parents[2] / "app" / "queries"


def _slices(root: Path) -> list[Path]:
    return sorted(p for p in root.glob("*/*") if p.is_dir() and (p / "__init__.py").exists())


def sibling_slice_imports(root: Path) -> list[str]:
    """Files that import another slice of the read side: a slice stands alone."""
    found: list[str] = []
    for slice_dir in _slices(root):
        own = f"app.queries.{slice_dir.parent.name}.{slice_dir.name}"
        for path in sorted(slice_dir.rglob("*.py")):
            others = {
                ".".join(name.split(".")[:4])
                for name in _imported(path)
                if name.startswith("app.queries.") and len(name.split(".")) >= 4
            } - {own}
            found += [f"{path.relative_to(root)} imports {other}" for other in sorted(others)]
    return found


def test_read_slices_do_not_import_each_other() -> None:
    assert sibling_slice_imports(QUERIES) == []


def test_detects_a_slice_importing_a_sibling(tmp_path: Path) -> None:
    for name in ("a", "b"):
        (tmp_path / "tasks" / name).mkdir(parents=True)
        (tmp_path / "tasks" / name / "__init__.py").write_text("")
    (tmp_path / "tasks" / "a" / "handler.py").write_text("from app.queries.tasks.b import query\n")

    assert sibling_slice_imports(tmp_path) == ["tasks/a/handler.py imports app.queries.tasks.b"]


def handler_classes(root: Path) -> list[str]:
    """Classes in a read slice's `handler.py` named `*Handler` or defining `handle`."""
    found: list[str] = []
    for path in sorted(root.glob("*/*/handler.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ClassDef) and (
                node.name.endswith("Handler")
                or any(
                    isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name == "handle"
                    for n in node.body
                )
            ):
                found.append(f"{path.relative_to(root)} defines class {node.name}")
    return found


def test_read_handlers_are_functions_not_classes() -> None:
    assert handler_classes(QUERIES) == []


def unlisted_endpoints(root: Path) -> list[str]:
    """Read slices with an `rpc_endpoint.py` that `routers.py` does not import."""
    imported = _imported(root / "routers.py")
    return [
        f"{e.parent.parent.name}.{e.parent.name}"
        for e in sorted(root.glob("*/*/rpc_endpoint.py"))
        if f"app.queries.{e.parent.parent.name}.{e.parent.name}.rpc_endpoint" not in imported
    ]


def test_every_read_slice_is_listed_in_the_read_side_routers() -> None:
    assert unlisted_endpoints(QUERIES) == []


def test_detects_an_unlisted_read_slice(tmp_path: Path) -> None:
    (tmp_path / "tasks" / "list_tasks").mkdir(parents=True)
    (tmp_path / "tasks" / "list_tasks" / "rpc_endpoint.py").write_text("")
    (tmp_path / "routers.py").write_text("ROUTERS = []\n")

    assert unlisted_endpoints(tmp_path) == ["tasks.list_tasks"]


def shared_packages(root: Path) -> list[str]:
    """Areas with a `shared` package: use cases share no code, so each reads on its own."""
    return [str(p.relative_to(root)) for p in sorted(root.glob("*/shared")) if p.is_dir()]


def test_read_side_has_no_shared_code() -> None:
    assert shared_packages(QUERIES) == []


def test_detects_a_shared_package_and_a_slice_importing_it(tmp_path: Path) -> None:
    for name in ("shared", "a"):
        (tmp_path / "tasks" / name).mkdir(parents=True)
        (tmp_path / "tasks" / name / "__init__.py").write_text("")
    (tmp_path / "tasks" / "a" / "handler.py").write_text(
        "from app.queries.tasks.shared.assignee import Assignee\n"
    )

    assert shared_packages(tmp_path) == ["tasks/shared"]
    assert sibling_slice_imports(tmp_path) == [
        "tasks/a/handler.py imports app.queries.tasks.shared"
    ]
