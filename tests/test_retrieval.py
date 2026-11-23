from app.rag.vectorstore import get_retriever

TEST_QUERIES = [
    "Users are getting 401 responses after the latest deployment, but login itself succeeds. What should I investigate?",
    "Order creation is returning 503 errors and payment requests are timing out. What should I investigate first?",
    "Several services are experiencing high latency and database connection usage is increasing. What could be happening?",
]


def main():
    retriever = get_retriever()

    for query in TEST_QUERIES:
        print("\n" + "=" * 100)
        print("QUERY:")
        print(query)
        print("=" * 100)

        documents = retriever.invoke(query)

        for index, document in enumerate(documents, start=1):
            print(f"\nRESULT {index}")
            print("-" * 80)

            print("Source:", document.metadata.get("source"))

            print("\nContent:")
            print(document.page_content[:1200])


if __name__ == "__main__":
    main()
