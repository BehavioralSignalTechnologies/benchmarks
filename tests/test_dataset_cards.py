import re
import json

import pytest

from benchmarks.tables import CLASS_NAMES, INTERNAL_RESULTS
from benchmarks.datasets import (
    DATASETS,
    EMOTION_DIR,
    INTERNAL_TEST_SET,
    INTERNAL_TEST_SET_TITLE,
    clips,
)


HEADINGS = [
    "Size",
    "Source",
    "Get the data",
    "Domain",
    "Languages",
    "Sample rate",
    "Labels",
    "Class balance",
    "References",
]

DESCRIBED = ["Source", "Domain", "Labels"]

# Joined on single spaces, so that a phrase matches across a line break.
PROTOCOL = " ".join((EMOTION_DIR / "PROTOCOL.md").read_text(encoding="utf-8").split())

PROTOCOL_LIST_NAMES = {
    "msp-podcast-1.12-test1": "Test1",
    "iemocap-session5": "IEMOCAP",
    "crema-d": "CREMA-D",
    "crema-d-perceived": "CREMA-D",
}

# The first header cell of the class balance table that holds a dataset's emotion classes.
EMOTION_TABLES = {"crema-d": "Intended emotion", "crema-d-perceived": "Perceived emotion"}

# Each card once, with the datasets it describes.
CARDS = {
    name: [dataset for dataset in DATASETS.values() if dataset.card == name]
    for name in dict.fromkeys(dataset.card for dataset in DATASETS.values())
}

HELD_OUT = "held-out internal benchmark test set"

INTERNAL_SUBSETS = {"Class": 2000, "Valence": 1500, "Arousal": 1500}


def card_path(name):
    return EMOTION_DIR / "datasets" / f"{name}.md"


def card(name):
    return card_path(name).read_text(encoding="utf-8")


def list_size(name):
    return len(clips(CARDS[name][0]))


def sections(text):
    """Returns the lines under each `## ` heading of a card, keyed by heading."""
    found: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:]
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return found


def tables(lines):
    """Returns the tables of a section, each as its header cells and its rows of cells."""
    found: list[tuple[list[str], list[list[str]]]] = []
    previous = ""
    for line in lines:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if not previous.startswith("|"):
                found.append((cells, []))
            elif not set(line) <= set("|-"):
                found[-1][1].append(cells)
        previous = line
    return found


def anchors(text):
    """Returns the GitHub anchors of the headings of a Markdown file."""
    return {
        re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        for heading in re.findall(r"^#+ (.+)$", text, re.MULTILINE)
    }


def bullets(lines):
    """Returns the bullets of a section, each with its continuation lines joined."""
    items: list[str] = []
    for line in lines:
        if line.startswith("- "):
            items.append(line[2:])
        elif line.startswith("  ") and items:
            items[-1] += " " + line.strip()
    return items


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_dataset_title_starts_with_the_card_heading(dataset_id):
    heading = card(DATASETS[dataset_id].card).splitlines()[0]

    assert heading.startswith("# ")
    assert DATASETS[dataset_id].title.startswith(heading[2:])


@pytest.mark.parametrize("name", CARDS)
def test_size_states_the_number_of_listed_clips(name):
    assert f"{list_size(name):,}" in "\n".join(sections(card(name))["Size"])


@pytest.mark.parametrize("name", CARDS)
def test_each_class_balance_table_adds_up_to_the_listed_clips(name):
    size = list_size(name)
    found = tables(sections(card(name))["Class balance"])

    assert found
    for header, rows in found:
        assert header[1:] == ["Clips", "Share"], header[0]
        counts = [int(row[1].replace(",", "")) for row in rows]
        assert sum(counts) == size, header[0]
        for row, count in zip(rows, counts):
            assert row[2] == f"{100 * count / size:.1f}%", row


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_counted_emotion_clips_match_the_protocol(dataset_id):
    found = tables(sections(card(DATASETS[dataset_id].card))["Class balance"])
    first = EMOTION_TABLES.get(dataset_id, "Class")
    _, rows = next(table for table in found if table[0][0] == first)
    emotions = set(CLASS_NAMES["emotion"].values())

    counted = sum(int(row[1].replace(",", "")) for row in rows if row[0] in emotions)

    assert {row[0] for row in rows} >= emotions
    assert f"{counted:,} clips of the {PROTOCOL_LIST_NAMES[dataset_id]} list" in PROTOCOL


