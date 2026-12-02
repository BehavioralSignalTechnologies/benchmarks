import json

import pytest
from fakes import FakeClient, answer, write_wav, write_json

from benchmarks.cli import main
from benchmarks.sample_check import pick, compare


DATASET = "iemocap-session5"
NAMES = [f"Ses05F_example02_F{i:03d}.wav" for i in range(10)]


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """Ten one-second clips, a benchmark folder listing them, and published answers of version a."""
    audio = tmp_path / "audio"
    for name in NAMES:
        write_wav(audio / name)
    root = tmp_path / "benchmark"
    (root / "clips").mkdir(parents=True)
    (root / "clips" / f"{DATASET}.txt").write_text("\n".join(NAMES) + "\n")
    write_json(
        root / "results" / "sources.json",
        {
            "systems": [
                {
                    "system": "behavioral-signals",
                    "name": "Behavioral Signals API",
                    "model_version": "a",
                    "run_date": "2026-01-01",
                    "url": "https://example.invalid/behavioral-signals-a.tar.gz",
                    "sha256": "0" * 64,
                }
            ]
        },
    )
    published = tmp_path / "published"
    for name in NAMES:
        write_json(published / "behavioral-signals-a" / DATASET / f"{name[:-4]}.json", answer())
    monkeypatch.setattr("benchmarks.cli.CACHE_DIR", tmp_path / "cache")
    return audio, root, published


def sample_check(setup, monkeypatch, client, *extra):
    audio, root, published = setup
    monkeypatch.setattr("benchmarks.api_run.make_client", lambda: client)
    return main(
        [
            "--benchmark-dir",
            str(root),
            "sample-check",
            "--audio",
            str(audio),
            "--dataset",
            DATASET,
            "--minutes",
            "0.05",
            "--seed",
            "7",
            "--results-dir",
            str(published),
            *extra,
        ]
    )


def test_pick_fits_the_minutes_and_follows_the_seed(tmp_path):
    for name in NAMES:
        write_wav(tmp_path / name)

    picked = pick(NAMES, tmp_path, 0.05, seed=1)

    assert len(picked) == 3
    assert pick(NAMES, tmp_path, 0.05, seed=1) == picked
    assert pick(NAMES, tmp_path, 0.05, seed=2) != picked


def test_pick_passes_over_missing_clips_and_rejects_non_wav(tmp_path):
    for name in NAMES[:4]:
        write_wav(tmp_path / name)

    assert sorted(pick(NAMES, tmp_path, 10, seed=1)) == NAMES[:4]

    (tmp_path / NAMES[5]).write_text("not audio")
    with pytest.raises(ValueError, match="cannot read the duration of"):
        pick(NAMES, tmp_path, 10, seed=1)


def test_compare_allows_the_tolerance():
    assert compare("c", answer(), answer(), 0.01) == []
    assert compare("c", answer(), answer(positive=0.605), 0.01) == []
    assert compare("c", answer(), answer(positive=0.61), 0.01) == []


def test_compare_allows_a_near_tie_to_flip_within_the_tolerance():
    assert compare("c", answer(happy=0.452), answer(happy=0.446), 0.01) == []


def test_compare_names_the_differing_task():
    moved = compare("c", answer(), answer(positive=0.62), 0.01)
    flipped = compare("c", answer(), answer(happy=0.3), 0.01)

    assert moved == ["c: positivity: published positive 0.6000, API positive 0.6200"]
    assert flipped == ["c: emotion: published sad 0.2000, API sad 0.6000"]


def test_compare_without_published_answer():
    assert compare("c", None, answer(), 0.01) == ["c: no published answer"]


def test_matching_answers_pass(setup, monkeypatch, capsys):
    client = FakeClient(lambda name: answer())

    assert sample_check(setup, monkeypatch, client) == 0

    out = capsys.readouterr().out
    assert out.startswith("seed: 7\n")
    assert "3 of 3 clips match the published results" in out
    assert len(client.behavioral.uploads) == 3
    assert client.behavioral.skip_diarization == [True] * 3


def test_unanswered_clip_fails_although_the_others_match(setup, monkeypatch, capsys):
    client = FakeClient(lambda name: answer(), failures=3)

    assert sample_check(setup, monkeypatch, client) == 1

    out = capsys.readouterr().out
    assert "1 clips got no answer from the API and were not compared" in out
    assert "2 of 2 clips match the published results" in out


def test_one_changed_answer_fails(setup, monkeypatch, capsys):
    changed = {}

    def respond(name):
        if not changed:
            changed[name] = True
            return answer(positive=0.65)
        return answer()

    assert sample_check(setup, monkeypatch, FakeClient(respond)) == 1

    out = capsys.readouterr().out
    clip = next(iter(changed))[:-4]
    assert f"{clip}: positivity: published positive 0.6000, API positive 0.6500" in out
    assert "1 of 3 clips differ from the published results" in out


def test_new_model_version_is_named_first(setup, monkeypatch, capsys):
    assert sample_check(setup, monkeypatch, FakeClient(lambda name: answer("b"))) == 0

    out = capsys.readouterr().out
    line = "the API now runs model version b; the published results are from a"
    assert line in out
    assert out.index(line) < out.index("3 of 3 clips match")


def test_without_published_entry_nothing_is_sent(setup, monkeypatch, capsys):
    _, root, _ = setup
    path = root / "results" / "sources.json"
    path.write_text(json.dumps({"systems": []}))
    client = FakeClient(lambda name: answer())

    assert sample_check(setup, monkeypatch, client) == 2

    assert "no published results for behavioral-signals" in capsys.readouterr().err
    assert client.behavioral.uploads == []


def test_unknown_system_sends_nothing(setup, monkeypatch, capsys):
    _, root, _ = setup
    path = root / "results" / "sources.json"
    sources = json.loads(path.read_text())
    sources["systems"][0]["system"] = "other"
    path.write_text(json.dumps(sources))
    client = FakeClient(lambda name: answer())

    assert sample_check(setup, monkeypatch, client) == 2

    assert capsys.readouterr().err == f"unknown system in {path}: other\n"
    assert client.behavioral.uploads == []


def test_same_seed_sends_nothing_again(setup, monkeypatch):
    sample_check(setup, monkeypatch, FakeClient(lambda name: answer()))
    again = FakeClient(lambda name: answer())

    assert sample_check(setup, monkeypatch, again) == 0
    assert again.behavioral.uploads == []
