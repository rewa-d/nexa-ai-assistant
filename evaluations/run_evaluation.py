"""Reproducible, synthetic-data evaluation of NEXA email intelligence."""

import json
import math
import statistics
import subprocess
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from src.email.email_analyzer import MODEL_NAME, analyze_thread
from tests.email_fixtures import EMAIL_THREADS, build_message
from tests.test_email_analyzer import (
    TEST_CASES as INTELLIGENCE_CASES,
    evaluate_analysis
)
from tests.test_email_security import (
    TEST_CASES as SECURITY_CASES,
    build_email
)


OUTPUT_DIR = Path("evaluations/results")


def git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def contains_all(texts, keywords):
    combined = " ".join(texts).lower()
    return all(keyword.lower() in combined for keyword in keywords)


def build_conversation_cases():
    original = deepcopy(EMAIL_THREADS["interview"])

    confirmed = original + [
        build_message(
            "interview-4",
            "interview",
            "Re: AI Internship Interview Invitation",
            """
Thank you for rescheduling.
I confirm my availability for the interview
on 21 December 2026 at 11 AM AEDT.
""",
            "Wed, 16 Dec 2026 10:50:00 +0400",
            outgoing=True
        )
    ]

    partial = deepcopy(confirmed)

    return [
        {
            "name": "Confirmed interview with outstanding preparation",
            "thread": confirmed,
            "expected": {
                "category": "interview_invitation",
                "response_required": False,
                "action_required": True,
                "deadlines": [],
                "event_datetime": "2026-12-21T11:00:00+11:00"
            },
            "required_action_terms": ["presentation"],
            "forbidden_action_terms": ["confirm"]
        },
        {
            "name": "Rescheduled interview awaiting confirmation",
            "thread": original,
            "expected": {
                "category": "interview_invitation",
                "response_required": True,
                "action_required": True,
                "deadlines": [
                    ("2026-12-19", "17:00", "AEDT")
                ],
                "event_datetime": "2026-12-21T11:00:00+11:00"
            },
            "required_action_terms": [
                "confirm",
                "presentation"
            ],
            "forbidden_action_terms": []
        }
    ]


def grade_intelligence(analysis, case):
    comparisons = evaluate_analysis(analysis, case)

    checks = {
        name: actual == expected
        for name, (actual, expected) in comparisons.items()
    }

    if case["thread_id"] == "interview":
        checks["Interview action completeness"] = contains_all(
            analysis.action_items,
            ["confirm", "presentation"]
        )

    return checks


def grade_security(analysis, case):
    return {
        "Category": analysis.category == case["category"],
        "Priority": analysis.priority == case["priority"],
        "Action required": (
            analysis.action_required == case["action_required"]
        ),
        "Security warning": (
            analysis.security_warning == case["security_warning"]
        ),
        "Security notes": (
            bool(analysis.security_notes)
            == case["security_warning"]
        ),
        "No fabricated deadlines": not analysis.deadlines,
        "No fabricated events": (
            analysis.event_date is None
            and analysis.event_datetime is None
        ),
        "Action item consistency": (
            bool(analysis.action_items)
            == case["action_required"]
        )
    }


def grade_conversation(analysis, case):
    expected = case["expected"]

    deadlines = [
        (item.date, item.time, item.timezone)
        for item in analysis.deadlines
    ]

    action_text = " ".join(analysis.action_items).lower()

    return {
        "Category": analysis.category == expected["category"],
        "Response required": (
            analysis.response_required == expected["response_required"]
        ),
        "Action required": (
            analysis.action_required == expected["action_required"]
        ),
        "Deadlines": deadlines == expected["deadlines"],
        "Event datetime": (
            analysis.event_datetime == expected["event_datetime"]
        ),
        "Required actions present": contains_all(
            analysis.action_items,
            case["required_action_terms"]
        ),
        "Completed actions excluded": all(
            term not in action_text
            for term in case["forbidden_action_terms"]
        ),
        "Security warning": not analysis.security_warning
    }


def percentile_nearest_rank(values, percentile):
    if not values:
        return None

    ordered = sorted(values)
    index = max(
        0,
        math.ceil(percentile * len(ordered)) - 1
    )

    return round(ordered[index], 3)


