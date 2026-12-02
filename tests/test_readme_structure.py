import re

import pytest
from test_dataset_cards import CARDS, tables, bullets, sections

from benchmarks.cli import CORPUS_OPTIONS
from benchmarks.datasets import ROOT, DATASETS, EMOTION_DIR, INTERNAL_TEST_SET, clips


README = EMOTION_DIR / "README.md"

HEADER = ["Test set", "Clips", "Minutes of audio", "Scored on", "Option of `reproduce`"]

CARD_LINK = re.compile(r"\[([^\]]+)\]\(datasets/([^)]+)\.md\)")


def option(dataset_id):
    return "--" + CORPUS_OPTIONS[dataset_id].replace("_", "-")


def sets_table():
    found = tables(sections(README.read_text(encoding="utf-8"))["Test sets"])
    assert len(found) == 1
    return found[0]


def commands(text):
    """Returns the commands of the fenced blocks of a Markdown file, continuation lines joined."""
    found = []
    for block in re.findall(r"^```\w*\n(.*?)^```", text, re.MULTILINE | re.DOTALL):
        found += block.replace("\\\n", " ").splitlines()
    return found


def test_test_sets_is_one_table_with_the_header():
    header, _ = sets_table()

    assert header == HEADER


def test_test_sets_has_one_row_per_card_in_order():
    _, rows = sets_table()

    links = [CARD_LINK.fullmatch(row[0]) for row in rows]

    assert all(links), rows
    assert [link.group(2) for link in links] == [*CARDS, INTERNAL_TEST_SET]
    for link in links:
        card = EMOTION_DIR / "datasets" / f"{link.group(2)}.md"
        assert card.read_text(encoding="utf-8").splitlines()[0] == f"# {link.group(1)}"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_row_gives_the_listed_clips_and_the_option(dataset_id):
    _, rows = sets_table()

    row = next(row for row in rows if f"(datasets/{DATASETS[dataset_id].card}.md)" in row[0])

    assert row[1] == f"{len(clips(DATASETS[dataset_id])):,}"
    assert row[4] == f"`{option(dataset_id)}`"


@pytest.mark.parametrize(
    "path", [ROOT / "README.md", README], ids=["README.md", "emotion/README.md"]
)
def test_reproduce_commands_name_every_corpus_option(path):
    options = {option(dataset_id) for dataset_id in DATASETS}

    found = [
        command
        for command in commands(path.read_text(encoding="utf-8"))
        if " reproduce " in f"{command} " and set(command.split()) & options
    ]

    assert found
    for command in found:
        assert options <= set(command.split()), command


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_card_tells_how_to_get_the_data(dataset_id):
    text = (EMOTION_DIR / "datasets" / f"{DATASETS[dataset_id].card}.md").read_text(
        encoding="utf-8"
    )

    found = bullets(sections(text)["Get the data"])

    assert len(found) == 4
    assert f"`{option(dataset_id)}`" in found[2]


def test_internal_row_offers_no_reproduce_option():
    _, rows = sets_table()

    row = next(row for row in rows if f"(datasets/{INTERNAL_TEST_SET}.md)" in row[0])

    assert row[1] == "3,785"
    assert row[4] == "none"


def corpus_check_section():
    return sections(README.read_text(encoding="utf-8"))["Check your corpus copies"]


def test_corpus_check_section_sits_after_the_test_sets():
    headings = list(sections(README.read_text(encoding="utf-8")))

    position = headings.index("Check your corpus copies")

    assert headings[position - 1 : position + 2] == [
        "Test sets",
        "Check your corpus copies",
        "Reproduce the tables",
    ]
    found = commands("\n".join(corpus_check_section()) + "\n")
    assert len(found) == 1
    assert " check-corpus " in found[0]


def test_corpus_check_section_says_what_a_match_does_not_tell():
    lines = corpus_check_section()

    assert "### What a match tells you" in lines
    position = lines.index("### What a match does not tell you")
    assert "samples" in "\n".join(lines[position:])


@pytest.mark.parametrize(
    "path", [ROOT / "README.md", README], ids=["README.md", "emotion/README.md"]
)
def test_run_api_output_folders_are_ignored(path):
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

    found = [
        command.split()[command.split().index("--out") + 1]
        for command in commands(path.read_text(encoding="utf-8"))
        if " run-api " in command and "--out" in command.split()
    ]

    assert found
    for folder in found:
        assert f"{folder.split('/')[0]}/" in ignored, folder
