import pytest

from network_design import __version__
from network_design.cli import main


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_datasets(capsys):
    main(["datasets"])
    out = capsys.readouterr().out
    assert "random_4_sources" in out
    assert "large_graph_cluster_6" in out


def test_algorithms(capsys):
    main(["algorithms"])
    out = capsys.readouterr().out
    for abbreviation in ("LS", "DC", "NDC", "ET", "NET", "VNS", "Tabu", "VSLS", "VSDC", "VSET"):
        assert abbreviation in out


def test_solve_reproduces_stored_solution(capsys):
    main(["solve", "random_5_sources", "3", "ET", "--edges"])
    out = capsys.readouterr().out
    assert "same topology as stored:     yes" in out
    assert out.count(" -- ") == 5


def test_solve_rejects_unknown_algorithm():
    with pytest.raises(SystemExit, match="unknown algorithm"):
        main(["solve", "random_5_sources", "3", "nonexistent"])


def test_table_output_directory(tmp_path, capsys):
    main(["table", "4", "sink-range", "--output", str(tmp_path / "t")])
    written = sorted(p.name for p in (tmp_path / "t").iterdir())
    assert written == [
        "sink_location_cost_range.csv",
        "sink_location_cost_range.md",
        "table_4.csv",
        "table_4.md",
    ]


def test_unknown_table_and_figure(tmp_path):
    with pytest.raises(SystemExit):
        main(["table", "7", "-o", str(tmp_path)])
    with pytest.raises(SystemExit):
        main(["figure", "3", "-o", str(tmp_path)])


def test_figure_output_directory(tmp_path):
    pytest.importorskip("matplotlib")
    main(["figure", "14", "-o", str(tmp_path)])
    assert (tmp_path / "figure_14.png").is_file()


def test_figure_without_matplotlib_explains_the_extra(tmp_path, monkeypatch):
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name, *a: None if name == "matplotlib" else real(name, *a),
    )
    with pytest.raises(SystemExit, match="'plot' extra"):
        main(["figure", "14", "-o", str(tmp_path)])
