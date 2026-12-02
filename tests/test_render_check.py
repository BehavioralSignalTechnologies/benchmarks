import re
import json
import shutil

import pytest
from conftest import EXAMPLE

from benchmarks.cli import main
from benchmarks.tables import INTERNAL_RESULTS, INTERNAL_SENTENCE, render, headline
from benchmarks.datasets import DATASETS, EMOTION_DIR, INTERNAL_TEST_SET_TITLE


TASK_HEADINGS = ["## Emotion", "## Valence", "## Arousal"]


def tables(page):
    """Maps each task heading of a page to the rows of its table, split into cells."""
    found = {}
    for part in page.split("\n## ")[1:]:
        title, _, body = part.partition("\n")
        lines = [line for line in body.splitlines() if line.startswith("| ")]
        if lines:
            found[title] = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    return found


def body_rows(table):
    return table[2:]


def test_page_has_one_table_per_task_with_a_row_per_test_set():
    page = (EXAMPLE / "RESULTS.md").read_text()

    headings = [line for line in page.splitlines() if line.startswith("## ")]
    found = tables(page)

    assert headings == [*TASK_HEADINGS, f"## {INTERNAL_TEST_SET_TITLE}"]
    assert list(found) == ["Emotion", "Valence", "Arousal"]
    for task, table in found.items():
        assert sorted(cells[0] for cells in body_rows(table)) == sorted(
            [
                *(dataset.title for dataset in DATASETS.values() if task.lower() in dataset.tasks),
                INTERNAL_TEST_SET_TITLE,
            ]
        )
    assert "Most common class" not in page
    assert "Outside the four" not in page


def test_rows_run_from_the_highest_macro_f1_down():
    found = tables((EXAMPLE / "RESULTS.md").read_text())

    for table in found.values():
        column = table[0].index("Macro F1")
        scores = [float(row[column]) for row in body_rows(table)]
        assert scores == sorted(scores, reverse=True)
    assert [row[0] for row in body_rows(found["Emotion"])] == [
        "IEMOCAP session 5",
        "CREMA-D, intended emotion",
        "MSP-Podcast 1.12 Test1",
        "CREMA-D, perceived emotion",
        INTERNAL_TEST_SET_TITLE,
    ]


def test_one_run_is_named_once_and_its_rows_carry_no_run_columns():
    page = (EXAMPLE / "RESULTS.md").read_text()

    assert (
        "The scores come from the Behavioral Signals API, model version example-1, run on 2026-01-01."
        in page
    )
    for table in tables(page).values():
        assert table[0][:2] == ["Test set", "Clips"]
        assert table[0][-1] == "Macro F1"


def test_two_runs_name_the_run_of_each_row(copy):
    scores = json.loads((copy / "results" / "scores.json").read_text())
    sources = json.loads((copy / "results" / "sources.json").read_text())
    later = {**sources["systems"][0], "model_version": "example-2", "run_date": "2026-02-01"}
    sources["systems"].append(later)
    for block in scores["datasets"].values():
        block["systems"]["behavioral-signals-example-2"] = block["systems"][
            "behavioral-signals-example-1"
        ]

    page = render(scores, sources, copy)

    assert "Each row names the run it comes from." in page
    emotion = tables(page)["Emotion"]
    assert emotion[0][:5] == ["Test set", "System", "Model version", "Run date", "Clips"]
    assert [cells[2] for cells in body_rows(emotion)][:2] == ["example-1", "example-2"]


def test_clips_column_gives_the_clips_each_row_is_scored_on():
    scores = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    internal = json.loads((EXAMPLE / INTERNAL_RESULTS).read_text())["clips"]
    found = tables((EXAMPLE / "RESULTS.md").read_text())

    for title, table in found.items():
        task = title.lower()
        expected = {
            dataset.title: scores["datasets"][dataset_id][
                "emotion_clips" if task == "emotion" else "clips"
            ]
            for dataset_id, dataset in DATASETS.items()
            if task in dataset.tasks
        }
        expected[INTERNAL_TEST_SET_TITLE] = internal[task]
        assert {cells[0]: int(cells[1]) for cells in body_rows(table)} == expected


