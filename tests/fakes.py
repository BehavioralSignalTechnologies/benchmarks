import json
import wave
import threading
from types import SimpleNamespace
from pathlib import Path


class ApiError(Exception):
    """Has the `status_code` of the SDK's `BehavioralSignalsError`."""

    def __init__(self, message, status_code):
        super().__init__(message)
        self.status_code = status_code


class FakeBehavioral:
    """Stands in for the SDK's behavioral client: `answer(clip name)` gives the result of a clip.

    The first `failures` uploads raise, and each wait raises the next of `wait_errors` until none is left.
    """

    def __init__(self, answer, failures=0, upload_error=None, wait_errors=()):
        self.answer = answer
        self.failures = failures
        self.upload_error = upload_error or RuntimeError("Process did not complete")
        self.wait_errors = list(wait_errors)
        self.uploads: list[str] = []
        self.skip_diarization: list[bool] = []
        self.waits: list[int] = []
        self.pending: dict[int, str] = {}
        self.lock = threading.Lock()

    def upload_audio(self, file_path, skip_diarization=False):
        with self.lock:
            self.uploads.append(Path(file_path).name)
            self.skip_diarization.append(skip_diarization)
            if self.failures:
                self.failures -= 1
                raise self.upload_error
            pid = len(self.uploads)
            self.pending[pid] = Path(file_path).name
            return SimpleNamespace(pid=pid)

    def wait_for_result(self, pid, timeout=None):
        with self.lock:
            self.waits.append(pid)
            if self.wait_errors:
                raise self.wait_errors.pop(0)
            name = self.pending.pop(pid)
        return self.answer(name)


class FakeClient:
    def __init__(self, answer, **errors):
        self.behavioral = FakeBehavioral(answer, **errors)


def write_wav(path: Path, seconds: float = 1.0, rate: int = 16000, channels: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(channels)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(b"\0\0" * channels * int(seconds * rate))


def entry(task, start, end, posteriors):
    return {
        "id": "0",
        "startTime": f"{start:.3f}",
        "endTime": f"{end:.3f}",
        "task": task,
        "prediction": [{"label": k, "posterior": str(v)} for k, v in posteriors.items()],
        "finalLabel": max(posteriors, key=posteriors.get),
        "level": "utterance",
    }


def answer(model_version="a", positive=0.6, happy=0.7):
    return {
        "modelVersion": model_version,
        "results": [
            entry(
                "emotion",
                0,
                2,
                {"happy": happy, "sad": 0.9 - happy, "angry": 0.05, "neutral": 0.05},
            ),
            entry(
                "positivity",
                0,
                2,
                {"positive": positive, "neutral": 0.3, "negative": 0.7 - positive},
            ),
            entry("strength", 0, 2, {"strong": 0.2, "neutral": 0.5, "weak": 0.3}),
        ],
    }


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")
