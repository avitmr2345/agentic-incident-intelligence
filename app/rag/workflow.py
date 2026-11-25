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


grade_prompt = ChatPromptTemplate.from_template("""
    You are evaluating evidence for an incident investigation system.

    Determine whether the provided internal knowledge-base documents
    contain enough relevant information to help answer the user's question.

    Return ONLY one word:

    SUFFICIENT

    or

    INSUFFICIENT

    Use SUFFICIENT when the documents contain directly relevant
    technical evidence that can support a useful answer.

    Use INSUFFICIENT when:
    - the documents are unrelated to the question
    - the documents are too generic to answer the question
    - the documents do not contain enough evidence
    - the question is outside the incident investigation domain

    Do not decide based on whether the question is easy.
    Decide based on whether the provided documents contain
    relevant evidence for this specific question.

    User Question:
    {question}

    Knowledge Base Evidence:
    {context}

    Decision:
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


def extract_text(response):
    content = response.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []

        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text":
                    text_parts.append(item.get("text", ""))

            elif isinstance(item, str):
                text_parts.append(item)

        return " ".join(text_parts)

    return str(content)


def grade_kb(state: AgentState):
    question = state["question"]
    documents = state["kb_docs"]

    if not documents:
        return {
            "kb_evidence": "insufficient",
        }

    context = build_context(documents)

    messages = grade_prompt.invoke(
        {
            "question": question,
            "context": context,
        }
    )

    response = llm().invoke(messages)

    decision = extract_text(response).strip().upper()

    if decision == "SUFFICIENT":
        evidence = "sufficient"
    else:
        evidence = "insufficient"

    return {
        "kb_evidence": evidence,
    }


def route_after_grading(state: AgentState):
    if state["kb_evidence"] == "sufficient":
        return "generate_from_kb"

    return "insufficient"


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
        "answer": extract_text(response),
        "citations": citations,
    }


def insufficient_kb_evidence(state: AgentState):
    return {
        "answer": (
            "The available internal knowledge-base evidence "
            "is insufficient to answer this incident question reliably."
        ),
        "citations": extract_citations(state["kb_docs"]),
    }


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("retrieve_kb", retrieve_kb)
    graph.add_node("grade_kb", grade_kb)
    graph.add_node("generate_from_kb", generate_from_kb)
    graph.add_node("insufficient_kb_evidence", insufficient_kb_evidence)

    graph.add_edge(START, "retrieve_kb")
    graph.add_edge("retrieve_kb", "grade_kb")

    graph.add_conditional_edges(
        "grade_kb",
        route_after_grading,
        {
            "generate_from_kb": "generate_from_kb",
            "insufficient": "insufficient_kb_evidence",
        },
    )

    graph.add_edge("generate_from_kb", END)
    graph.add_edge("insufficient_kb_evidence", END)

    return graph.compile()


graph = build_graph()


def ask(question: str):
    initial_state = {
        "question": question,
        "kb_docs": [],
        "answer": "",
        "citations": [],
        "kb_evidence": "",
    }

    result = graph.invoke(initial_state)

    return {
        "question": result["question"],
        "answer": result["answer"],
        "sources": result["citations"],
        "kb_evidence": result["kb_evidence"],
    }


if __name__ == "__main__":
    print("\n===== LANGGRAPH WORKFLOW =====\n")
    image_data = graph.get_graph().draw_mermaid_png()

    with open("langgraph_flow.png", "wb") as f:
        f.write(image_data)

    print("Graph saved as langgraph_flow.png")