def test_every_row_carries_every_metric_its_key_allows_and_no_per_class_score():
    page = (EXAMPLE / "RESULTS.md").read_text()

    found = tables(page)

    assert found["Emotion"][0][2:] == ["Accuracy", "UAR", "Macro F1"]
    for task in ("Valence", "Arousal"):
        assert found[task][0][2:] == ["CCC", "Accuracy", "UAR", "Macro F1"]
    for task, table in found.items():
        for row in body_rows(table):
            empty = [table[0][i] for i, cell in enumerate(row) if cell == ""]
            assert empty == (
                ["CCC"] if row[0] == INTERNAL_TEST_SET_TITLE and task != "Emotion" else []
            )
    assert not re.search(r"\b(low|middle|high)\b", page)


@pytest.fixture
def copy(tmp_path):
    root = tmp_path / "example"
    shutil.copytree(EXAMPLE, root)
    return root


def check(root):
    return main(["--benchmark-dir", str(root), "render", "--check"])


def test_committed_pages_are_up_to_date():
    assert check(EXAMPLE) == 0
    assert main(["render", "--check"]) == 0


def test_edited_page_is_out_of_date(copy, capsys):
    with (copy / "RESULTS.md").open("a") as page:
        page.write("edited\n")

    assert check(copy) == 1
    assert "RESULTS.md is out of date" in capsys.readouterr().err


def test_edited_mapping_makes_scores_out_of_date(copy, capsys):
    path = copy / "mappings" / "behavioral-signals.json"
    path.write_text(path.read_text().replace('"weak": "low"', '"weak": "middle"'))

    assert check(copy) == 1
    error = capsys.readouterr().err
    assert "scores.json is out of date:" in error
    assert error.rstrip().endswith("mappings/behavioral-signals.json")


def test_sources_without_systems_is_a_one_line_error(copy, capsys):
    path = copy / "results" / "sources.json"
    path.write_text("{}\n")

    assert check(copy) == 2
    assert capsys.readouterr().err == f"{path} has no systems list\n"


def test_unknown_system_is_a_one_line_error_and_writes_nothing(copy, capsys):
    path = copy / "results" / "sources.json"
    sources = json.loads(path.read_text())
    sources["systems"][0]["system"] = "other"
    path.write_text(json.dumps(sources))
    before = (copy / "RESULTS.md").read_bytes()

    assert main(["--benchmark-dir", str(copy), "render"]) == 2

    assert capsys.readouterr().err == f"unknown system in {path}: other\n"
    assert (copy / "RESULTS.md").read_bytes() == before


def test_example_mappings_equal_the_published_ones():
    for path in sorted((EXAMPLE.parents[2] / "emotion" / "mappings").glob("*.json")):
        assert (EXAMPLE / "mappings" / path.name).read_bytes() == path.read_bytes()


@pytest.mark.parametrize("page_dir", [EXAMPLE.parents[2] / "emotion", EXAMPLE])
def test_links_of_the_result_pages_resolve(page_dir):
    page = (page_dir / "RESULTS.md").read_text()

    targets = re.findall(r"\]\(([^)#]+)\)", page)

    assert targets
    for target in targets:
        assert (page_dir / target).exists(), target


def test_published_page_links_the_readme_and_the_protocol():
    page = (EXAMPLE.parents[2] / "emotion" / "RESULTS.md").read_text()

    targets = re.findall(r"\]\(([^)#]+)\)", page)

    assert {"README.md", "PROTOCOL.md"} <= set(targets)


def test_headline_is_the_emotion_table_of_the_results_page():
    scores = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    sources = json.loads((EXAMPLE / "results" / "sources.json").read_text())
    internal = json.loads((EXAMPLE / INTERNAL_RESULTS).read_text())
    page = (EXAMPLE / "RESULTS.md").read_text()

    text = headline(scores, sources, internal)

    assert "model version example-1" in text
    assert tables("\n## Emotion\n" + text)["Emotion"] == tables(page)["Emotion"]


def test_headline_without_an_emotion_score_of_the_latest_run_is_the_no_results_sentence():
    scores = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    sources = json.loads((EXAMPLE / "results" / "sources.json").read_text())
    later = {**sources["systems"][0], "model_version": "example-2", "run_date": "2026-02-01"}
    sources["systems"].append(later)

    assert headline(scores, sources) == "Results will be published soon.\n"


