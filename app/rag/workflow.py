from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.core.config import get_settings
from app.rag.vectorstore import get_retriever

settings = get_settings()

_llm = None


def llm():
    global _llm

    if _llm is None:
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is missing")

        _llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0,
            google_api_key=settings.gemini_api_key,
        )

    return _llm


prompt = ChatPromptTemplate.from_template("""
    You are an Incident Investigation Assistant.

    Answer the user's incident question using ONLY
    the provided internal knowledge-base context.

    If the context does not contain enough information
    to answer the question, clearly state that the
    available knowledge-base evidence is insufficient.

    Do not invent:
    - services
    - root causes
    - configuration values
    - commands
    - incidents
    - remediation steps

    Give a clear and technically useful answer.

    Internal Knowledge Base:
    {context}

    User Incident:
    {question}

    Answer:
""")


def retrieve(question: str):
    retriever = get_retriever()
    return retriever.invoke(question)


def build_context(documents):
    parts = []

    for document in documents:
        source = document.metadata.get("source", "Unknown")

        parts.append(f"""
            Source: {source}
            Content: {document.page_content}
        """)

    return "\n---\n".join(parts)


def generate_answer(question: str, documents):
    context = build_context(documents)

    messages = prompt.invoke(
        {
            "question": question,
            "context": context,
        }
    )

    response = llm().invoke(messages)

    return response.content


def ask(question: str):
    documents = retrieve(question)

    if not documents:
        return {
            "question": question,
            "answer": ("No relevant knowledge-base documents " "were retrieved."),
            "sources": [],
        }

    answer = generate_answer(question, documents)

    sources = []
    seen = set()

    for document in documents:
        source = document.metadata.get("source", "Unknown")

        if source not in seen:
            seen.add(source)

            sources.append(
                {
                    "source": source,
                    "type": "private_kb",
                }
            )

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
    }
