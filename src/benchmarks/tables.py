"""The result page, rendered from scores.json, sources.json and the internal totals."""

import json
from pathlib import Path

from benchmarks.scoring import EMOTIONS, CLASSIFICATION_METRICS, VALENCE_AROUSAL_METRICS
from benchmarks.sources import result_name
from benchmarks.datasets import DATASETS, INTERNAL_TEST_SET, INTERNAL_TEST_SET_TITLE


TITLE = "# Emotion, valence and arousal results\n"

# The page links a document only when it sits next to the page, so the example page has no dead links.
DOCUMENT_SENTENCES = {
    "README.md": "Every number on this page can be recomputed from the published answers of the API with the steps "
    "in the\n[README](README.md).",
    "PROTOCOL.md": "The clips, the answer key and the metrics are defined in [PROTOCOL.md](PROTOCOL.md).",
}

INTERNAL_README_SENTENCE = (
    "Every number on this page except those of the internal test set can be recomputed from the published answers of\n"
    "the API with the steps in the [README](README.md)."
)

GENERATED = """This page is generated from [`results/scores.json`](results/scores.json) by `benchmark render`. Do not edit it by
hand.
"""

NO_RESULTS = "No results are published yet.\n"
HEADLINE_NO_RESULTS = "Results will be published soon.\n"

INTERNAL_RESULTS = f"results/{INTERNAL_TEST_SET}.json"
INTERNAL_CARD = f"datasets/{INTERNAL_TEST_SET}.md"
INTERNAL_METRICS = CLASSIFICATION_METRICS
INTERNAL_SENTENCE = "The benchmark reports the scores of its rows but does not reproduce them."
INTERNAL_SCORING = "Its labels carry no rating, so its valence and arousal are scored as classes and its CCC cells are empty."

# The repository README carries a short table per benchmark between these markers.
HEADLINE_START = "<!-- {name} headline: written by benchmark render, do not edit -->"
HEADLINE_END = "<!-- end of {name} headline -->"

TASK_TITLES = {"emotion": "Emotion", "valence": "Valence", "arousal": "Arousal"}

# The API's label of each class; scores.json stores the valence and arousal classes as GROUPS.
CLASS_NAMES = {
    "emotion": {k: k for k in EMOTIONS},
    "valence": {"low": "negative", "middle": "neutral", "high": "positive"},
    "arousal": {"low": "weak", "middle": "neutral", "high": "strong"},
}


def percent(value: float) -> str:
    return f"{100 * value:.1f}"


METRIC_TITLES = {
    "ccc": "CCC",
    "accuracy": "Accuracy",
    "mean_recall": "UAR",
    "macro_f1": "Macro F1",
}


def metrics(task: str) -> tuple[str, ...]:
    return CLASSIFICATION_METRICS if task == "emotion" else VALENCE_AROUSAL_METRICS


def metric_cells(names: tuple[str, ...], block: dict) -> list[str]:
    """Formats the metrics of a block; a metric the block lacks gets an empty cell."""
    return [
        "" if name not in block else f"{block[name]:.3f}" if name == "ccc" else percent(block[name])
        for name in names
    ]


def row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


Row = tuple[str, dict, dict, int, tuple[str, ...]]


def run_key(entry: dict) -> tuple[str, str, str]:
    return (entry["name"], entry.get("model_version", ""), entry.get("run_date", ""))


def table(rows: list[Row], several: bool) -> str:
    """Renders one task's table.

    Args:
        rows: Per row the test set's title, the run's entry, the scores, the clip count and the
            metrics of that test set.
        several: Whether the page holds more than one run, which adds the run's columns.

    Returns:
        The Markdown table, with a column per metric that any row uses and the rows from the highest
        macro F1 down.
    """
    names = tuple(name for name in METRIC_TITLES if any(name in used for *_, used in rows))
    rows = sorted(rows, key=lambda r: -r[2]["macro_f1"])
    runs = ["System", "Model version", "Run date"] if several else []
    header = ["Test set", *runs, "Clips", *(METRIC_TITLES[name] for name in names)]
    lines = [row(header), row(["---"] * len(header))]
    for title, entry, scored, clips, used in rows:
        cells = list(run_key(entry)) if several else []
        shown = {name: scored[name] for name in used if name in scored}
        lines.append(row([title, *cells, str(clips), *metric_cells(names, shown)]))
    return "\n".join(lines) + "\n"