@pytest.mark.parametrize("name", CARDS)
def test_card_has_the_headings_in_order(name):
    headings = [line[3:] for line in card(name).splitlines() if line.startswith("## ")]

    assert headings == HEADINGS


@pytest.mark.parametrize("name", CARDS)
def test_card_describes_the_corpus_and_lists_its_paper(name):
    found = sections(card(name))

    for heading in DESCRIBED:
        assert bullets(found[heading]), heading
    assert any(re.match(r"1\. .+", line) for line in found["References"])
    assert "[References](#references)" in card(name)


@pytest.mark.parametrize("name", [*CARDS, INTERNAL_TEST_SET])
def test_relative_links_of_the_card_resolve(name):
    targets = [
        target
        for target in re.findall(r"\]\(([^)]+)\)", card(name))
        if not target.startswith(("http://", "https://", "#"))
    ]

    assert targets
    for target in targets:
        path, _, anchor = target.partition("#")
        file = card_path(name).parent / path
        assert file.exists(), target
        if anchor:
            assert anchor in anchors(file.read_text(encoding="utf-8")), target


def test_internal_card_opens_with_its_title_and_has_the_public_headings_it_can_fill():
    text = card(INTERNAL_TEST_SET)
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]

    assert text.splitlines()[0] == f"# {INTERNAL_TEST_SET_TITLE}"
    assert headings == [name for name in HEADINGS if name not in ("Get the data", "References")]


def test_internal_card_states_its_size():
    size = "\n".join(sections(card(INTERNAL_TEST_SET))["Size"])

    assert "3,785 clips" in size
    assert "6.68 hours" in size


def test_internal_card_states_how_the_clips_were_picked():
    balance = " ".join(" ".join(sections(card(INTERNAL_TEST_SET))["Class balance"]).split())

    assert "500 clips for each class" in balance
    assert "picked separately" in balance
    assert "at least 0.6" in balance
    assert "round-robin across the kinds of material" in balance


def test_each_internal_class_balance_table_adds_up_to_its_task_subset():
    found = tables(sections(card(INTERNAL_TEST_SET))["Class balance"])
    published = json.loads((EMOTION_DIR / INTERNAL_RESULTS).read_text(encoding="utf-8"))["clips"]

    assert [header for header, _ in found] == [
        [name, "Clips", "Share"] for name in INTERNAL_SUBSETS
    ]
    for (header, rows), size, task in zip(found, INTERNAL_SUBSETS.values(), CLASS_NAMES):
        counts = [int(row[1].replace(",", "")) for row in rows]
        assert sum(counts) == size, header[0]
        assert sum(counts) == published[task], header[0]
        for row, count in zip(rows, counts):
            assert row[2] == f"{100 * count / size:.1f}%", row


def test_internal_class_balance_uses_the_api_classes():
    found = tables(sections(card(INTERNAL_TEST_SET))["Class balance"])

    names = [[row[0] for row in rows] for _, rows in found]

    assert names == [list(CLASS_NAMES[task].values()) for task in ("emotion", "valence", "arousal")]


def test_internal_domain_names_eight_kinds_without_a_count():
    lines = sections(card(INTERNAL_TEST_SET))["Domain"]

    assert len(bullets(lines)) == 8
    assert "telephone calls" in bullets(lines)
    assert not re.search(r"\d", "\n".join(lines))


def test_internal_card_and_protocol_section_call_the_set_held_out():
    opening = card(INTERNAL_TEST_SET).split("\n## ", 1)[0]
    protocol = PROTOCOL.split("### Internal test set ", 1)[1].split(" ## ", 1)[0]

    assert HELD_OUT in " ".join(opening.split())
    assert HELD_OUT in protocol
