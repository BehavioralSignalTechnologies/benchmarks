import re
import json

import pytest

from benchmarks.labels import CREMA_D_INTENDED
from benchmarks.tables import CLASS_NAMES
from benchmarks.datasets import DATASETS, EMOTION_DIR, clips


PROTOCOL = (EMOTION_DIR / "PROTOCOL.md").read_text(encoding="utf-8")

TARGETS = {task: {name: key for key, name in names.items()} for task, names in CLASS_NAMES.items()}


def protocol_table(heading: str) -> list[list[str]]:
    """Returns the rows of the first table under a heading of PROTOCOL.md, without the header."""
    section = PROTOCOL.split(f"### {heading}\n", 1)[1]
    start = next(
        (i for i, line in enumerate(section.splitlines()) if line.startswith("|")),
        None,
    )
    assert start is not None, f"no table under {heading}"
    table = []
    for line in section.splitlines()[start:]:
        if not line.startswith("|"):
            break
        table.append([cell.strip() for cell in line.strip("|").split("|")])
    return table[2:]


def label(cell: str) -> str:
    match = re.fullmatch(r"`([^`]+)`(?: \(.*\))?", cell)
    assert match, f"not a label cell: {cell}"
    return match.group(1)


def mapping(system: str) -> dict:
    return json.loads((EMOTION_DIR / "mappings" / f"{system}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "dataset_id, size",
    [
        ("msp-podcast-1.12-test1", 5000),
        ("iemocap-session5", 2170),
        ("crema-d", 4900),
        ("crema-d-perceived", 4900),
    ],
)
def test_clip_list_is_sorted_and_unique(dataset_id, size):
    names = clips(DATASETS[dataset_id])

    assert len(names) == size
    assert names == sorted(names)
    assert len(set(names)) == size


def test_behavioral_signals_mapping_matches_the_protocol():
    expected: dict[str, dict] = {"emotion": {}, "valence": {}, "arousal": {}}
    for task, cell, target in protocol_table("Labels"):
        expected[task][label(cell)] = TARGETS[task][target]
    actual = mapping("behavioral-signals")

    assert {task: actual[task] for task in expected} == expected
    assert actual["tasks"] == {"emotion": "emotion", "valence": "positivity", "arousal": "strength"}


def test_tables_name_each_class_by_the_api_label_of_the_mapping():
    for task, classes in mapping("behavioral-signals").items():
        if task == "tasks":
            continue
        assert {key: name for name, key in classes.items()} == CLASS_NAMES[task]


def test_the_api_mapping_is_the_only_one():
    assert [path.name for path in (EMOTION_DIR / "mappings").iterdir()] == [
        "behavioral-signals.json"
    ]


def test_crema_d_list_names_the_four_emotions_only():
    pattern = re.compile(r"^\d{4}_[A-Z]{3}_(ANG|HAP|NEU|SAD)_(XX|LO|MD|HI)\.wav$")

    names = clips(DATASETS["crema-d"])

    assert all(pattern.fullmatch(name) for name in names)


def test_crema_d_code_table_matches_the_intended_loader():
    rows = protocol_table("CREMA-D")

    listed = {label(code): target for code, target in rows if target != "not listed"}

    assert listed == CREMA_D_INTENDED
    assert sorted(label(code) for code, _ in rows) == ["ANG", "DIS", "FEA", "HAP", "NEU", "SAD"]
