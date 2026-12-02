"""The `benchmark` command."""

import sys
import json
import secrets
import argparse
from pathlib import Path

from benchmarks import api_run
from benchmarks.labels import (
    MissingClips,
    LabelFileNotFound,
    load_iemocap,
    load_msp_podcast,
    load_crema_d_intended,
    load_crema_d_perceived,
)
from benchmarks.tables import InvalidTotals, render, headline, load_internal, with_headline
from benchmarks.scoring import score_system
from benchmarks.sources import (
    SYSTEM,
    DownloadFailed,
    InvalidSources,
    ChecksumMismatch,
    ResultFileNotFound,
    locate,
    sha256,
    result_name,
    load_sources,
    open_results,
)
from benchmarks.systems import read_behavioral_signals
from benchmarks.datasets import ROOT, DATASETS, EMOTION_DIR, stem, clips
from benchmarks.corpus_check import LABEL_FILES, check_audio, load_checks, check_labels
from benchmarks.sample_check import pick, choose, compare, duration


CACHE_DIR = ROOT / ".cache"

LOADERS = {
    "msp-podcast-1.12-test1": load_msp_podcast,
    "iemocap-session5": load_iemocap,
    "crema-d": load_crema_d_intended,
    "crema-d-perceived": load_crema_d_perceived,
}
CORPUS_OPTIONS = {
    "msp-podcast-1.12-test1": "msp_podcast",
    "iemocap-session5": "iemocap",
    "crema-d": "crema_d",
    "crema-d-perceived": "crema_d",
}
# A dataset scored on another dataset's answers has no clips of its own to send.
SENT_DATASETS = sorted(
    dataset_id for dataset_id, dataset in DATASETS.items() if dataset.answers == dataset_id
)


class Failure(Exception):
    """An error the command reports in one line, with exit code 2."""


def display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def read_sources(benchmark_dir: Path) -> dict:
    try:
        return load_sources(benchmark_dir)
    except InvalidSources as error:
        raise Failure(str(error)) from error


def render_text(scores: dict, sources: dict, benchmark_dir: Path) -> str:
    try:
        return render(scores, sources, benchmark_dir)
    except InvalidTotals as error:
        raise Failure(str(error)) from error


def load_mapping(benchmark_dir: Path) -> dict:
    path = benchmark_dir / "mappings" / f"{SYSTEM}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def input_files(benchmark_dir: Path) -> list[Path]:
    """Returns the files whose content `scores.json` depends on."""
    return [
        *(benchmark_dir / dataset.clip_list for dataset in DATASETS.values()),
        *sorted((benchmark_dir / "mappings").glob("*.json")),
        benchmark_dir / "results" / "sources.json",
    ]


def input_hashes(benchmark_dir: Path) -> dict[str, str]:
    return {
        path.relative_to(benchmark_dir).as_posix(): sha256(path)
        for path in input_files(benchmark_dir)
    }


def dumps(data: dict) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def readme_update(benchmark_dir: Path, scores: dict, sources: dict) -> tuple[Path, str] | None:
    """Returns the repository README and its text with the benchmark's headline, when it has markers."""
    path = benchmark_dir.resolve().parent / "README.md"
    if not path.exists():
        return None
    text = with_headline(
        path.read_text(encoding="utf-8"),
        benchmark_dir.resolve().name,
        headline(scores, sources, load_internal(benchmark_dir)),
    )
    return None if text is None else (path, text)


def write_readme(benchmark_dir: Path, scores: dict, sources: dict) -> None:
    update = readme_update(benchmark_dir, scores, sources)
    if update is not None and update[0].read_text(encoding="utf-8") != update[1]:
        update[0].write_text(update[1], encoding="utf-8")
        print(f"wrote {display(update[0])}")


