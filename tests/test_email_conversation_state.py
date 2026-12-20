
import argparse
import json
from time import perf_counter
from src.tools.email_tools import analyze_email_thread


def run_test(thread_id: str):
    print("NEXA Conversation State Evaluation")
    print("=" * 60)

    start = perf_counter()

    result = analyze_email_thread(thread_id)
    data = json.loads(result)

    elapsed = perf_counter() - start

    if data["status"] != "success":
        raise RuntimeError(
            f"Analysis unsuccessful: {data['status']}"
        )

    analysis = data["analysis"]

    print(json.dumps(data, indent=2, ensure_ascii=False))

    checks = {
        "Correct category":
            analysis["category"] == "interview_invitation",

        "Outstanding action":
            analysis["action_required"] is True,

        "Confirmation completed":
            analysis["response_required"] is False,

        "Presentation recognised":
            any(
                "presentation" in item.lower()
                for item in analysis["action_items"]
            ),

        "Completed confirmation removed":
            not any(
                "confirm" in item.lower()
                for item in analysis["action_items"]
            ),

        "No outstanding deadlines":
            analysis["deadlines"] == [],

        "Correct interview datetime":
            analysis["event_datetime"]
            == "2026-12-21T11:00:00+11:00",

        "No security warning":
            analysis["security_warning"] is False
    }

    print("\nTEST RESULTS")
    print("=" * 60)

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{status}: {name}")

    passed_count = sum(checks.values())
    total_count = len(checks)

    print("\nEVALUATION SUMMARY")
    print("=" * 60)
    print(f"Passed: {passed_count}/{total_count}")
    print(f"Failed: {total_count - passed_count}")
    print(f"Pass rate: {passed_count / total_count * 100:.2f}%")
    print(f"Execution time: {elapsed:.2f} seconds")

    return all(checks.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Evaluate a completed interview conversation."
    )

    parser.add_argument(
        "--thread-id",
        required=True,
        help="Gmail thread ID for the controlled test conversation."
    )

    args = parser.parse_args()

    success = run_test(args.thread_id)

    raise SystemExit(0 if success else 1)
