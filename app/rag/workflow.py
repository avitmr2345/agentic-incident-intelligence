from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_tavily import TavilySearch
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from app.rag.state import AgentState
from app.core.config import get_settings
from app.rag.vectorstore import get_retriever

settings = get_settings()

_llm = None
_tavily = None


def llm():
    global _llm

    if _llm is None:
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is missing")

        _llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
        )

    return _llm


def tavily():
    global _tavily

    if _tavily is None:
        if not settings.tavily_api_key:
            raise RuntimeError("TAVILY_API_KEY is missing")

        _tavily = TavilySearch(
            tavily_api_key=settings.tavily_api_key,
            max_results=5,
            topic="general",
        )

    return _tavily


answer_prompt = ChatPromptTemplate.from_template("""
    You are an Incident Investigation Assistant.

    Answer the user's incident question using ONLY    the provided evidence.

    Evidence may come from:
    - the internal knowledge base
    - approved external web sources

    Your response must contain exactly these sections:

    Assessment:
    Give a concise assessment based only on the evidence.

    Evidence:
    List the important evidence that supports the assessment.
    Clearly identify whether each item comes from the internal
    knowledge base or external web evidence.

    Recommended Actions:
    Give practical investigation or remediation actions ONLY when
    they are supported by the provided evidence.

    If the evidence does not support a specific action, do not invent one.

    Evidence Status:
    State whether the available evidence is sufficient and whether
    the answer relied on the internal knowledge base, external web
    sources, or both.

    Important rules:

    - Do not invent services.
    - Do not invent root causes.
    - Do not invent configuration values.
    - Do not invent commands.
    - Do not invent incidents.
    - Do not invent remediation steps.
    - Do not invent external facts.
    - Clearly distinguish evidence from inference.
    - If something is an inference, explicitly label it as an inference.
    - If evidence is insufficient, clearly say so.

    Internal Knowledge Base:
    {kb_context}

    External Web Evidence:
    {web_context}

    User Incident:
    {question}

    Answer:
""")


scope_prompt = ChatPromptTemplate.from_template("""
    You are the scope classifier for an internal
    incident investigation assistant.

    Determine whether the user's question is related
    to investigating, diagnosing, troubleshooting,
    or resolving a software engineering, application,
    API, database, infrastructure, deployment,
    monitoring, reliability, or production incident.

    Return ONLY one word:

    IN_SCOPE

    or

    OUT_OF_SCOPE

    Examples of IN_SCOPE:
    - API returning 401 errors after deployment
    - Database connections are increasing
    - Production latency suddenly increased
    - Redis failures are causing slow requests
    - A deployment caused 500 responses
    - Message queues are growing unexpectedly
    - How should I investigate a production outage?

    Examples of OUT_OF_SCOPE:
    - What is the capital of France?
    - How do I cook pasta?
    - What is the weather today?
    - Why is my personal computer slow?
    - Write me a poem
    - Explain a general programming concept unrelated to investigating an incident

    Important:
    Classify based on the user's question itself.
    Do not use the knowledge base to make this decision.

    User Question:
    {question}

    Classification:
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
    - the documents are too generic
    - the documents do not contain enough evidence
    - the evidence cannot support a useful answer

    Do not decide based on whether the question is easy.
    Decide based on whether the provided documents contain
    relevant evidence for this specific question.

    User Question:
    {question}

    Knowledge Base Evidence:
    {context}

    Decision:
""")


rewrite_prompt = ChatPromptTemplate.from_template("""
    You are an incident investigation query-rewriting assistant.

    Rewrite the user's incident question into a clearer,
    more specific retrieval query for an internal technical
    knowledge base.

    Preserve the original technical meaning.

    Focus on:
    - service names
    - symptoms
    - HTTP status codes
    - deployment events
    - infrastructure components
    - database or cache behavior
    - relevant operational terminology

    Do not invent technical facts that are not present
    in the original question.

    Return ONLY the rewritten query.

    Original Question:
    {question}

    Rewritten Query:
""")


web_grade_prompt = ChatPromptTemplate.from_template("""
    You are evaluating external web evidence for an
    incident investigation system.

    Determine whether the provided web search results
    contain enough reliable and relevant information
    to help answer the user's incident question.

    Return ONLY one word:

    SUFFICIENT

    or

    INSUFFICIENT

    Use SUFFICIENT only when the web results contain
    directly relevant technical evidence.

    Use INSUFFICIENT when:
    - the results are unrelated
    - the results are too generic
    - the results do not provide useful technical evidence
    - the sources do not support a reliable answer

    Do not assume that search results are correct merely
    because they exist.

    User Question:
    {question}

    Web Evidence:
    {context}

    Decision:
""")