def score_dataset(dataset_id: str, keys: dict, results: dict, sources: dict, mapping: dict) -> dict:
    systems = {}
    folder = DATASETS[dataset_id].answers
    for entry in sources["systems"]:
        if folder not in results[result_name(entry)]:
            continue
        responses = results[result_name(entry)][folder]
        answers = {
            name: read_behavioral_signals(responses.get(name), mapping) for name in sorted(keys)
        }
        systems[result_name(entry)] = score_system(keys, answers, DATASETS[dataset_id])
    return {
        "clips": len(keys),
        "emotion_clips": sum(key.emotion is not None for key in keys.values()),
        "systems": systems,
    }


def reproduce(args: argparse.Namespace) -> int:
    benchmark_dir: Path = args.benchmark_dir
    corpora = {
        dataset_id: getattr(args, option)
        for dataset_id, option in CORPUS_OPTIONS.items()
        if getattr(args, option) is not None
    }
    if not corpora:
        args.parser.print_usage(sys.stderr)
        print("give at least one corpus folder", file=sys.stderr)
        return 2
    scores_path = benchmark_dir / "results" / "scores.json"
    previous = json.loads(scores_path.read_text(encoding="utf-8")) if scores_path.exists() else {}
    kept = [
        dataset_id
        for dataset_id in DATASETS
        if dataset_id not in corpora and dataset_id in previous.get("datasets", {})
    ]
    if kept and previous.get("inputs") != input_hashes(benchmark_dir):
        options = " ".join(
            dict.fromkeys(
                f"--{CORPUS_OPTIONS[dataset_id].replace('_', '-')}" for dataset_id in kept
            )
        )
        raise Failure(f"the inputs changed since scores.json was written; give {options} too")
    sources = read_sources(benchmark_dir)
    mapping = load_mapping(benchmark_dir)
    keys = {}
    for dataset_id, corpus_dir in corpora.items():
        names = clips(DATASETS[dataset_id], benchmark_dir)
        try:
            keys[dataset_id] = LOADERS[dataset_id](corpus_dir, names)
        except LabelFileNotFound as error:
            raise Failure(f"label file not found: {error.path}") from error
        except MissingClips as error:
            raise Failure(str(error)) from error
    results = {}
    for entry in sources["systems"]:
        try:
            path = locate(entry, CACHE_DIR, args.results_dir)
        except (ChecksumMismatch, ResultFileNotFound, DownloadFailed) as error:
            raise Failure(str(error)) from error
        results[result_name(entry)] = open_results(path)

    datasets = dict(previous.get("datasets", {}))
    for dataset_id in DATASETS:
        if dataset_id in keys:
            datasets[dataset_id] = score_dataset(
                dataset_id, keys[dataset_id], results, sources, mapping
            )
        else:
            print(f"skipped {dataset_id}: no corpus folder given")
    scores = {"inputs": input_hashes(benchmark_dir), "datasets": datasets}
    text = render_text(scores, sources, benchmark_dir)
    scores_path.write_text(dumps(scores), encoding="utf-8")
    page = benchmark_dir / "RESULTS.md"
    page.write_text(text, encoding="utf-8")
    print(f"wrote {display(scores_path)} and {display(page)}")
    write_readme(benchmark_dir, scores, sources)
    return 0


def render_page(args: argparse.Namespace) -> int:
    benchmark_dir: Path = args.benchmark_dir
    scores_path = benchmark_dir / "results" / "scores.json"
    scores = json.loads(scores_path.read_text(encoding="utf-8"))
    page = benchmark_dir / "RESULTS.md"
    sources = read_sources(benchmark_dir)
    text = render_text(scores, sources, benchmark_dir)
    if not args.check:
        page.write_text(text, encoding="utf-8")
        print(f"wrote {display(page)}")
        write_readme(benchmark_dir, scores, sources)
        return 0
    recorded = scores.get("inputs", {})
    current = input_hashes(benchmark_dir)
    for name in sorted(set(recorded) | set(current)):
        if recorded.get(name) != current.get(name):
            print(f"scores.json is out of date: {display(benchmark_dir / name)}", file=sys.stderr)
            return 1
    if not page.exists() or page.read_text(encoding="utf-8") != text:
        print(f"{display(page)} is out of date", file=sys.stderr)
        return 1
    update = readme_update(benchmark_dir, scores, sources)
    if update is not None and update[0].read_text(encoding="utf-8") != update[1]:
        print(f"{display(update[0])} is out of date", file=sys.stderr)
        return 1
    return 0