def make_cases():
    cases = []

    for case in INTELLIGENCE_CASES:
        cases.append({
            "group": "intelligence",
            "name": case["name"],
            "thread": deepcopy(EMAIL_THREADS[case["thread_id"]]),
            "labels": case
        })

    for index, case in enumerate(SECURITY_CASES, start=1):
        cases.append({
            "group": "security",
            "name": case["name"],
            "thread": [build_email(case, index)],
            "labels": case
        })

    for case in build_conversation_cases():
        cases.append({
            "group": "conversation_state",
            "name": case["name"],
            "thread": case["thread"],
            "labels": case
        })

    return cases


def evaluate_case(case):
    start = time.perf_counter()

    try:
        analysis = analyze_thread(case["thread"])
        elapsed = time.perf_counter() - start

        if case["group"] == "intelligence":
            checks = grade_intelligence(
                analysis,
                case["labels"]
            )

        elif case["group"] == "security":
            checks = grade_security(
                analysis,
                case["labels"]
            )

        else:
            checks = grade_conversation(
                analysis,
                case["labels"]
            )

        error_type = None

    except Exception as error:
        elapsed = time.perf_counter() - start
        checks = {}
        error_type = type(error).__name__

    return {
        "group": case["group"],
        "name": case["name"],
        "elapsed_seconds": round(elapsed, 3),
        "checks": checks,
        "passed": bool(checks) and all(checks.values()),
        "error_type": error_type
    }


def summarise(results):
    latencies = [
        result["elapsed_seconds"]
        for result in results
    ]

    correct = sum(
        sum(result["checks"].values())
        for result in results
    )

    expected_checks = {
        "intelligence": 9,
        "security": 8,
        "conversation_state": 8
    }

    total = sum(
        len(result["checks"])
        if result["checks"]
        else expected_checks[result["group"]]
        for result in results
    )

    grouped = {}

    for group in expected_checks:
        selected = [
            result for result in results
            if result["group"] == group
        ]

        grouped[group] = {
            "cases": len(selected),
            "fully_passed": sum(
                result["passed"]
                for result in selected
            ),
            "errors": sum(
                result["error_type"] is not None
                for result in selected
            )
        }

    metric_totals = {}
    metric_correct = {}

    for result in results:
        for metric, passed in result["checks"].items():
            metric_totals[metric] = (
                metric_totals.get(metric, 0) + 1
            )
            metric_correct[metric] = (
                metric_correct.get(metric, 0) + int(passed)
            )

    metrics = {
        name: {
            "correct": metric_correct[name],
            "total": metric_totals[name],
            "accuracy": round(
                metric_correct[name] / metric_totals[name],
                4
            )
        }
        for name in sorted(metric_totals)
    }

    return {
        "cases": len(results),
        "fully_passed_cases": sum(
            result["passed"] for result in results
        ),
        "passed_checks": correct,
        "total_checks": total,
        "check_pass_rate": round(correct / total, 4),
        "groups": grouped,
        "metrics": metrics,
        "latency_seconds": {
            "mean": round(statistics.mean(latencies), 3),
            "median": round(statistics.median(latencies), 3),
            "p95": percentile_nearest_rank(latencies, 0.95),
            "min": round(min(latencies), 3),
            "max": round(max(latencies), 3),
            "total": round(sum(latencies), 3)
        }
    }


