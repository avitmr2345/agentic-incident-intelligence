import os
from dotenv import load_dotenv

load_dotenv(override=True)

print("LANGSMITH_TRACING:", os.getenv("LANGSMITH_TRACING"))
print("LANGSMITH_API_KEY SET:", bool(os.getenv("LANGSMITH_API_KEY")))
print("LANGSMITH_PROJECT:", os.getenv("LANGSMITH_PROJECT"))

from langsmith import Client, traceable

client = Client()


@traceable(name="connection_test")
def test_trace():
    return {"message": "LangSmith connection test successful"}


if __name__ == "__main__":
    print("\nRunning trace test...\n")

    result = test_trace()

    print("Result:", result)

    print("\nTesting LangSmith API connection...\n")

    try:
        projects = list(client.list_projects())
        print(f"Successfully connected to LangSmith.")
        print(f"Projects visible to this API key: {len(projects)}")

        for project in projects[:10]:
            print("-", project.name)

    except Exception as exc:
        print("LangSmith connection failed:")
        print(type(exc).__name__)
        print(exc)
