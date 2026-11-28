from typing import TypedDict


class AgentState(TypedDict):
    question: str
    kb_docs: list
    answer: str
    citations: list
    kb_evidence: str
    rewritten_question: str
    retry_count: int
    query_scope: str
    web_results: list
    web_evidence: str
    selected_path: str
    evidence_sources: list
