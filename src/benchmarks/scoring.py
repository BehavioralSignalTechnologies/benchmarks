"""The metrics of PROTOCOL.md."""

from benchmarks.labels import Key
from benchmarks.systems import NO_ANSWER, Answer
from benchmarks.datasets import Dataset


EMOTIONS = ["angry", "happy", "neutral", "sad"]
GROUPS = ["low", "middle", "high"]

CLASSIFICATION_METRICS = ("accuracy", "mean_recall", "macro_f1")
VALENCE_AROUSAL_METRICS = ("ccc", *CLASSIFICATION_METRICS)

# Keys of a published block that are counts or labels, not metrics.
COUNTS = ("no_answer", "outside_four", "label")


def _round(value: float) -> float:
    return round(value, 6)


def classification(gold: list[str], answers: list[str | None], classes: list[str]) -> dict:
    """Scores answers against the answer key.

    An answer that is `None` or not one of `classes` is a miss for its own class and adds to no
    class's answer count.

    Args:
        gold: The class of each clip in the answer key.
        answers: The answer of each clip, in the same order.
        classes: The classes of the task.

    Returns:
        `n`, `accuracy`, `mean_recall`, `macro_f1`, `recall` and `f1` per class, and `confusion`,
        the count of each answer per key class, where `outside` and `no_answer` are answers too.
    """
    n = len(gold)
    hits = dict.fromkeys(classes, 0)
    in_key = dict.fromkeys(classes, 0)
    answered = dict.fromkeys(classes, 0)
    columns = [*classes, "outside", "no_answer"]
    confusion = {k: dict.fromkeys(columns, 0) for k in classes}
    for k, a in zip(gold, answers):
        in_key[k] += 1
        if a is None:
            confusion[k]["no_answer"] += 1
            continue
        if a not in answered:
            confusion[k]["outside"] += 1
            continue
        confusion[k][a] += 1
        answered[a] += 1
        hits[k] += a == k
    recall = {k: hits[k] / in_key[k] if in_key[k] else 0.0 for k in classes}
    precision = {k: hits[k] / answered[k] if answered[k] else 0.0 for k in classes}
    f1 = {
        k: 2 * precision[k] * recall[k] / (precision[k] + recall[k])
        if precision[k] + recall[k]
        else 0.0
        for k in classes
    }
    return {
        "n": n,
        "accuracy": _round(sum(hits.values()) / n) if n else 0.0,
        "mean_recall": _round(sum(recall.values()) / len(classes)),
        "macro_f1": _round(sum(f1.values()) / len(classes)),
        "recall": {k: _round(v) for k, v in recall.items()},
        "f1": {k: _round(v) for k, v in f1.items()},
        "confusion": confusion,
    }


def published(block: dict, metrics: tuple[str, ...]) -> dict:
    """Keeps the given metrics of a block and its counts, the part that scores.json publishes."""
    return {k: v for k, v in block.items() if k in metrics or k in COUNTS}


def ccc(x: list[float], v: list[float]) -> float:
    """Concordance correlation coefficient, with means, variances and covariance divided by N."""
    n = len(x)
    mean_x = sum(x) / n
    mean_v = sum(v) / n
    var_x = sum((a - mean_x) ** 2 for a in x) / n
    var_v = sum((b - mean_v) ** 2 for b in v) / n
    cov = sum((a - mean_x) * (b - mean_v) for a, b in zip(x, v)) / n
    denominator = var_x + var_v + (mean_x - mean_v) ** 2
    return 2 * cov / denominator if denominator else 0.0


def rescale(rating: float, scale: int) -> float:
    """Moves a rating on a 1 to `scale` scale linearly onto -1 to 1."""
    return 2 * (rating - 1) / (scale - 1) - 1


def score_system(keys: dict[str, Key], answers: dict[str, Answer], dataset: Dataset) -> dict:
    """Scores the API on one dataset.

    Args:
        keys: The answer key per clip.
        answers: The API's answer per clip. A clip missing here has no answer.
        dataset: The dataset, which gives its tasks and the rating scale.

    Returns:
        One block per task of the dataset with its published metrics and `no_answer`, plus
        `outside_four` for emotion.
    """
    names = sorted(keys)
    result = {}
    if "emotion" in dataset.tasks:
        counted = [name for name in names if keys[name].emotion is not None]
        given = [answers.get(name, NO_ANSWER).emotion for name in counted]
        block = classification([keys[name].emotion for name in counted], given, EMOTIONS)
        block["no_answer"] = sum(a is None for a in given)
        block["outside_four"] = sum(a is not None and a not in EMOTIONS for a in given)
        result["emotion"] = published(block, CLASSIFICATION_METRICS)
    for task in ("valence", "arousal"):
        if task not in dataset.tasks:
            continue
        given = [getattr(answers.get(name, NO_ANSWER), task) for name in names]
        block = classification([getattr(keys[name], task) for name in names], given, GROUPS)
        block["no_answer"] = sum(a is None for a in given)
        x = [rescale(getattr(keys[name], f"{task}_rating"), dataset.scale) for name in names]
        v = [getattr(answers.get(name, NO_ANSWER), f"{task}_number") or 0.0 for name in names]
        block["ccc"] = _round(ccc(x, v))
        result[task] = published(block, VALENCE_AROUSAL_METRICS)
    return result