def client() -> object:
    try:
        return api_run.make_client()
    except ImportError as error:
        raise Failure("install the api extra: uv sync --extra api") from error
    except ValueError as error:
        raise Failure(str(error)) from error


def print_counts(counts: dict) -> None:
    print(", ".join(f"{key} {value}" for key, value in counts.items()))


def run_api_command(args: argparse.Namespace) -> int:
    counts = api_run.run_api(
        args.audio,
        args.dataset,
        args.out,
        client=client(),
        benchmark_dir=args.benchmark_dir,
        in_flight=args.in_flight,
    )
    print_counts(counts)
    return 1 if counts["failed"] or counts["missing"] else 0


def sample_check(args: argparse.Namespace) -> int:
    benchmark_dir: Path = args.benchmark_dir
    entries = read_sources(benchmark_dir)["systems"]
    if not entries:
        raise Failure(f"no published results for {SYSTEM}")
    try:
        published_files = {
            result_name(entry): locate(entry, CACHE_DIR, args.results_dir) for entry in entries
        }
    except (ChecksumMismatch, ResultFileNotFound, DownloadFailed) as error:
        raise Failure(str(error)) from error

    seed = args.seed if args.seed is not None else secrets.randbelow(2**32)
    print(f"seed: {seed}")
    files = api_run.audio_files(args.audio)
    try:
        names = pick(clips(DATASETS[args.dataset], benchmark_dir), args.audio, args.minutes, seed)
    except ValueError as error:
        raise Failure(str(error)) from error
    minutes = sum(duration(files[name]) for name in names) / 60
    print(f"picked {len(names)} clips, {minutes:.1f} minutes of audio")
    out = args.out or CACHE_DIR / "sample-check" / str(seed)
    counts = api_run.run_api(
        args.audio, args.dataset, out, client=client(), names=names, benchmark_dir=benchmark_dir
    )
    print_counts(counts)

    fresh = open_results(out).get(args.dataset, {})
    answered = [stem(name) for name in names if stem(name) in fresh]
    versions = [fresh[name].get("modelVersion") for name in answered]
    model_version = next((version for version in versions if version), None)
    entry = choose(entries, model_version)
    if model_version is None:
        print(
            "model version not returned; install behavioralsignals 1.4.0 or later to compare versions"
        )
    elif model_version != entry["model_version"]:
        print(
            f"the API now runs model version {model_version}; "
            f"the published results are from {entry['model_version']}"
        )
    if not answered:
        raise Failure("no clip was compared")
    published = open_results(published_files[result_name(entry)]).get(args.dataset, {})
    differing = 0
    for name in answered:
        lines = compare(name, published.get(name), fresh[name], args.tolerance)
        for line in lines:
            print(line)
        differing += bool(lines)
    failed = len(names) - len(answered)
    if failed:
        print(f"{failed} clips got no answer from the API and were not compared")
    if differing:
        print(f"{differing} of {len(answered)} clips differ from the published results")
        return 1
    print(f"{len(answered)} of {len(answered)} clips match the published results")
    return 1 if failed else 0


def check_corpus(args: argparse.Namespace) -> int:
    benchmark_dir: Path = args.benchmark_dir
    corpora = {
        check_id: getattr(args, CORPUS_OPTIONS[check_id])
        for check_id in LABEL_FILES
        if getattr(args, CORPUS_OPTIONS[check_id]) is not None
    }
    if args.dataset is not None:
        if args.dataset not in corpora:
            option = f"--{CORPUS_OPTIONS[args.dataset].replace('_', '-')}"
            raise Failure(f"give {option} for {args.dataset}")
        corpora = {args.dataset: corpora[args.dataset]}
    if not corpora:
        args.parser.print_usage(sys.stderr)
        print("give at least one corpus folder", file=sys.stderr)
        return 2
    checks = load_checks(benchmark_dir)
    for check_id in corpora:
        if check_id not in checks:
            raise Failure(f"no expected values for {check_id}")

    differs = False
    for check_id, corpus_dir in corpora.items():
        names = clips(DATASETS[check_id], benchmark_dir)
        lines, labels_differ = check_labels(check_id, corpus_dir, names, checks[check_id])
        if args.labels_only:
            lines.append("audio not checked")
            audio_differs = False
        else:
            audio_lines, audio_differs = check_audio(corpus_dir, names, checks[check_id]["audio"])
            lines += audio_lines
        verdict = labels_differ or audio_differs
        lines.append(f"{'differs from' if verdict else 'matches'} the original release")
        for line in lines:
            print(f"{check_id}: {line}")
        differs = differs or verdict
    return 1 if differs else 0


