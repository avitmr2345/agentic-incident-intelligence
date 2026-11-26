from app.rag.workflow import ask

TEST_QUERIES = [
    {
        "name": "Known authentication incident",
        "question": "Users are getting 401 responses after the latest deployment, but login itself succeeds. What should I investigate?",
    },
    {
        "name": "Known database issue",
        "question": "Several services are experiencing high latency and database connection usage is increasing. What could be happening?",
    },
    {
        "name": "Out of Scope",
        "question": "How to cook noodles in a microwave?",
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


if __name__ == "__main__":
    main()
