import json
import shutil
import inspect

import pytest
from fakes import ApiError, FakeClient, entry, answer
from conftest import EXAMPLE

from benchmarks.cli import main
from benchmarks.api_run import Stopped, run_api
from benchmarks.sources import open_results


DATASET = "iemocap-session5"


def full_result(name):
    tasks = [
        "age",
        "asr",
        "diarization",
        "engagement",
        "gender",
        "hesitation",
        "intensity",
        "language",
        "speaking_rate",
    ]
    result = answer("v1")
    result["results"] += [entry(task, 0, 2, {"x": 1.0}) for task in tasks]
    return {"pid": 7, "cid": 1234, "code": 2, "message": "Processing Complete", **result}


def audio_for(tmp_path, names):
    audio = tmp_path / "audio"
    for name in names:
        (audio / "nested").mkdir(parents=True, exist_ok=True)
        (audio / "nested" / name).write_bytes(b"")
    return audio


def example_names():
    return (EXAMPLE / "clips" / f"{DATASET}.txt").read_text().split()


def test_written_json_keeps_three_tasks_and_the_model_version(tmp_path):
    names = example_names()[:1]
    client = FakeClient(full_result)

    run_api(audio_for(tmp_path, names), DATASET, tmp_path / "out", client=client, names=names)

    written = json.loads((tmp_path / "out" / DATASET / f"{names[0][:-4]}.json").read_text())
    assert set(written) == {"modelVersion", "results"}
    assert written["modelVersion"] == "v1"
    assert [e["task"] for e in written["results"]] == ["emotion", "positivity", "strength"]


def test_failed_attempts_are_retried_up_to_three_times(tmp_path):
    names = example_names()[:1]
    audio = audio_for(tmp_path, names)
    flaky = FakeClient(full_result, failures=2)
    broken = FakeClient(full_result, failures=99)

    first = run_api(audio, DATASET, tmp_path / "flaky", client=flaky, names=names)
    second = run_api(audio, DATASET, tmp_path / "broken", client=broken, names=names)

    assert first["written"] == 1 and len(flaky.behavioral.uploads) == 3
    assert second == {"written": 0, "skipped": 0, "failed": 1, "missing": 0}
    assert not list((tmp_path / "broken" / DATASET).iterdir())


def test_timeout_waits_for_the_same_job_again(tmp_path):
    names = example_names()[:1]
    timeout = TimeoutError(
        "Process 1 is still running after 600 seconds; you can wait for it again"
    )
    client = FakeClient(full_result, wait_errors=[timeout, timeout])

    counts = run_api(
        audio_for(tmp_path, names), DATASET, tmp_path / "out", client=client, names=names
    )

    assert counts["written"] == 1
    assert client.behavioral.uploads == names
    assert client.behavioral.waits == [1, 1, 1]


def test_job_that_ended_without_a_result_is_uploaded_again(tmp_path):
    names = example_names()[:1]
    failed = RuntimeError("Process 1 did not complete: Processing failed")
    client = FakeClient(full_result, wait_errors=[failed])

    counts = run_api(
        audio_for(tmp_path, names), DATASET, tmp_path / "out", client=client, names=names
    )

    assert counts["written"] == 1
    assert client.behavioral.waits == [1, 2]


@pytest.mark.parametrize(
    "errors",
    [
        {"wait_errors": [RuntimeError("Process 1 did not complete: Insufficient credits")]},
        {"failures": 1, "upload_error": ApiError("API Error 401: Authorization denied", 401)},
    ],
    ids=["no-credits", "rejected-key"],
)
def test_error_of_the_account_stops_the_run(tmp_path, errors):
    names = example_names()[:3]
    client = FakeClient(full_result, **errors)

    with pytest.raises(Stopped, match=f"stopped at {names[0]}: "):
        run_api(audio_for(tmp_path, names), DATASET, tmp_path / "out", client=client, names=names)

    assert client.behavioral.uploads == names[:1]


def test_error_of_the_account_stops_a_run_with_clips_in_flight(tmp_path):
    names = example_names()
    rejected = ApiError("API Error 401: Authorization denied", 401)
    client = FakeClient(full_result, failures=len(names), upload_error=rejected)

    with pytest.raises(Stopped, match="API Error 401"):
        run_api(
            audio_for(tmp_path, names),
            DATASET,
            tmp_path / "out",
            client=client,
            names=names,
            in_flight=4,
        )


