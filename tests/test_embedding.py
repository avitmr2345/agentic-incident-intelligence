from app.rag.vectorstore import get_embeddings

embeddings = get_embeddings()

vector = embeddings.embed_query("Why are users receiving HTTP 401 errors?")

print("Embedding dimension:", len(vector))
print("First 5 values:", vector[:5])
