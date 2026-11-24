from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, START, END
from app.rag.state import AgentState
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


def retrieve_kb(state: AgentState):
    question = state["question"]

    retriever = get_retriever()
    documents = retriever.invoke(question)

    return {
        "kb_docs": documents,
    }


def build_context(documents):
    parts = []

    for document in documents:
        source = document.metadata.get("source", "Unknown")

        parts.append(f"""
            Source: {source}
            Content: {document.page_content}
        """)

    return "\n---\n".join(parts)


def extract_citations(documents):
    citations = []
    seen = set()

    for document in documents:
        source = document.metadata.get("source", "Unknown")

        if source not in seen:
            seen.add(source)

            citations.append(
                {
                    "source": source,
                    "type": "private_kb",
                }
            )

    return citations


def generate_from_kb(state: AgentState):
    question = state["question"]
    documents = state["kb_docs"]

    if not documents:
        return {
            "answer": ("No relevant knowledge-base documents " "were retrieved."),
            "citations": [],
        }

    context = build_context(documents)

    messages = prompt.invoke(
        {
            "question": question,
            "context": context,
        }
    )

    response = llm().invoke(messages)

    citations = extract_citations(documents)

    return {
        "answer": response.content,
        "citations": citations,
    }


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("retrieve_kb", retrieve_kb)
    graph.add_node("generate_from_kb", generate_from_kb)

    graph.add_edge(START, "retrieve_kb")
    graph.add_edge("retrieve_kb", "generate_from_kb")
    graph.add_edge("generate_from_kb", END)

    return graph.compile()


graph = build_graph()


def ask(question: str):
    initial_state = {
        "question": question,
        "kb_docs": [],
        "answer": "",
        "citations": [],
    }

    result = graph.invoke(initial_state)

    return {
        "question": result["question"],
        "answer": result["answer"],
        "sources": result["citations"],
    }
