from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

def split(path):
     documents = TextLoader(path).load()

     text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
     chunks = text_splitter.split_documents(documents)

     for i, chunk in enumerate(chunks):
          chunk.metadata["chunk_id"] = i
     
     print(f"Loaded {len(documents)} document(s), split into {len(chunks)} chunks")
     print("-" * 50)
     print(chunks[0].page_content[:300] + "...")

     return chunks