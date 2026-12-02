"""The read side selects from `Table`s, which skip the ORM soft-delete listener."""

import ast
from pathlib import Path

import app.bootstrap  # noqa: F401  (imports every module's tables onto the shared metadata)
from app.persistence.metadata import metadata

QUERIES = Path(__file__).resolve().parents[2] / "app" / "queries"


def _soft_deletable() -> set[str]:
    return {name for name, table in metadata.tables.items() if "deleted_at" in table.c}


def unfiltered_tables(queries_root: Path, soft_deletable: set[str]) -> list[str]:
    """`file: table` for each table with a `deleted_at` column that a file imports from a
    module's `persistence.tables` but never filters on as `<table>.c.deleted_at`."""
    problems: list[str] = []
    for path in sorted(queries_root.rglob("*.py")):
        if "tests" in path.relative_to(queries_root).parts:
            continue
        text = path.read_text()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith(
                "persistence.tables"
            ):
                problems += [
                    f"{path.relative_to(queries_root)}: {a.name}"
                    for a in node.names
                    if a.name in soft_deletable and f"{a.name}.c.deleted_at" not in text
                ]
    return problems


def test_every_soft_deletable_table_the_read_side_selects_from_is_filtered() -> None:
    assert unfiltered_tables(QUERIES, _soft_deletable()) == []


def test_detects_a_soft_deletable_table_selected_without_the_filter(tmp_path: Path) -> None:
    (tmp_path / "q.py").write_text(
        "from app.modules.tasks.persistence.tables import tasks\nselect(tasks.c.id)\n"
    )

    assert unfiltered_tables(tmp_path, {"tasks"}) == ["q.py: tasks"]


def test_allows_a_filtered_table_and_one_without_deleted_at(tmp_path: Path) -> None:
    (tmp_path / "q.py").write_text(
        "from app.modules.tasks.persistence.tables import tasks\n"
        "from app.modules.users.persistence.tables import users\n"
        "select(tasks.c.id).where(tasks.c.deleted_at.is_(None))\n"
    )

    assert unfiltered_tables(tmp_path, {"tasks"}) == []