def test_clips_in_flight_write_every_answer(tmp_path):
    names = example_names()
    client = FakeClient(full_result)

    counts = run_api(
        audio_for(tmp_path, names),
        DATASET,
        tmp_path / "out",
        client=client,
        names=names,
        in_flight=4,
    )

    assert counts == {"written": len(names), "skipped": 0, "failed": 0, "missing": 0}
    assert sorted(client.behavioral.uploads) == sorted(names)


def test_second_run_skips_written_clips(tmp_path):
    names = example_names()[:3]
    audio = audio_for(tmp_path, names)
    run_api(audio, DATASET, tmp_path / "out", client=FakeClient(full_result), names=names)
    again = FakeClient(full_result)

    counts = run_api(audio, DATASET, tmp_path / "out", client=again, names=names)

    assert again.behavioral.uploads == []
    assert counts["skipped"] == 3


def test_names_limit_the_clips_sent(tmp_path):
    names = example_names()[:5]
    client = FakeClient(full_result)

    run_api(
        audio_for(tmp_path, names),
        DATASET,
        tmp_path / "out",
        client=client,
        names=names[1:3],
    )

    assert client.behavioral.uploads == names[1:3]


def test_missing_audio_is_counted(tmp_path):
    names = example_names()[:2]

    counts = run_api(
        audio_for(tmp_path, names[:1]),
        DATASET,
        tmp_path / "out",
        client=FakeClient(full_result),
        names=names,
    )

    assert counts == {"written": 1, "skipped": 0, "failed": 0, "missing": 1}


def test_run_api_output_is_scored_by_reproduce(tmp_path):
    root = tmp_path / "example"
    shutil.copytree(EXAMPLE, root, ignore=shutil.ignore_patterns("answers"))
    runs = tmp_path / "runs"
    shutil.copytree(EXAMPLE / "answers", runs)
    published = runs / "behavioral-signals-example-1"
    answers = open_results(published)[DATASET]
    shutil.rmtree(published)
    client = FakeClient(lambda name: answers.get(name[:-4], {"results": []}))

    run_api(
        audio_for(tmp_path, example_names()),
        DATASET,
        published,
        client=client,
        benchmark_dir=root,
    )
    code = main(
        [
            "--benchmark-dir",
            str(root),
            "reproduce",
            "--results-dir",
            str(runs),
            "--iemocap",
            str(EXAMPLE / "corpora" / "iemocap"),
        ]
    )

    assert code == 0
    scores = json.loads((root / "results" / "scores.json").read_text())
    committed = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    assert scores["datasets"][DATASET] == committed["datasets"][DATASET]


def test_clip_refused_for_lack_of_credits_is_no_answer_until_sent_again(tmp_path):
    root = tmp_path / "example"
    shutil.copytree(EXAMPLE, root, ignore=shutil.ignore_patterns("answers"))
    runs = tmp_path / "runs"
    shutil.copytree(EXAMPLE / "answers", runs)
    published = runs / "behavioral-signals-example-1"
    answers = open_results(published)[DATASET]
    shutil.rmtree(published)
    refused = [name for name in example_names() if name[:-4] in answers][-1]

    def published_answer(name):
        return answers.get(name[:-4], {"results": []})

    def answer_until_refused(name):
        if name == refused:
            raise RuntimeError("Process 12 did not complete: Insufficient credits")
        return published_answer(name)

    def reproduced_scores():
        code = main(
            [
                "--benchmark-dir",
                str(root),
                "reproduce",
                "--results-dir",
                str(runs),
                "--iemocap",
                str(EXAMPLE / "corpora" / "iemocap"),
            ]
        )
        assert code == 0
        scores = json.loads((root / "results" / "scores.json").read_text())
        return scores["datasets"][DATASET]["systems"]["behavioral-signals-example-1"]

    committed = json.loads((EXAMPLE / "results" / "scores.json").read_text())
    expected = committed["datasets"][DATASET]["systems"]["behavioral-signals-example-1"]
    audio = audio_for(tmp_path, example_names())

    with pytest.raises(Stopped):
        run_api(
            audio, DATASET, published, client=FakeClient(answer_until_refused), benchmark_dir=root
        )

    assert not (published / DATASET / f"{refused[:-4]}.json").exists()
    stopped = reproduced_scores()
    for task in ("valence", "arousal"):
        assert stopped[task]["no_answer"] == expected[task]["no_answer"] + 1

    run_api(audio, DATASET, published, client=FakeClient(published_answer), benchmark_dir=root)

    assert reproduced_scores() == expected


