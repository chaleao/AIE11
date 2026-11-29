from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from langchain_openai import OpenAIEmbeddings

EMBEDDING_MODEL = "text-embedding-3-small"
QDRANT_PATH = "qdrant_storage"

embedding_model = OpenAIEmbeddings(model = EMBEDDING_MODEL)

def store(chunks, collection_name):
    client = QdrantClient(path=str(QDRANT_PATH))

    #if you change the corpus or embedding model, it creates a new collection for that. 
    model_collection = f"{collection_name}-{EMBEDDING_MODEL}"
    
    if not client.collection_exists(model_collection):
        #Weirdly this is the only way to know how many dimensions a embedding model has. No helper function or metadata to read from
        embedding_dimensions_len = len(embedding_model.embed_query("test"))
        client.create_collection(
             model_collection, 
            vectors_config = VectorParams(size=embedding_dimensions_len, distance=Distance.COSINE)
        )

    store = QdrantVectorStore(
        client = client, 
        collection_name = model_collection,
        embedding = embedding_model,
    )

    if client.count(model_collection).count == 0:
        store.add_documents(chunks)

    return store

def retrieve(vector_db, k):
    return vector_db.as_retriever(search_kwargs={"k": k})

