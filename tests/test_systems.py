import json

import pytest

from benchmarks.systems import Answer, averaged_probabilities, read_behavioral_signals
from benchmarks.datasets import EMOTION_DIR


MAPPING = json.loads((EMOTION_DIR / "mappings" / "behavioral-signals.json").read_text())


def entry(task, start, end, posteriors):
    return {
        "task": task,
        "startTime": str(start),
        "endTime": str(end),
        "prediction": [{"label": k, "posterior": str(v)} for k, v in posteriors.items()],
    }


def test_ours_weights_utterances_by_length():
    # 1 s says angry, 3 s says sad: the unweighted mean would pick angry (0.475 against 0.425).
    response = {
        "results": [
            entry("emotion", 0, 1, {"angry": 0.9, "happy": 0.0, "neutral": 0.1, "sad": 0.0}),
            entry("emotion", 1, 4, {"angry": 0.05, "happy": 0.1, "neutral": 0.0, "sad": 0.85}),
            entry("positivity", 0, 1, {"negative": 0.6, "neutral": 0.3, "positive": 0.1}),
            entry("positivity", 1, 4, {"negative": 0.2, "neutral": 0.2, "positive": 0.6}),
            entry("strength", 0, 4, {"weak": 0.1, "neutral": 0.7, "strong": 0.2}),
            entry("asr", 0, 4, {"hello": 1.0}),
        ]
    }

    answer = read_behavioral_signals(response, MAPPING)

    # positive: (0.1 * 1 + 0.6 * 3) / 4 = 0.475, negative: (0.6 * 1 + 0.2 * 3) / 4 = 0.3
    assert answer.emotion == "sad"
    assert answer.valence == "high"
    assert answer.valence_number == pytest.approx(0.175)
    assert answer.arousal == "middle"
    assert answer.arousal_number == pytest.approx(0.1)


def test_ours_without_emotion_entry_has_no_emotion_answer():
    response = {"results": [entry("strength", 0, 2, {"weak": 0.7, "neutral": 0.2, "strong": 0.1})]}

    answer = read_behavioral_signals(response, MAPPING)

    assert answer.emotion is None
    assert answer.valence is None and answer.valence_number is None
    assert answer.arousal == "low"


def test_averaged_probabilities_of_a_missing_task_is_empty():
    assert averaged_probabilities({"results": []}, "emotion") == {}


def test_no_json_gives_no_answer():
    assert read_behavioral_signals(None, MAPPING) == Answer()


def test_unlisted_label_counts_as_outside_the_four():
    response = {
        "results": [entry("emotion", 0, 2, {"surprised": 0.5, "happy": 0.3, "neutral": 0.2})]
    }

    assert read_behavioral_signals(response, MAPPING).emotion == "outside"


def test_tie_goes_to_the_label_first_in_alphabetical_order():
    response = {"results": [entry("emotion", 0, 2, {"sad": 0.4, "happy": 0.4, "neutral": 0.2})]}

    assert read_behavioral_signals(response, MAPPING).emotion == "happy"