def test_render_writes_the_readme_headline_and_the_check_compares_it(tmp_path, capsys):
    root = tmp_path / "example"
    shutil.copytree(EXAMPLE, root)
    readme = tmp_path / "README.md"
    readme.write_text(
        "# Benchmarks\n\n<!-- example headline: written by benchmark render, do not edit -->\n"
        "<!-- end of example headline -->\n\n## Licence\n"
    )

    assert check(root) == 1
    assert capsys.readouterr().err.rstrip().endswith("README.md is out of date")
    assert main(["--benchmark-dir", str(root), "render"]) == 0
    assert check(root) == 0
    text = readme.read_text()
    assert "| MSP-Podcast 1.12 Test1 | 10 | 70.0 | 68.8 | 72.9 |\n" in text
    assert text.startswith("# Benchmarks\n\n")
    assert text.endswith("<!-- end of example headline -->\n\n## Licence\n")


def internal_part(page):
    return page.split(f"\n## {INTERNAL_TEST_SET_TITLE}\n", 1)[1]


def test_example_page_ends_with_the_note_on_the_internal_set():
    section = internal_part((EXAMPLE / "RESULTS.md").read_text())

    assert INTERNAL_SENTENCE in section
    assert "\n## " not in section
    assert "| " not in section


@pytest.mark.parametrize("totals", [None, {"systems": []}])
def test_internal_totals_without_a_system_leave_the_page_without_the_section(copy, totals):
    path = copy / INTERNAL_RESULTS
    if totals is None:
        path.unlink()
    else:
        path.write_text(json.dumps({**json.loads(path.read_text()), **totals}))
    scores = json.loads((copy / "results" / "scores.json").read_text())
    sources = json.loads((copy / "results" / "sources.json").read_text())

    page = render(scores, sources, copy)

    assert f"## {INTERNAL_TEST_SET_TITLE}" not in page
    assert INTERNAL_TEST_SET_TITLE not in page
    assert sorted(cells[0] for cells in body_rows(tables(page)["Emotion"])) == sorted(
        dataset.title for dataset in DATASETS.values()
    )


def test_internal_totals_without_a_public_run_leave_the_page_without_results(copy):
    scores = json.loads((copy / "results" / "scores.json").read_text())

    page = render(scores, {"systems": []}, copy)

    assert "No results are published yet." in page
    assert INTERNAL_TEST_SET_TITLE not in page
    assert "except those of the internal test set" not in page


def test_page_says_why_the_internal_ccc_cells_are_empty():
    page = (EXAMPLE / "RESULTS.md").read_text()

    assert "its CCC cells are empty" in internal_part(page)


def test_changed_internal_total_makes_the_page_out_of_date(copy, capsys):
    path = copy / INTERNAL_RESULTS
    totals = json.loads(path.read_text())
    totals["systems"][0]["scores"]["valence"]["accuracy"] = 0.123456
    path.write_text(json.dumps(totals))

    assert check(copy) == 1
    assert "RESULTS.md is out of date" in capsys.readouterr().err


def test_published_page_with_internal_totals_says_which_numbers_cannot_be_recomputed(tmp_path):
    root = tmp_path / "emotion"
    shutil.copytree(EMOTION_DIR, root)
    shutil.copy(EXAMPLE / INTERNAL_RESULTS, root / INTERNAL_RESULTS)
    scores = json.loads((root / "results" / "scores.json").read_text())
    sources = json.loads((root / "results" / "sources.json").read_text())

    page = render(scores, sources, root)

    assert page.splitlines()[2].startswith(
        "Every number on this page except those of the internal test set can be recomputed"
    )
    assert "No results are published yet." not in page
    assert "[dataset card](datasets/internal-test-set.md)" in internal_part(page)


def set_path(totals, keys, value):
    *parents, last = keys
    for key in parents:
        totals = totals[key]
    if value is None:
        del totals[last]
    else:
        totals[last] = value


