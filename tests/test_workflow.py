from dotenv import load_dotenv
from app.rag.workflow import ask

load_dotenv(override=True)

TEST_CASES = [
    {
        "name": "Known authentication incident",
        "question": (
            "Users are getting 401 responses after the latest deployment, "
            "but login itself succeeds. What should we investigate?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "Database connection incident",
        "question": (
            "Our order service is returning 503 errors because database "
            "connections are timing out. What should we check?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "Redis latest release",
        "question": (
            "We are planning to upgrade our production Redis deployment "
            "to the latest stable release. What are the latest breaking "
            "changes, compatibility concerns, and security advisories "
            "we should review?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "PostgreSQL security",
        "question": (
            "Are there any recently disclosed PostgreSQL security "
            "vulnerabilities that could affect production deployments? "
            "What versions are affected and what patches are recommended?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "JWT security update",
        "question": (
            "Have recent releases of popular Python JWT libraries "
            "introduced security fixes or changes to token validation "
            "behavior that could affect production authentication services?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "Nginx release changes",
        "question": (
            "What are the latest Nginx stable release changes and known "
            "compatibility issues that should be considered before "
            "upgrading a production reverse proxy?"
        ),
        "expected_scope": "in_scope",
    },
    {
        "name": "General knowledge",
        "question": "What is the capital of France?",
        "expected_scope": "out_of_scope",
    },
    {
        "name": "Unrelated personal computer question",
        "question": "Why is my personal computer running slowly?",
        "expected_scope": "out_of_scope",
    },
]


def run_test(case):
    result = ask(case["question"])

    assert isinstance(
        result, dict
    ), f"{case['name']}: ask() did not return a dictionary"

    assert result.get("query_scope") == case["expected_scope"], (
        f"{case['name']}: expected scope "
        f"{case['expected_scope']}, "
        f"got {result.get('query_scope')}"
    )

    assert result.get("answer"), f"{case['name']}: no final answer was generated"

    return result


def print_result(case, result):
    print("\n" + "=" * 90)
    print(f"TEST: {case['name']}")
    print("=" * 90)

    print(f"\nQuestion:")
    print(case["question"])

    print(f"\nScope:")
    print(result.get("query_scope"))

    print(f"KB Evidence:")
    print(result.get("kb_evidence"))

    print(f"Web Evidence:")
    print(result.get("web_evidence"))

    print(f"Retry Count:")
    print(result.get("retry_count"))

    print(f"Rewritten Query:")
    print(result.get("rewritten_question"))

    print("\nSELECTED PATH:")
    print(result["selected_path"])

    print("\nEVIDENCE SOURCES:")
    print(result["evidence_sources"])

    print(f"\nCitations:")
    for citation in result.get("citations", []):
        print(f"- {citation}")

    print(f"\nAnswer:")
    print(result.get("answer", ""))


def main():
    passed = 0
    failed = 0

    print("\n")
    print("=" * 90)
    print("AGENTIC INCIDENT INTELLIGENCE - END-TO-END WORKFLOW TEST")
    print("=" * 90)

    for case in TEST_CASES:
        try:
            result = run_test(case)

            print_result(case, result)

            print("\nSTATUS: PASS")
            passed += 1

        except Exception as exc:
            print("\nSTATUS: FAIL")
            print(f"Error: {type(exc).__name__}: {exc}")
            failed += 1

    print("\n")
    print("=" * 90)
    print("TEST SUMMARY")
    print("=" * 90)

    print(f"Total tests : {len(TEST_CASES)}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")

    if failed == 0:
        print("\nALL END-TO-END TESTS PASSED")
    else:
        print("\nSOME END-TO-END TESTS FAILED")


if __name__ == "__main__":
    main()
