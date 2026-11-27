from app.rag.workflow import ask

TEST_QUERIES = [
    # Known internal incidents - Expected: KB retrieval
    {
        "name": "Known authentication incident",
        "question": (
            "Users are getting 401 responses after the latest "
            "deployment, but login itself succeeds. "
            "What should I investigate?"
        ),
        "expected": "KB retrieval",
    },
    {
        "name": "Known database connection issue",
        "question": (
            "Several services are experiencing high latency "
            "and database connection usage is increasing. "
            "What could be happening?"
        ),
        "expected": "KB retrieval",
    },
    # External technical knowledge - Expected: Tavily
    {
        "name": "Redis latest release information",
        "question": (
            "We are planning to upgrade our production Redis "
            "deployment to the latest stable release. What are "
            "the latest breaking changes, compatibility concerns, "
            "and security advisories we should review?"
        ),
        "expected": "Web retrieval",
    },
    {
        "name": "PostgreSQL latest security advisories",
        "question": (
            "Are there any recently disclosed PostgreSQL security "
            "vulnerabilities that could affect production "
            "deployments? What versions are affected and what "
            "patches are recommended?"
        ),
        "expected": "Web retrieval",
    },
    {
        "name": "JWT library security update",
        "question": (
            "Have recent releases of popular Python JWT libraries "
            "introduced security fixes or changes to token "
            "validation behavior that could affect production "
            "authentication services?"
        ),
        "expected": "Web retrieval",
    },
    {
        "name": "Nginx recent release changes",
        "question": (
            "What are the latest Nginx stable release changes "
            "and known compatibility issues that should be "
            "considered before upgrading a production reverse proxy?"
        ),
        "expected": "Web retrieval",
    },
    # Out-of-scope questions - Expected: Rejection
    {
        "name": "General knowledge",
        "question": "What is the capital of France?",
        "expected": "Out of scope",
    },
    {
        "name": "Unrelated personal computer question",
        "question": "Why is my personal computer running slowly?",
        "expected": "Out of scope",
    },
]


def main():
    for index, test in enumerate(TEST_QUERIES, start=1):
        print("\n" + "=" * 100)
        print(f"TEST {index}: {test['name']}")
        print("=" * 100)

        print("\nQUESTION:")
        print(test["question"])

        result = ask(test["question"])

        print("\nEXPECTED BEHAVIOR:")
        print(test["expected"])

        print("\nQUERY SCOPE:")
        print(result["query_scope"])

        print("\nREWRITTEN QUERY:")
        print(result["rewritten_question"])

        print("\nRETRY COUNT:")
        print(result["retry_count"])

        print("\nKB EVIDENCE:")
        print(result["kb_evidence"])

        print("\nWEB EVIDENCE:")
        print(result["web_evidence"])

        print("\nANSWER:")
        print(result["answer"])

        print("\nSOURCES:")
        for source in result["sources"]:
            print(source)


if __name__ == "__main__":
    main()
