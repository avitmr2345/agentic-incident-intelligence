from pathlib import Path
from app.core.config import get_settings
from app.services.ingestion import load_file, chunk_documents
from app.rag.vectorstore import add_documents

settings = get_settings()

folder = Path(settings.knowledge_base_dir)
if not folder.exists():
    raise RuntimeError(f"Knowledge base directory does not exist: {folder}")

# Recursively find all supported knowledge-base files
files = [
    path
    for path in folder.rglob("*")
    if path.is_file() and path.suffix.lower() in {".md", ".txt", ".pdf", ".docx"}
]
if not files:
    raise RuntimeError(f"No supported knowledge-base files found in {folder}")

all_docs = []

for path in files:
    print(f"Loading: {path}")
    docs = load_file(path)
    all_docs.extend(docs)

chunks = chunk_documents(all_docs)
ids = add_documents(chunks)

print(f"Indexed {len(files)} files " f"-> {len(ids)} Pinecone vectors")
