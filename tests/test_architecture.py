"""Checks the rule of the architecture (decision 0012).

client, backend and frontend are three programs that run on different
computers. They talk to each other only over HTTP, never by importing each
other. Whatever more than one of them needs lives in src/common/, and
src/common/ imports nothing from the three.

The test reads every Python file under src/ with the module ast (abstract
syntax tree) and looks at its import statements, without running the code.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"

# Which packages a part may import from src/. Itself and common.
ALLOWED = {
    "client": {"client", "common"},
    "backend": {"backend", "common"},
    "frontend": {"frontend", "common"},
    "common": {"common"},
}


def imported_src_packages(file):
    """Returns the src packages a file imports, e.g. {"common", "client"}."""
    tree = ast.parse(file.read_text(encoding="utf-8"))
    packages = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        else:
            continue
        for name in names:
            parts = name.split(".")
            if parts[0] == "src" and len(parts) > 1:
                packages.add(parts[1])
    return packages


def files_of(part):
    """Returns all Python files of a part, e.g. of src/frontend/."""
    return sorted((SRC / part).rglob("*.py"))


@pytest.mark.parametrize("part", sorted(ALLOWED))
def test_part_only_imports_itself_and_common(part):
    forbidden = []
    for file in files_of(part):
        for package in imported_src_packages(file) - ALLOWED[part]:
            forbidden.append(f"{file.relative_to(SRC)} imports src.{package}")
    assert forbidden == []


def test_the_check_finds_a_forbidden_import(tmp_path):
    # Does the test above really notice something? A test that can never
    # fail proves nothing.
    file = tmp_path / "example.py"
    file.write_text("from src.client.alerting.alarm import HARD\n",
                    encoding="utf-8")
    assert imported_src_packages(file) == {"client"}


def test_every_part_has_files():
    # Protects against a typo in ALLOWED: an empty folder would always pass.
    for part in ALLOWED:
        assert files_of(part), part