def parser() -> argparse.ArgumentParser:
    main_parser = argparse.ArgumentParser(
        prog="benchmark", description="Check the published benchmark results."
    )
    main_parser.add_argument(
        "--benchmark-dir",
        type=Path,
        default=EMOTION_DIR,
        help="the folder with clips/, mappings/ and results/ (default: emotion/ of this clone)",
    )
    commands = main_parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser(
        "reproduce", help="score the published result files against your corpus copies"
    )
    command.add_argument("--msp-podcast", type=Path, help="your MSP-Podcast 1.12 folder")
    command.add_argument("--iemocap", type=Path, help="your IEMOCAP folder")
    command.add_argument("--crema-d", type=Path, help="your copy of the CREMA-D repository")
    command.add_argument(
        "--results-dir", type=Path, help="read result files or folders from here, not the web"
    )
    command.set_defaults(run=reproduce, parser=command)

    command = commands.add_parser(
        "render", help="write RESULTS.md and the README headline from scores.json"
    )
    command.add_argument(
        "--check",
        action="store_true",
        help="fail when RESULTS.md, the README headline or scores.json is out of date",
    )
    command.set_defaults(run=render_page, parser=command)

    command = commands.add_parser(
        "run-api", help="send every clip of a list to the API and write one result per clip"
    )
    command.add_argument("--audio", type=Path, required=True, help="the folder with the clips")
    command.add_argument("--dataset", choices=SENT_DATASETS, required=True)
    command.add_argument("--out", type=Path, required=True, help="the folder to write into")
    command.add_argument("--in-flight", type=int, default=4, help=argparse.SUPPRESS)
    command.set_defaults(run=run_api_command, parser=command)

    command = commands.add_parser(
        "sample-check", help="send a random sample of clips and compare with the published results"
    )
    command.add_argument("--audio", type=Path, required=True, help="the folder with the clips")
    command.add_argument("--dataset", choices=SENT_DATASETS, required=True)
    command.add_argument(
        "--minutes", type=float, default=25, help="the most audio to send (default: 25)"
    )
    command.add_argument("--seed", type=int, help="the seed of the sample (default: a random one)")
    command.add_argument(
        "--tolerance",
        type=float,
        default=0.01,
        help="the largest probability change that still matches (default: 0.01)",
    )
    command.add_argument(
        "--out",
        type=Path,
        help="where to keep the API answers (default: .cache/sample-check/<seed>)",
    )
    command.add_argument(
        "--results-dir", type=Path, help="read the published file from here, not the web"
    )
    command.set_defaults(run=sample_check, parser=command)

    command = commands.add_parser(
        "check-corpus", help="compare your corpus copies with the original releases"
    )
    command.add_argument("--msp-podcast", type=Path, help="your MSP-Podcast 1.12 folder")
    command.add_argument("--iemocap", type=Path, help="your IEMOCAP folder")
    command.add_argument("--crema-d", type=Path, help="your copy of the CREMA-D repository")
    command.add_argument(
        "--dataset",
        choices=list(LABEL_FILES),
        help="check only this dataset (default: every one given)",
    )
    command.add_argument(
        "--labels-only", action="store_true", help="check the label files and skip the audio"
    )
    command.set_defaults(run=check_corpus, parser=command)
    return main_parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except (Failure, api_run.Stopped) as error:
        print(error, file=sys.stderr)
        return 2