def task_rows(task: str, scores: dict, entries: list[dict], internal: dict | None) -> list[Row]:
    """Collects the rows of one task: the public test sets in the order of DATASETS, then the internal set.

    Args:
        task: `emotion`, `valence` or `arousal`.
        scores: The content of `scores.json`.
        entries: The sources entries whose runs the table shows.
        internal: The internal totals, or `None`.

    Returns:
        One row per scored test set and run.
    """
    datasets = scores.get("datasets", {})
    rows: list[Row] = []
    for dataset_id, dataset in DATASETS.items():
        block = datasets.get(dataset_id)
        if block is None or task not in dataset.tasks:
            continue
        clips = block["emotion_clips"] if task == "emotion" else block["clips"]
        for entry in entries:
            scored = block["systems"].get(result_name(entry), {}).get(task)
            if scored is not None:
                rows.append((dataset.title, entry, scored, clips, metrics(task)))
    if internal is not None:
        for entry in internal["systems"]:
            scored = entry["scores"].get(task)
            if scored is not None:
                rows.append(
                    (
                        INTERNAL_TEST_SET_TITLE,
                        entry,
                        scored,
                        internal["clips"][task],
                        INTERNAL_METRICS,
                    )
                )
    return rows


def runs_sentence(rows: list[Row]) -> str:
    runs = sorted({run_key(entry) for _, entry, *_ in rows})
    if len(runs) > 1:
        return "Each row names the run it comes from.\n"
    name, version, date = runs[0]
    return f"The scores come from the {name}, model version {version}, run on {date}.\n"


def page_header(benchmark_dir: Path, internal: bool = False) -> list[str]:
    sentences = {
        **DOCUMENT_SENTENCES,
        **({"README.md": INTERNAL_README_SENTENCE} if internal else {}),
    }
    documents = [
        sentence for name, sentence in sentences.items() if (benchmark_dir / name).exists()
    ]
    return [TITLE, *([" ".join(documents) + "\n"] if documents else []), GENERATED]


class InvalidTotals(Exception):
    pass