# ======================== HELPERS ========================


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


def build_web_context(results):
    parts = []

    for result in results:
        title = result.get("title", "Unknown")
        url = result.get("url", "Unknown")
        content = result.get("content", "")

        parts.append(f"""
            Title: {title}
            URL: {url}
            Content: {content}
        """)

    return "\n---\n".join(parts)


def extract_web_citations(results):
    citations = []
    seen = set()

    for result in results:
        url = result.get("url")

        if not url or url in seen:
            continue

        seen.add(url)

        citations.append(
            {
                "source": url,
                "title": result.get("title", "Unknown"),
                "type": "web",
            }
        )

    return citations


# ======================== SCOPE CLASSIFICATION ========================


def classify_scope(state: AgentState):
    question = state["question"]

    messages = scope_prompt.invoke(
        {
            "question": question,
        }
    )

    response = llm().invoke(messages)

    decision = extract_text(response).strip().upper()

    if decision == "IN_SCOPE":
        scope = "in_scope"
    else:
        scope = "out_of_scope"

    return {
        "query_scope": scope,
    }


def route_after_scope(state: AgentState):
    if state["query_scope"] == "in_scope":
        return "in_scope"

    return "out_of_scope"


def out_of_scope_response(state: AgentState):
    return {
        "answer": (
            "Assessment:\n"
            "This question is outside the scope of the incident investigation system.\n\n"
            "Evidence:\n"
            "The system is designed for software, application, API, database, infrastructure, deployment, monitoring, reliability, and production incident investigation.\n\n"
            "Recommended Actions:\n"
            "Please provide a software or infrastructure incident that requires investigation.\n\n"
            "Evidence Status:\n"
            "No incident investigation was performed."
        ),
        "citations": [],
        "selected_path": "out_of_scope",
        "evidence_sources": [],
    }


# ======================== INTERNAL KB RETRIEVAL ========================


def retrieve_kb(state: AgentState):
    question = state["question"]

    query = state.get("rewritten_question") or question

    retriever = get_retriever()

    documents = retriever.invoke(query)

    return {
        "kb_docs": documents,
    }


# ======================== KB EVIDENCE GRADING ========================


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


def route_after_grading_with_retry(state: AgentState):
    if state["kb_evidence"] == "sufficient":
        return "sufficient"

    if state["retry_count"] < 1:
        return "retry_available"

    return "retry_exhausted"


# ======================== QUERY REWRITE ========================


def rewrite_query(state: AgentState):
    question = state["question"]

    messages = rewrite_prompt.invoke(
        {
            "question": question,
        }
    )

    response = llm().invoke(messages)

    rewritten = extract_text(response).strip()

    return {
        "rewritten_question": rewritten,
    }


def increment_retry(state: AgentState):
    return {
        "retry_count": state["retry_count"] + 1,
    }


# ======================== KB ANSWER ========================


def generate_from_kb(state: AgentState):
    question = state["question"]
    documents = state["kb_docs"]

    if not documents:
        return {
            "answer": (
                "Assessment:\n"
                "No relevant internal knowledge-base documents were retrieved.\n\n"
                "Evidence:\n"
                "No usable internal evidence was available.\n\n"
                "Recommended Actions:\n"
                "No evidence-based action can be recommended.\n\n"
                "Evidence Status:\n"
                "Insufficient internal evidence."
            ),
            "citations": [],
            "selected_path": "kb",
            "evidence_sources": [],
        }

    context = build_context(documents)

    messages = answer_prompt.invoke(
        {
            "question": question,
            "kb_context": context,
            "web_context": "No external web evidence was used.",
        }
    )

    response = llm().invoke(messages)

    citations = extract_citations(documents)

    return {
        "answer": extract_text(response),
        "citations": citations,
        "selected_path": "kb",
        "evidence_sources": ["private_kb"],
    }


# ======================== WEB SEARCH ========================


def search_web(state: AgentState):
    question = state["question"]

    query = state.get("rewritten_question") or question

    response = tavily().invoke(
        {
            "query": query,
        }
    )

    if isinstance(response, dict):
        results = response.get("results", [])
    else:
        results = []

    return {
        "web_results": results,
    }


# ======================== WEB EVIDENCE GRADING ========================


def grade_web(state: AgentState):
    question = state["question"]
    results = state["web_results"]

    if not results:
        return {
            "web_evidence": "insufficient",
        }

    context = build_web_context(results)

    messages = web_grade_prompt.invoke(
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
        "web_evidence": evidence,
    }


def route_after_web_grading(state: AgentState):
    if state["web_evidence"] == "sufficient":
        return "sufficient"

    return "insufficient"


# ======================== WEB ANSWER ========================


