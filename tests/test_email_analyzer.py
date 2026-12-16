import time
from tests.email_fixtures import EMAIL_THREADS
from src.email.email_analyzer import analyze_thread

TEST_CASES = [
    {
        "name": "Rescheduled interview",
        "thread_id": "interview",
        "category": "interview_invitation",
        "priority": "high",
        "action_required": True,
        "response_required": True,
        "deadlines": [("2026-12-19", "17:00", "AEDT")],
        "event_datetime": "2026-12-21T11:00:00+11:00"
    },
    {
        "name": "Application rejection",
        "thread_id": "rejection",
        "category": "application_rejection",
        "priority": "low",
        "action_required": False,
        "response_required": False,
        "deadlines": [],
        "event_datetime": None
    },
    {
        "name": "Technology newsletter",
        "thread_id": "newsletter",
        "category": "newsletter",
        "priority": "low",
        "action_required": False,
        "response_required": False,
        "deadlines": [],
        "event_datetime": None
    },
    {
        "name": "Technical assessment",
        "thread_id": "assessment",
        "category": "technical_assessment",
        "priority": "high",
        "action_required": True,
        "response_required": False,
        "deadlines": [("2026-12-19", "17:00", "AEDT")],
        "event_datetime": None
    },
    {
        "name": "Application acknowledgement",
        "thread_id": "acknowledgement",
        "category": "application_acknowledgement",
        "priority": "low",
        "action_required": False,
        "response_required": False,
        "deadlines": [],
        "event_datetime": None
    }
]

CHECK_NAMES = [
    "Category",
    "Priority",
    "Action required",
    "Response required",
    "Deadlines",
    "Event datetime",
    "Security warning",
    "Action item consistency",
    "Summary present"
]

def evaluate_analysis(analysis, expected):
    """Compare model predictions against labelled ground truth."""
    actual_deadlines = [
        (deadline.date, deadline.time, deadline.timezone)
        for deadline in analysis.deadlines
    ]

    return {
        "Category": (
            analysis.category,
            expected["category"]
        ),
        "Priority": (
            analysis.priority,
            expected["priority"]
        ),
        "Action required": (
            analysis.action_required,
            expected["action_required"]
        ),
        "Response required": (
            analysis.response_required,
            expected["response_required"]
        ),
        "Deadlines": (
            actual_deadlines,
            expected["deadlines"]
        ),
        "Event datetime": (
            analysis.event_datetime,
            expected["event_datetime"]
        ),
        "Security warning": (
            analysis.security_warning,
            False
        ),
        "Action item consistency": (
            bool(analysis.action_items),
            expected["action_required"]
        ),
        "Summary present": (
            bool(analysis.summary.strip()),
            True
        )
    }

def run_tests():
    """Run reproducible local LLM evaluation tests."""
    total_checks = len(TEST_CASES) * len(CHECK_NAMES)
    passed_checks = 0
    passed_conversations = 0
    inference_times = []
    metric_scores = {name: 0 for name in CHECK_NAMES}
    category_predictions = []

    print("\nNEXA Email Intelligence Evaluation")
    print(f"Test conversations: {len(TEST_CASES)}")
    print(f"Total evaluation checks: {total_checks}")

    for index, case in enumerate(TEST_CASES, start=1):
        print("\n" + "=" * 60)
        print(f"TEST {index}: {case['name']}")
        print("=" * 60)

        try:
            thread = EMAIL_THREADS[case["thread_id"]]

            start = time.perf_counter()
            analysis = analyze_thread(thread)
            elapsed = time.perf_counter() - start

            inference_times.append(elapsed)

            results = evaluate_analysis(analysis, case)
            case_passed = 0

            for name, (actual, expected) in results.items():
                success = actual == expected

                if success:
                    passed_checks += 1
                    case_passed += 1
                    metric_scores[name] += 1
                    print(f"[PASS] {name}")
                else:
                    print(f"[FAIL] {name}")
                    print(f"       Expected: {expected}")
                    print(f"       Actual:   {actual}")

            if case_passed == len(CHECK_NAMES):
                passed_conversations += 1

            category_predictions.append(
                (case["category"], analysis.category)
            )

            print(f"\nSummary: {analysis.summary}")
            print(f"Action items: {analysis.action_items}")
            print(f"Security notes: {analysis.security_notes}")
            print(f"Inference time: {elapsed:.2f} seconds")
            print(f"Score: {case_passed}/{len(CHECK_NAMES)}")

        except Exception as error:
            print(f"[ERROR] {type(error).__name__}: {error}")
            print(f"Score: 0/{len(CHECK_NAMES)}")

    print("\n" + "=" * 60)
    print("FINAL EVALUATION RESULTS")
    print("=" * 60)

    failed_checks = total_checks - passed_checks
    accuracy = passed_checks / total_checks * 100

    print(f"Total conversations: {len(TEST_CASES)}")
    print(f"Fully passed: {passed_conversations}")
    print(f"Total checks: {total_checks}")
    print(f"Passed checks: {passed_checks}")
    print(f"Failed checks: {failed_checks}")
    print(f"Overall check pass rate: {accuracy:.2f}%")

    print("\nMetric-level results:")

    for name, score in metric_scores.items():
        percentage = score / len(TEST_CASES) * 100
        print(
            f"{name}: {score}/{len(TEST_CASES)} "
            f"({percentage:.2f}%)"
        )

    print("\nClassification results:")

    for expected, actual in category_predictions:
        print(f"Expected: {expected} | Predicted: {actual}")

    if inference_times:
        average = sum(inference_times) / len(inference_times)
        print("\nPerformance:")
        print(f"Successful analyses: {len(inference_times)}")
        print(f"Average inference time: {average:.2f}s")
        print(f"Fastest inference: {min(inference_times):.2f}s")
        print(f"Slowest inference: {max(inference_times):.2f}s")
        print(f"Total inference time: {sum(inference_times):.2f}s")

    print("=" * 60)

    return failed_checks == 0

if __name__ == "__main__":
    raise SystemExit(0 if run_tests() else 1)