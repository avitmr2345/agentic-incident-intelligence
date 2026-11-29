from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Header
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.rag.workflow import ask
from app.rag.vectorstore import add_documents
from app.services.ingestion import load_file, chunk_documents, SUPPORTED

router = APIRouter(prefix="/api", tags=["Investigation"])
settings = get_settings()

# ======================== REQUEST & RESPONSE MODEL ========================


class InvestigationRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=5,
        description="Technical incident or engineering question to investigate.",
    )


class InvestigationResponse(BaseModel):
    question: str
    answer: str
    citations: list
    kb_evidence: str
    web_evidence: str
    rewritten_question: str
    retry_count: int
    query_scope: str
    selected_path: str
    evidence_sources: list


# ======================== HEALTH CHECK ========================


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
    }


# ======================== INVESTIGATION ========================


@router.post(
    "/investigate",
    response_model=InvestigationResponse,
)
def investigate(request: InvestigationRequest):
    try:
        result = ask(request.question)

        return InvestigationResponse(
            question=result["question"],
            answer=result["answer"],
            citations=result.get("citations", []),
            kb_evidence=result.get("kb_evidence", ""),
            rewritten_question=result.get("rewritten_question", ""),
            retry_count=result.get("retry_count", 0),
            query_scope=result.get("query_scope", ""),
            web_evidence=result.get("web_evidence", ""),
            selected_path=result.get("selected_path", ""),
            evidence_sources=result.get("evidence_sources", []),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Investigation failed. Please try again.",
        ) from exc


# ======================== DOCUMENT INGESTION ========================


@router.post("/ingest")
async def ingest(
    file: UploadFile = File(...),
    x_admin_key: str = Header(default=""),
):
    if not settings.admin_api_key:
        raise HTTPException(status_code=500, detail="Admin API key is not configured.")

    if x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid admin key")

    # Step 1: Validate admin key
    if x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid admin key")

    # Step 2: Validate file extension
    suffix = Path(file.filename or "").suffix.lower()

    if suffix not in SUPPORTED:
        raise HTTPException(
            status_code=400, detail=f"Supported: {', '.join(sorted(SUPPORTED))}"
        )

    # Step 3: Save uploaded file
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest = upload_dir / Path(file.filename).name

    try:
        content = await file.read()

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        dest.write_bytes(content)

        # Step 4: Extract document content

        docs = load_file(dest)

        if not docs:
            raise HTTPException(
                status_code=400, detail="No content could be extracted from the file"
            )

        # Step 5: Split documents into chunks

        chunks = chunk_documents(docs)

        if not chunks:
            raise HTTPException(
                status_code=400, detail="No document chunks were generated"
            )

        # Step 6: Store chunks in vector database

        ids = add_documents(chunks)

        # Step 7: Return ingestion information

        return {
            "message": "Document indexed successfully",
            "file": dest.name,
            "documents_extracted": len(docs),
            "chunks": len(chunks),
            "ids_created": len(ids),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Document ingestion failed: {type(exc).__name__}",
        ) from exc

    finally:
        await file.close()
