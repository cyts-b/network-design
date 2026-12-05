import runpy
from pathlib import Path

import pytest

EXAMPLES = sorted((Path(__file__).parents[1] / "examples").glob("*.py"))


def test_examples_found():
    assert {p.name for p in EXAMPLES} >= {
        "quickstart.py",
        "custom_network.py",
        "random_instances.py",
    }


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_runs(path, capsys):
    runpy.run_path(str(path), run_name="__main__")
    out = capsys.readouterr().out
    assert out.strip()
    if path.name == "custom_network.py":
        assert "VSET found the optimal topology: True" in out
