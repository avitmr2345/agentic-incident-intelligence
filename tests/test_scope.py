from app.rag.workflow import ask

TEST_QUERIES = [
    {
        "name": "Known authentication incident",
        "question": "Users are getting 401 responses after the latest deployment, but login itself succeeds. What should I investigate?",
        "expected_scope": "in_scope",
    },
    {
        "name": "Known database issue",
        "question": "Several services are experiencing high latency and database connection usage is increasing. What could be happening?",
        "expected_scope": "in_scope",
    },
    {
        "name": "Out of domain - cooking",
        "question": "How to cook noodles in a microwave?",
        "expected_scope": "out_of_scope",
    },
    {
        "name": "Out of domain - computer",
        "question": "Why is my computer slow?",
        "expected_scope": "out_of_scope",
    },
    {
        "name": "Out of domain - general knowledge",
        "question": "What is the capital of France?",
        "expected_scope": "out_of_scope",
    },
    {
        "name": "Out of domain - weather",
        "question": "What is the weather today?",
        "expected_scope": "out_of_scope",
    },
]


def main():
    for test in TEST_QUERIES:
        print("\n" + "=" * 100)
        print(test["name"])
        print("=" * 100)

        print("QUESTION:")
        print(test["question"])

        result = ask(test["question"])

        print("\nQUERY SCOPE:")
        print(result["query_scope"])

        print("\nREWRITTEN QUERY:")
        print(result["rewritten_question"])

        print("\nRETRY COUNT:")
        print(result["retry_count"])

        print("\nKB EVIDENCE:")
        print(result["kb_evidence"])

        print("\nANSWER:")
        print(result["answer"])

        print("\nSOURCES:")
        for source in result["sources"]:
            print(source)

        print("\nEXPECTED SCOPE:")
        print(test["expected_scope"])

        if result["query_scope"] == test["expected_scope"]:
            print("SCOPE TEST: PASS")
        else:
            print("SCOPE TEST: FAIL")


if __name__ == "__main__":
    main()