def generate_from_web(state: AgentState):
    question = state["question"]
    kb_documents = state["kb_docs"]
    web_results = state["web_results"]

    kb_context = build_context(kb_documents)
    web_context = build_web_context(web_results)

    messages = answer_prompt.invoke(
        {
            "question": question,
            "kb_context": (
                kb_context
                if kb_context
                else "No sufficient internal KB evidence was available."
            ),
            "web_context": web_context,
        }
    )

    response = llm().invoke(messages)

    citations = extract_citations(kb_documents)
    citations.extend(extract_web_citations(web_results))

    evidence_sources = []

    if kb_documents:
        evidence_sources.append("private_kb")

    if web_results:
        evidence_sources.append("web")

    return {
        "answer": extract_text(response),
        "citations": citations,
        "selected_path": "web",
        "evidence_sources": evidence_sources,
    }


# ======================== INSUFFICIENT WEB EVIDENCE ========================


def insufficient_web_evidence(state: AgentState):
    citations = extract_citations(state["kb_docs"])
    citations.extend(extract_web_citations(state["web_results"]))

    return {
        "answer": (
            "Assessment:\n"
            "The available evidence was insufficient to reliably "
            "answer this incident question.\n\n"
            "Evidence:\n"
            "The internal knowledge base and external search results "
            "did not provide enough reliable evidence.\n\n"
            "Recommended Actions:\n"
            "No specific remediation should be recommended without "
            "stronger evidence.\n\n"
            "Evidence Status:\n"
            "Insufficient evidence after internal retrieval, "
            "query rewriting, retry, and external search."
        ),
        "citations": citations,
        "selected_path": "insufficient",
        "evidence_sources": [
            "private_kb",
            "web",
        ],
    }


# ======================== GRAPH ========================


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("classify_scope", classify_scope)
    graph.add_node("out_of_scope_response", out_of_scope_response)
    graph.add_node("retrieve_kb", retrieve_kb)
    graph.add_node("grade_kb", grade_kb)
    graph.add_node("generate_from_kb", generate_from_kb)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("increment_retry", increment_retry)
    graph.add_node("search_web", search_web)
    graph.add_node("grade_web", grade_web)
    graph.add_node("generate_from_web", generate_from_web)
    graph.add_node("insufficient_web_evidence", insufficient_web_evidence)

    graph.add_edge(START, "classify_scope")

    graph.add_conditional_edges(
        "classify_scope",
        route_after_scope,
        {
            "in_scope": "retrieve_kb",
            "out_of_scope": "out_of_scope_response",
        },
    )

    graph.add_edge(
        "out_of_scope_response",
        END,
    )

    graph.add_edge("retrieve_kb", "grade_kb")

    graph.add_conditional_edges(
        "grade_kb",
        route_after_grading_with_retry,
        {
            "sufficient": "generate_from_kb",
            "retry_available": "rewrite_query",
            "retry_exhausted": "search_web",
        },
    )

    graph.add_edge("rewrite_query", "increment_retry")
    graph.add_edge("increment_retry", "retrieve_kb")

    graph.add_edge("generate_from_kb", END)
    graph.add_edge(
        "search_web",
        "grade_web",
    )

    graph.add_conditional_edges(
        "grade_web",
        route_after_web_grading,
        {
            "sufficient": "generate_from_web",
            "insufficient": "insufficient_web_evidence",
        },
    )

    graph.add_edge(
        "generate_from_web",
        END,
    )

    graph.add_edge(
        "insufficient_web_evidence",
        END,
    )

    return graph.compile()


graph = build_graph()


@traceable(name="incident_investigation")
def ask(question: str):
    initial_state = {
        "question": question,
        "kb_docs": [],
        "answer": "",
        "citations": [],
        "kb_evidence": "",
        "rewritten_question": "",
        "retry_count": 0,
        "query_scope": "",
        "web_results": [],
        "web_evidence": "",
        "selected_path": "",
        "evidence_sources": [],
    }

    result = graph.invoke(initial_state)

    return {
        "question": result["question"],
        "answer": result["answer"],
        "citations": result["citations"],
        "kb_evidence": result["kb_evidence"],
        "rewritten_question": result["rewritten_question"],
        "retry_count": result["retry_count"],
        "query_scope": result["query_scope"],
        "web_evidence": result["web_evidence"],
        "selected_path": result["selected_path"],
        "evidence_sources": result["evidence_sources"],
    }


if __name__ == "__main__":
    print("\n===== LANGGRAPH WORKFLOW =====\n")
    image_data = graph.get_graph().draw_mermaid_png()

    with open("langgraph_flow.png", "wb") as f:
        f.write(image_data)

    print("Graph saved as langgraph_flow.png")
