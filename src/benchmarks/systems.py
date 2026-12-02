"""One answer per clip and task from the API's result, by the rules of PROTOCOL.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    emotion: str | None = None
    valence: str | None = None
    arousal: str | None = None
    valence_number: float | None = None
    arousal_number: float | None = None


NO_ANSWER = Answer()


def top_label(scores: dict[str, float]) -> str:
    """Returns the label with the highest score, and on a tie the one first in alphabetical order."""
    return min(scores, key=lambda label: (-scores[label], label))


def target(table: dict, label: str) -> str:
    """Maps an API label through one column of the mapping file.

    A label missing from the table counts as outside the four.
    """
    return table.get(label, "outside")


def averaged_probabilities(response: dict, task: str) -> dict[str, float]:
    """Averages the probabilities of one API task over the clip's utterances, weighted by length.

    Args:
        response: One clip's API result, with a `results` list.
        task: The API task, such as `emotion` or `positivity`.

    Returns:
        The averaged probability of each label, or `{}` when the result has no entry for the task.
    """
    totals: dict[str, float] = {}
    length = 0.0
    for entry in response.get("results") or []:
        if entry.get("task") != task:
            continue
        weight = float(entry["endTime"]) - float(entry["startTime"])
        length += weight
        for prediction in entry.get("prediction") or []:
            label = prediction["label"]
            totals[label] = totals.get(label, 0.0) + weight * float(prediction["posterior"])
    if length <= 0:
        return {}
    return {label: total / length for label, total in totals.items()}


def read_behavioral_signals(response: dict | None, mapping: dict) -> Answer:
    """Reads one clip's answer from a Behavioral Signals API result."""
    if response is None:
        return NO_ANSWER
    labels: dict[str, str | None] = {}
    numbers: dict[str, float | None] = {}
    for task in ("emotion", "valence", "arousal"):
        probabilities = averaged_probabilities(response, mapping["tasks"][task])
        if not probabilities:
            labels[task], numbers[task] = None, None
            continue
        labels[task] = target(mapping[task], top_label(probabilities))
        if task != "emotion":
            by_group = {group: label for label, group in mapping[task].items()}
            numbers[task] = probabilities.get(by_group["high"], 0.0) - probabilities.get(
                by_group["low"], 0.0
            )
    return Answer(
        emotion=labels["emotion"],
        valence=labels["valence"],
        arousal=labels["arousal"],
        valence_number=numbers["valence"],
        arousal_number=numbers["arousal"],
    )
