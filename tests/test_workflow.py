from app.rag.workflow import ask


def main():
    question = (
        "Users are getting 401 responses after the latest "
        "deployment, but login itself succeeds. "
        "What should I investigate?"
    )

    result = ask(question)

    print("\nQUESTION")
    print("=" * 80)
    print(result["question"])

    print("\nANSWER")
    print("=" * 80)
    print(result["answer"])

    print("\nSOURCES")
    print("=" * 80)

    for source in result["sources"]:
        print(source)


if __name__ == "__main__":
    main()
