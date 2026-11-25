from app.rag.workflow import ask

TEST_QUERIES = [
    {
        "name": "Known authentication incident",
        "question": "Users are getting 401 responses after the latest deployment, but login itself succeeds. What should I investigate?",
        "expected": "sufficient",
    },
    {
        "name": "Known database issue",
        "question": "Several services are experiencing high latency and database connection usage is increasing. What could be happening?",
        "expected": "sufficient",
    },
    {
        "name": "Redis upgrade",
        "question": "Our Redis version was upgraded recently. Are there known issues with this release?",
        "expected": "requiring external knowledge",
    },
    {
        "name": "JWT library update",
        "question": "Has the latest JWT library version changed token validation behavior?",
        "expected": "requiring external knowledge",
    },
    {
        "name": "Out of domain",
        "question": "Why is my computer slow?",
        "expected": "insufficient",
    },
    {
        "name": "General knowledge",
        "question": "What is the capital of France?",
        "expected": "insufficient",
    },
    {
        "name": "Cooking",
        "question": "How do I cook pasta?",
        "expected": "insufficient",
    },
    {
        "name": "Weather",
        "question": "What is the weather today?",
        "expected": "insufficient",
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

        print("\nANSWER:")
        print(result["answer"])

        print("\nSOURCES:")
        for source in result["sources"]:
            print(source)

        print("\nKB EVIDENCE:")
        print(result["kb_evidence"])


if __name__ == "__main__":
    main()
