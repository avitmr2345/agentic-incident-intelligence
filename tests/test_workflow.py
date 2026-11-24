from app.rag.workflow import ask


def main():

    TEST_QUERIES = [
        "Users are getting 401 responses after the latest deployment, but login itself succeeds. What should I investigate?",
        "Order creation is returning 503 errors and payment requests are timing out. What should I investigate first?",
        "Several services are experiencing high latency and database connection usage is increasing. What could be happening?",
        "The product catalog became slow after Redis started failing. Why could Redis failure increase database load?",
        "Notifications are delayed and the queue is continuously growing. How should this incident be investigated?",
        "An API endpoint started returning 500 errors after a deployment. What should I investigate?",
        "A production service is experiencing increasing latency. Which components should I investigate first?",
        "Have we experienced an authentication failure after a deployment before?",
        "What is the recommended procedure for investigating a production service outage?",
        "Why is my computer slow?",
    ]

    for query in TEST_QUERIES:

        result = ask(query)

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
