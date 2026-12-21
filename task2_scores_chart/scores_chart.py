"""Task 2: fetch student test scores from an API, average them, chart them.

Assumption: the problem statement says "fetch the data from an API" but does
not name one, and there is no public API that serves student test scores. So
the dataset is served over real HTTP from a local endpoint that this script
starts itself (Python's http.server) on a free port, and the script then
fetches it over HTTP exactly as it would fetch a remote API. Point --url at a
real endpoint to use that instead.

Expected payload shape:
    {"students": [{"name": "Ananya", "score": 88}, ...]}

Run:
    python scores_chart.py                       # local endpoint, chart.png
    python scores_chart.py --url https://...     # any endpoint with that shape
"""

import argparse
import functools
import http.server
import json
import os
import socket
import statistics
import sys
import threading
import urllib.request

DEFAULT_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_scores.json")


def start_local_endpoint(data_path):
    """Serve the JSON file on a free localhost port. Returns (url, shutdown)."""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.dirname(data_path))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{port}/{os.path.basename(data_path)}"
    return url, server.shutdown


def fetch_scores(url, timeout=20.0):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        payload = json.load(response)
    students = payload.get("students")
    if not isinstance(students, list) or not students:
        raise ValueError("payload has no non-empty 'students' list")
    cleaned = []
    for student in students:
        name = str(student.get("name", "")).strip()
        score = student.get("score")
        if not name or not isinstance(score, (int, float)):
            raise ValueError(f"bad student record: {student!r}")
        cleaned.append((name, float(score)))
    return cleaned


def summarise(students):
    scores = [score for _, score in students]
    return {
        "count": len(scores),
        "average": statistics.mean(scores),
        "median": statistics.median(scores),
        "highest": max(students, key=lambda item: item[1]),
        "lowest": min(students, key=lambda item: item[1]),
    }


def draw_chart(students, summary, output_path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [name for name, _ in students]
    scores = [score for _, score in students]

    figure, axes = plt.subplots(figsize=(max(6, len(names) * 1.1), 4.5))
    bars = axes.bar(names, scores, color="#3b6ea5")
    axes.axhline(
        summary["average"],
        color="#c0392b",
        linestyle="--",
        linewidth=1.5,
        label=f"average {summary['average']:.2f}",
    )
    axes.set_ylabel("Score")
    axes.set_ylim(0, 100)
    axes.set_title("Student test scores")
    axes.legend()
    for bar, score in zip(bars, scores):
        axes.text(bar.get_x() + bar.get_width() / 2, score + 1, f"{score:.0f}", ha="center", fontsize=9)
    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch student scores, average them and draw a bar chart.")
    parser.add_argument("--url", help="endpoint serving the scores JSON (default: a local endpoint)")
    parser.add_argument("--data", default=DEFAULT_DATA, help="JSON file to serve locally")
    parser.add_argument("--out", default="score_chart.png", help="chart output path")
    args = parser.parse_args(argv)

    shutdown = None
    url = args.url
    if not url:
        url, shutdown = start_local_endpoint(args.data)

    try:
        students = fetch_scores(url)
    except (urllib.error.URLError, TimeoutError, ValueError, socket.timeout) as exc:
        print(f"could not read the scores: {exc}", file=sys.stderr)
        return 1
    finally:
        if shutdown:
            shutdown()

    summary = summarise(students)
    print(f"source: {url}")
    print(f"students: {summary['count']}")
    print(f"average score: {summary['average']:.2f}")
    print(f"median score: {summary['median']:.2f}")
    print(f"highest: {summary['highest'][0]} ({summary['highest'][1]:.0f})")
    print(f"lowest:  {summary['lowest'][0]} ({summary['lowest'][1]:.0f})")

    draw_chart(students, summary, args.out)
    print(f"chart written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