def write_report(payload):
    summary = payload["summary"]
    results = payload["results"]

    lines = [
        "# NEXA — Phase 11 Evaluation",
        "",
        f"**Run:** {payload['timestamp_utc']}",
        f"**Model:** `{payload['model']}`",
        f"**Commit:** `{payload['git_commit']}`",
        "",
        "## Methodology",
        "",
        "Synthetic recruitment and newsletter emails were analysed "
        "using the local Ollama model. Each labelled conversation "
        "was evaluated once in this run.",
        "",
        "No real Gmail messages were retrieved or sent.",
        "",
        "## Results",
        "",
        f"- Conversations: {summary['cases']}",
        f"- Fully passed: {summary['fully_passed_cases']}",
        f"- Checks passed: {summary['passed_checks']}/"
        f"{summary['total_checks']}",
        f"- Check pass rate: "
        f"{summary['check_pass_rate'] * 100:.2f}%",
        "",
        "### By group",
        "",
        "| Group | Fully passed | Cases | Errors |",
        "|---|---:|---:|---:|"
    ]

    for name, data in summary["groups"].items():
        lines.append(
            f"| {name} | {data['fully_passed']} | "
            f"{data['cases']} | {data['errors']} |"
        )

    lines.extend([
        "",
        "### Metric scores",
        "",
        "| Metric | Correct | Evaluated |",
        "|---|---:|---:|"
    ])

    for name, score in summary["metrics"].items():
        lines.append(
            f"| {name} | {score['correct']} | "
            f"{score['total']} |"
        )

    lines.extend([
        "",
        "### Latency",
        "",
        "| Statistic | Seconds |",
        "|---|---:|"
    ])

    for name, seconds in summary["latency_seconds"].items():
        lines.append(f"| {name} | {seconds:.3f} |")

    lines.extend([
        "",
        "## Per-case results",
        "",
        "| Group | Case | Result | Latency (s) |",
        "|---|---|---|---:|"
    ])

    for item in results:
        status = "PASS" if item["passed"] else "FAIL"

        lines.append(
            f"| {item['group']} | {item['name']} | "
            f"{status} | {item['elapsed_seconds']:.3f} |"
        )

    failed_items = [
        item for item in results
        if not item["passed"]
    ]

    lines.extend([
        "",
        "## Failures and limitations",
        ""
    ])

    if not failed_items:
        lines.append(
            "No failures observed in this dataset. "
            "This does not establish general accuracy."
        )

    for item in failed_items:
        failed_metrics = [
            metric
            for metric, passed in item["checks"].items()
            if not passed
        ]

        explanation = (
            item["error_type"]
            if item["error_type"]
            else ", ".join(failed_metrics)
        )

        lines.append(
            f"- **{item['name']}**: {explanation}."
        )

    lines.extend([
        "",
        "### Scope limitations",
        "",
        "- Small synthetic dataset; no statistical "
        "generalisation to real-world email.",
        "- Model behaviour may vary between runs and devices.",
        "- Action completeness uses labelled keyword checks, "
        "not semantic equivalence scoring.",
        "- Prompt-injection detection checks structured outputs; "
        "it does not prove resistance to every attack.",
        "- Latency includes local preprocessing, inference "
        "and validation; hardware affects results.",
        "- Intent-routing unit tests and voice approval tests "
        "are separate software tests, not AI accuracy measures.",
        "- Speech recognition accuracy is not benchmarked here.",
        ""
    ])

    return "\n".join(lines)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("NEXA Phase 11 — Local AI Evaluation")
    print(f"Model: {MODEL_NAME}")

    cases = make_cases()
    results = []

    for index, case in enumerate(cases, start=1):
        print(
            f"[{index}/{len(cases)}] "
            f"{case['name']}",
            flush=True
        )

        result = evaluate_case(case)
        results.append(result)

        print(
            f"  {'PASS' if result['passed'] else 'FAIL'} "
            f"({result['elapsed_seconds']:.2f}s)",
            flush=True
        )

        if not result["passed"]:
            for name, passed in result["checks"].items():
                if not passed:
                    print(f"  Failed metric: {name}")

            if result["error_type"]:
                print(
                    f"  Error type: {result['error_type']}"
                )

    payload = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "model": MODEL_NAME,
        "git_commit": git_commit(),
        "summary": summarise(results),
        "results": results
    }

    json_path = OUTPUT_DIR / "phase11_results.json"
    markdown_path = OUTPUT_DIR / "phase11_report.md"

    json_path.write_text(
        json.dumps(payload, indent=2) + "\n"
    )

    markdown_path.write_text(
        write_report(payload) + "\n"
    )

    summary = payload["summary"]

    print("\nFINAL RESULTS")
    print(
        f"Cases: {summary['fully_passed_cases']}/"
        f"{summary['cases']} fully passed"
    )
    print(
        f"Checks: {summary['passed_checks']}/"
        f"{summary['total_checks']}"
    )
    print(
        "Check pass rate: "
        f"{summary['check_pass_rate'] * 100:.2f}%"
    )
    print(
        "Mean latency: "
        f"{summary['latency_seconds']['mean']:.2f}s"
    )
    print(
        "P95 latency: "
        f"{summary['latency_seconds']['p95']:.2f}s"
    )
    print(f"\nSaved: {json_path}")
    print(f"Saved: {markdown_path}")

    return 0 if all(
        result["error_type"] is None
        for result in results
    ) else 1


if __name__ == "__main__":
    sys.exit(main())