@pytest.mark.parametrize(
    ("keys", "value", "problem"),
    [
        (["clips"], None, "clips must give a positive count for emotion, valence, arousal"),
        (
            ["clips", "valence"],
            None,
            "clips must give a positive count for emotion, valence, arousal",
        ),
        (["clips", "emotion"], 0, "clips must give a positive count for emotion, valence, arousal"),
        (["systems"], None, "has no systems list"),
        (["systems", 0, "name"], None, "systems[0] has no name"),
        (["systems", 0, "model_version"], None, "systems[0] has no model_version"),
        (["systems", 0, "run_date"], None, "systems[0] has no run_date"),
        (["systems", 0, "scores"], None, "systems[0] has no scores"),
        (
            ["systems", 0, "scores", "valence", "accuracy"],
            None,
            "systems[0].scores.valence.accuracy must be a number between 0 and 1",
        ),
        (
            ["systems", 0, "scores", "arousal", "accuracy"],
            68.1,
            "systems[0].scores.arousal.accuracy must be a number between 0 and 1",
        ),
        (
            ["systems", 0, "scores", "emotion", "macro_f1"],
            -0.1,
            "systems[0].scores.emotion.macro_f1 must be a number between 0 and 1",
        ),
        (
            ["systems", 0, "scores", "emotion", "no_answer"],
            None,
            "systems[0].scores.emotion.no_answer must be a whole number of clips",
        ),
        (
            ["systems", 0, "scores", "arousal", "no_answer"],
            2.5,
            "systems[0].scores.arousal.no_answer must be a whole number of clips",
        ),
        (
            ["systems", 0, "scores", "emotion", "outside_four"],
            None,
            "systems[0].scores.emotion.outside_four must be a whole number of clips",
        ),
        (
            ["systems", 0, "scores", "emotion", "no_answer"],
            99999,
            "systems[0].scores.emotion.no_answer is more than the 2000 clips of emotion",
        ),
        (
            ["systems", 0, "scores", "valence", "no_answer"],
            1501,
            "systems[0].scores.valence.no_answer is more than the 1500 clips of valence",
        ),
        (
            ["systems", 0, "scores", "emotion", "outside_four"],
            2001,
            "systems[0].scores.emotion.outside_four is more than the 2000 clips of emotion",
        ),
        (
            ["systems", 0, "scores", "dominance"],
            {"accuracy": 0.5, "macro_f1": 0.5, "no_answer": 0},
            "systems[0].scores has an unknown task: dominance",
        ),
    ],
)
def test_invalid_internal_totals_are_a_one_line_error_and_write_nothing(
    copy, capsys, keys, value, problem
):
    path = copy / INTERNAL_RESULTS
    totals = json.loads(path.read_text())
    set_path(totals, keys, value)
    path.write_text(json.dumps(totals))
    before = (copy / "RESULTS.md").read_bytes()

    assert main(["--benchmark-dir", str(copy), "render"]) == 2
    assert check(copy) == 2

    error = capsys.readouterr().err.splitlines()
    assert error == [error[0], error[0]]
    assert error[0].startswith(str(path))
    assert error[0].endswith(problem)
    assert (copy / "RESULTS.md").read_bytes() == before


def test_internal_totals_that_are_not_json_are_a_one_line_error(copy, capsys):
    path = copy / INTERNAL_RESULTS
    path.write_text("{")

    assert check(copy) == 2
    assert capsys.readouterr().err.startswith(f"{path} is not valid JSON: ")


def test_reproduce_with_invalid_internal_totals_writes_nothing(copy, capsys):
    path = copy / INTERNAL_RESULTS
    totals = json.loads(path.read_text())
    del totals["systems"][0]["scores"]["emotion"]["no_answer"]
    path.write_text(json.dumps(totals))
    written = {name: (copy / name).read_bytes() for name in ("RESULTS.md", "results/scores.json")}

    code = main(
        [
            "--benchmark-dir",
            str(copy),
            "reproduce",
            "--results-dir",
            str(copy / "answers"),
            "--msp-podcast",
            str(copy / "corpora" / "msp-podcast"),
            "--iemocap",
            str(copy / "corpora" / "iemocap"),
        ]
    )

    assert code == 2
    assert "no_answer must be a whole number of clips" in capsys.readouterr().err
    assert {name: (copy / name).read_bytes() for name in written} == written


def test_internal_section_links_its_totals_file():
    section = internal_part((EXAMPLE / "RESULTS.md").read_text())

    assert f"[`{INTERNAL_RESULTS}`]({INTERNAL_RESULTS})" in section
