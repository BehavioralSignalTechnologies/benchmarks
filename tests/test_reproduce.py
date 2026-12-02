import json

from conftest import EXAMPLE

from benchmarks.cli import main


def corpora(*names):
    options = {
        "msp-podcast": ["--msp-podcast", str(EXAMPLE / "corpora" / "msp-podcast")],
        "iemocap": ["--iemocap", str(EXAMPLE / "corpora" / "iemocap")],
        "crema-d": ["--crema-d", str(EXAMPLE / "corpora" / "crema-d")],
    }
    return [arg for name in names for arg in options[name]]


ALL = ("msp-podcast", "iemocap", "crema-d")


def reproduce(root, *extra):
    return main(["--benchmark-dir", str(root), "reproduce", *extra])


def outputs(root):
    return (
        (root / "results" / "scores.json").read_bytes(),
        (root / "RESULTS.md").read_bytes(),
    )


def test_all_corpora_reproduce_the_committed_example(example):
    assert reproduce(example, *corpora(*ALL)) == 0

    scores = json.loads((example / "results" / "scores.json").read_text())
    committed = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    assert scores["datasets"] == committed["datasets"]
    assert (example / "RESULTS.md").read_text() == (EXAMPLE / "RESULTS.md").read_text()


def test_clip_without_json_counts_as_no_answer(example):
    reproduce(example, *corpora(*ALL))

    scores = json.loads((example / "results" / "scores.json").read_text())
    for dataset in scores["datasets"].values():
        for system in dataset["systems"].values():
            assert all(task["no_answer"] >= 1 for task in system.values())


def test_reproduce_twice_gives_identical_files(example):
    reproduce(example, *corpora(*ALL))
    first = outputs(example)

    reproduce(example, *corpora(*ALL))

    assert outputs(example) == first


def test_one_corpus_keeps_the_other_block(example, capsys):
    before = json.loads((example / "results" / "scores.json").read_text())

    assert reproduce(example, *corpora("iemocap")) == 0

    after = json.loads((example / "results" / "scores.json").read_text())
    assert (
        after["datasets"]["msp-podcast-1.12-test1"] == before["datasets"]["msp-podcast-1.12-test1"]
    )
    assert "skipped msp-podcast-1.12-test1: no corpus folder given" in capsys.readouterr().out


def test_crema_d_alone_keeps_the_other_blocks(example, capsys):
    before = json.loads((example / "results" / "scores.json").read_text())

    assert reproduce(example, *corpora("crema-d")) == 0

    after = json.loads((example / "results" / "scores.json").read_text())
    assert after == before
    out = capsys.readouterr().out
    assert "skipped msp-podcast-1.12-test1: no corpus folder given" in out
    assert "skipped iemocap-session5: no corpus folder given" in out
    assert "skipped crema-d" not in out


def test_one_corpus_after_a_changed_mapping_writes_nothing(example, capsys):
    mapping_path = example / "mappings" / "behavioral-signals.json"
    mapping = json.loads(mapping_path.read_text())
    mapping["emotion"]["surprised"] = "happy"
    mapping_path.write_text(json.dumps(mapping, indent=2) + "\n")
    before = outputs(example)

    assert reproduce(example, *corpora("iemocap", "crema-d")) == 2

    assert capsys.readouterr().err == (
        "the inputs changed since scores.json was written; give --msp-podcast too\n"
    )
    assert outputs(example) == before


def test_no_corpus_prints_the_usage(example, capsys):
    assert reproduce(example) == 2
    assert "usage:" in capsys.readouterr().err


def test_missing_label_file_writes_nothing(example, tmp_path, capsys):
    before = outputs(example)

    assert reproduce(example, "--iemocap", str(tmp_path / "empty")) == 2

    expected = tmp_path / "empty" / "Session5" / "dialog" / "EmoEvaluation"
    assert f"label file not found: {expected}" in capsys.readouterr().err
    assert outputs(example) == before


def test_changed_result_file_is_a_checksum_mismatch(example, capsys):
    path = example.parent / "served" / "behavioral-signals-example-1.tar.gz"
    data = bytearray(path.read_bytes())
    data[-1] ^= 1
    path.write_bytes(bytes(data))
    before = outputs(example)

    assert reproduce(example, *corpora(*ALL)) == 2

    assert "checksum mismatch: behavioral-signals-example-1.tar.gz" in capsys.readouterr().err
    assert outputs(example) == before


def test_unreachable_result_file_is_a_one_line_error(example, capsys):
    path = example.parent / "served" / "behavioral-signals-example-1.tar.gz"
    path.unlink()
    before = outputs(example)

    assert reproduce(example, *corpora(*ALL)) == 2

    assert f"download failed: {path.as_uri()}: " in capsys.readouterr().err
    assert outputs(example) == before


def test_unknown_system_writes_nothing(example, capsys):
    path = example / "results" / "sources.json"
    sources = json.loads(path.read_text())
    sources["systems"][0]["system"] = "other"
    path.write_text(json.dumps(sources, indent=2) + "\n")
    before = outputs(example)

    assert reproduce(example, *corpora(*ALL)) == 2

    assert capsys.readouterr().err == f"unknown system in {path}: other\n"
    assert outputs(example) == before


def test_results_dir_reads_folders_without_download(example):
    assert (
        reproduce(
            example,
            "--results-dir",
            str(EXAMPLE / "answers"),
            *corpora(*ALL),
        )
        == 0
    )
    assert not (example.parent / "cache").exists()


def test_changed_mapping_without_crema_d_names_its_option_once(example, capsys):
    mapping_path = example / "mappings" / "behavioral-signals.json"
    mapping = json.loads(mapping_path.read_text())
    mapping["emotion"]["surprised"] = "happy"
    mapping_path.write_text(json.dumps(mapping, indent=2) + "\n")

    assert reproduce(example, *corpora("msp-podcast", "iemocap")) == 2

    assert capsys.readouterr().err == (
        "the inputs changed since scores.json was written; give --crema-d too\n"
    )


def test_missing_vote_table_writes_nothing(example, tmp_path, capsys):
    before = outputs(example)

    assert reproduce(example, "--crema-d", str(tmp_path / "empty")) == 2

    expected = tmp_path / "empty" / "processedResults" / "tabulatedVotes.csv"
    assert f"label file not found: {expected}" in capsys.readouterr().err
    assert outputs(example) == before