def test_command_writes_one_file_per_listed_clip(tmp_path, monkeypatch, capsys):
    names = example_names()
    client = FakeClient(full_result)
    monkeypatch.setattr("benchmarks.api_run.make_client", lambda: client)

    code = main(
        [
            "--benchmark-dir",
            str(EXAMPLE),
            "run-api",
            "--audio",
            str(audio_for(tmp_path, names)),
            "--dataset",
            DATASET,
            "--out",
            str(tmp_path / "out"),
        ]
    )

    assert code == 0
    assert len(list((tmp_path / "out" / DATASET).glob("*.json"))) == len(names)
    assert f"written {len(names)}, skipped 0, failed 0, missing 0" in capsys.readouterr().out
    assert client.behavioral.skip_diarization == [True] * len(names)


def test_command_without_the_sdk_names_the_extra(tmp_path, monkeypatch, capsys):
    def missing_sdk():
        raise ImportError("No module named 'behavioralsignals'")

    monkeypatch.setattr("benchmarks.api_run.make_client", missing_sdk)

    code = main(["run-api", "--audio", str(tmp_path), "--dataset", DATASET, "--out", str(tmp_path)])

    assert code == 2
    assert "install the api extra: uv sync --extra api" in capsys.readouterr().err


def test_command_with_a_missing_clip_exits_1(tmp_path, monkeypatch, capsys):
    names = example_names()
    monkeypatch.setattr("benchmarks.api_run.make_client", lambda: FakeClient(full_result))

    code = main(
        [
            "--benchmark-dir",
            str(EXAMPLE),
            "run-api",
            "--audio",
            str(audio_for(tmp_path, names[1:])),
            "--dataset",
            DATASET,
            "--out",
            str(tmp_path / "out"),
        ]
    )

    assert code == 1
    assert f"written {len(names) - 1}, skipped 0, failed 0, missing 1" in capsys.readouterr().out


def test_command_stopped_by_the_account_exits_2(tmp_path, monkeypatch, capsys):
    names = example_names()
    no_credits = RuntimeError("Process 1 did not complete: Insufficient credits")
    client = FakeClient(full_result, wait_errors=[no_credits])
    monkeypatch.setattr("benchmarks.api_run.make_client", lambda: client)

    code = main(
        [
            "--benchmark-dir",
            str(EXAMPLE),
            "run-api",
            "--audio",
            str(audio_for(tmp_path, names)),
            "--dataset",
            DATASET,
            "--out",
            str(tmp_path / "out"),
            "--in-flight",
            "1",
        ]
    )

    assert code == 2
    assert f"stopped at {names[0]}: Process 1 did not complete: Insufficient credits" in (
        capsys.readouterr().err
    )


def test_installed_sdk_can_skip_diarization():
    sdk = pytest.importorskip("behavioralsignals")

    assert "skip_diarization" in inspect.signature(sdk.Behavioral.upload_audio).parameters


def test_rejected_credentials_are_a_one_line_error(tmp_path, monkeypatch, capsys):
    sdk = pytest.importorskip("behavioralsignals")

    def rejected():
        raise sdk.BehavioralSignalsError("API Error 401: Authorization denied", 401)

    monkeypatch.setattr(sdk, "Client", rejected)

    code = main(["run-api", "--audio", str(tmp_path), "--dataset", DATASET, "--out", str(tmp_path)])

    assert code == 2
    assert capsys.readouterr().err == "API Error 401: Authorization denied\n"


def test_crema_d_answers_go_to_its_own_folder(tmp_path, monkeypatch):
    names = (EXAMPLE / "clips" / "crema-d.txt").read_text().split()
    monkeypatch.setattr("benchmarks.api_run.make_client", lambda: FakeClient(full_result))

    code = main(
        [
            "--benchmark-dir",
            str(EXAMPLE),
            "run-api",
            "--audio",
            str(audio_for(tmp_path, names)),
            "--dataset",
            "crema-d",
            "--out",
            str(tmp_path / "out"),
        ]
    )

    assert code == 0
    assert sorted(path.name for path in (tmp_path / "out").iterdir()) == ["crema-d"]
    assert len(list((tmp_path / "out" / "crema-d").glob("*.json"))) == len(names)


@pytest.mark.parametrize("command", ["run-api", "sample-check"])
def test_a_dataset_scored_on_another_ones_answers_is_not_sent(tmp_path, command, capsys):
    out = ["--out", str(tmp_path / "out")]

    with pytest.raises(SystemExit) as exit_info:
        main([command, "--audio", str(tmp_path), "--dataset", "crema-d-perceived", *out])

    assert exit_info.value.code == 2
    assert "invalid choice: 'crema-d-perceived'" in capsys.readouterr().err
