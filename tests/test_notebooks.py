"""Run every example notebook from start to finish."""

from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

NOTEBOOKS = sorted((Path(__file__).parents[1] / "examples").glob("*.ipynb"))


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_notebook_runs(path):
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(
        notebook, timeout=120, resources={"metadata": {"path": str(path.parent)}}
    ).execute()


def test_both_languages_have_the_same_code():
    for path in NOTEBOOKS:
        if ".en-US" in path.name:
            other = path.with_name(path.name.replace(".en-US", ".pt-BR"))
            code = [
                [c.source for c in nbformat.read(p, as_version=4).cells if c.cell_type == "code"]
                for p in (path, other)
            ]
            assert code[0] == code[1]