def is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def is_fraction(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1


def check_internal(totals: object, path: Path) -> None:
    """Checks the content of the totals file before any of it reaches the page.

    Args:
        totals: The parsed content of the totals file.
        path: The totals file, named in the error.

    Raises:
        InvalidTotals: When the file has no `systems` list, lacks a positive clip count of a task,
            or an entry lacks a field, a metric between 0 and 1 or a count of clips, or counts more
            clips than its task has.
    """
    if not isinstance(totals, dict) or not isinstance(totals.get("systems"), list):
        raise InvalidTotals(f"{path} has no systems list")
    clips = totals.get("clips")
    if not isinstance(clips, dict) or not all(
        is_count(clips.get(task)) and clips[task] > 0 for task in TASK_TITLES
    ):
        raise InvalidTotals(
            f"{path}: clips must give a positive count for {', '.join(TASK_TITLES)}"
        )
    for index, entry in enumerate(totals["systems"]):
        where = f"systems[{index}]"
        if not isinstance(entry, dict):
            raise InvalidTotals(f"{path}: {where} is not an object")
        for field in ("name", "model_version", "run_date"):
            if not isinstance(entry.get(field), str) or not entry[field]:
                raise InvalidTotals(f"{path}: {where} has no {field}")
        scores = entry.get("scores")
        if not isinstance(scores, dict) or not scores:
            raise InvalidTotals(f"{path}: {where} has no scores")
        for task, block in scores.items():
            if task not in TASK_TITLES:
                raise InvalidTotals(f"{path}: {where}.scores has an unknown task: {task}")
            if not isinstance(block, dict):
                raise InvalidTotals(f"{path}: {where}.scores.{task} is not an object")
            for name in INTERNAL_METRICS:
                if not is_fraction(block.get(name)):
                    raise InvalidTotals(
                        f"{path}: {where}.scores.{task}.{name} must be a number between 0 and 1"
                    )
            counts = ("no_answer", "outside_four") if task == "emotion" else ("no_answer",)
            for name in counts:
                if not is_count(block.get(name)):
                    raise InvalidTotals(
                        f"{path}: {where}.scores.{task}.{name} must be a whole number of clips"
                    )
                if block[name] > clips[task]:
                    raise InvalidTotals(
                        f"{path}: {where}.scores.{task}.{name} is more than the {clips[task]} "
                        f"clips of {task}"
                    )


def load_internal(benchmark_dir: Path) -> dict | None:
    """Reads and checks the totals of the internal test set.

    Args:
        benchmark_dir: The benchmark folder that holds `results/`.

    Returns:
        The content of the totals file, or `None` when the file is missing or lists no system.

    Raises:
        InvalidTotals: When the file is not valid JSON or fails `check_internal`.
    """
    path = benchmark_dir / INTERNAL_RESULTS
    if not path.exists():
        return None
    try:
        totals = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise InvalidTotals(f"{path} is not valid JSON: {error}") from error
    check_internal(totals, path)
    return totals if totals["systems"] else None


def internal_section(totals: dict, benchmark_dir: Path) -> str:
    """Renders the note on the internal test set that follows the tables.

    Args:
        totals: The content of the totals file, with at least one system.
        benchmark_dir: The benchmark folder that holds `RESULTS.md`.

    Returns:
        The Markdown section: its heading and text.
    """
    chance = (
        "Every class of a task holds the same number of clips, so always giving one class scores\n"
        f"an accuracy of {percent(1 / len(CLASS_NAMES['emotion']))} on emotion and "
        f"{percent(1 / len(CLASS_NAMES['valence']))} on valence and arousal."
    )
    source = f"Its rows are generated from [`{INTERNAL_RESULTS}`]({INTERNAL_RESULTS})."
    lines = [f"## {INTERNAL_TEST_SET_TITLE}\n", INTERNAL_SENTENCE, source, INTERNAL_SCORING, chance]
    if (benchmark_dir / INTERNAL_CARD).exists():
        lines.append(f"The [dataset card]({INTERNAL_CARD}) describes the set.")
    return "\n".join(lines) + "\n"


def render(scores: dict, sources: dict, benchmark_dir: Path) -> str:
    """Renders the result page: one table per task, then the note on the internal test set.

    Args:
        scores: The content of `scores.json`.
        sources: The content of `sources.json`.
        benchmark_dir: The benchmark folder that holds `RESULTS.md` and `results/`.

    Returns:
        The Markdown text of `RESULTS.md`.

    Raises:
        InvalidTotals: When the totals file of the internal test set is invalid.
    """
    internal = load_internal(benchmark_dir)
    if not sources["systems"] or not scores.get("datasets"):
        internal = None
    parts = page_header(benchmark_dir, internal is not None)
    tables = {task: task_rows(task, scores, sources["systems"], internal) for task in TASK_TITLES}
    every_row = [r for rows in tables.values() for r in rows]
    if not every_row:
        return "\n".join([*parts, NO_RESULTS])
    several = len({run_key(entry) for _, entry, *_ in every_row}) > 1
    parts.append(runs_sentence(every_row))
    for task, title in TASK_TITLES.items():
        if tables[task]:
            parts.append(f"## {title}\n\n{table(tables[task], several)}")
    if internal is not None:
        parts.append(internal_section(internal, benchmark_dir))
    return "\n".join(parts)


def headline(scores: dict, sources: dict, internal: dict | None = None) -> str:
    """Renders the emotion table of the latest published run, the same table the result page shows.

    Args:
        scores: The content of `scores.json`.
        sources: The content of `sources.json`.
        internal: The internal totals, whose entries of the same model version add a row.

    Returns:
        The Markdown lead and table, or the sentence that results will be published when the latest
        run has no emotion score.
    """
    if not sources["systems"] or not scores.get("datasets"):
        return HEADLINE_NO_RESULTS
    entry = max(sources["systems"], key=lambda entry: entry["run_date"])
    same = None
    if internal is not None:
        kept = [e for e in internal["systems"] if e["model_version"] == entry["model_version"]]
        same = {**internal, "systems": kept} if kept else None
    rows = task_rows("emotion", scores, [entry], same)
    if not any(title != INTERNAL_TEST_SET_TITLE for title, *_ in rows):
        return HEADLINE_NO_RESULTS
    lead = (
        f"The latest published run of the API, model version {entry['model_version']}, gets these "
        "emotion scores, in percent.\nClips is the number of clips of each test set that count for "
        "emotion.\n"
    )
    several = len({run_key(e) for _, e, *_ in rows}) > 1
    return lead + "\n" + table(rows, several)


def with_headline(readme: str, name: str, block: str) -> str | None:
    """Puts a headline block between the markers of one benchmark in the repository README.

    Args:
        readme: The text of the README.
        name: The name of the benchmark folder, such as `emotion`.
        block: The output of `headline`.

    Returns:
        The new README text, or `None` when the README has no markers for the benchmark.
    """
    start = HEADLINE_START.format(name=name)
    end = HEADLINE_END.format(name=name)
    if start not in readme or end not in readme:
        return None
    before, rest = readme.split(start, 1)
    after = rest.split(end, 1)[1]
    return f"{before}{start}\n\n{block}\n{end}{after}"
