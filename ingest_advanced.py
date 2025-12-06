import json
import os
from typing import List, Dict
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_document(doc_content: str, doc_metadata: Dict) -> List[Document]:
    """
    Advanced chunking with overlap for better context preservation.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,  # Smaller chunks for more precise retrieval
        chunk_overlap=100,  # Overlap to maintain context
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunks = text_splitter.split_text(doc_content)
    
    documents = []
    for i, chunk in enumerate(chunks):
        # Create enriched metadata for each chunk
        chunk_metadata = {
            **doc_metadata,
            "chunk_id": i,
            "total_chunks": len(chunks),
            "chunk_size": len(chunk)
        }
        
        documents.append(Document(
            page_content=chunk,
            metadata=chunk_metadata
        ))
    
    return documents

def ingest_advanced_data():
    """
    Advanced data ingestion with proper chunking and metadata.
    """
    print("🔄 Loading advanced knowledge base...")
    
    try:
        with open("knowledge_base_comprehensive.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ Error: 'knowledge_base_comprehensive.json' not found.")
        return

    print(f"📚 Loaded {len(data)} documents from knowledge base")
    
    all_documents = []
    
    # Process each document with advanced chunking
    for entry in data:
        # Combine title and content for better context
        full_content = f"Title: {entry['title']}\n\nContent: {entry['content']}"
        
        # Create rich metadata
        metadata = {
            "id": entry["id"],
            "category": entry["category"],
            "subcategory": entry.get("subcategory", "general"),
            "title": entry["title"],
            "tags": ",".join(entry.get("tags", [])),
            "priority": entry.get("priority", "medium"),
            "last_updated": entry.get("last_updated", "unknown")
        }
        
        # Chunk the document
        chunked_docs = chunk_document(full_content, metadata)
        all_documents.extend(chunked_docs)
    
    print(f"📄 Created {len(all_documents)} chunks from {len(data)} documents")
    
    # Initialize embeddings model
    print("🧠 Initializing Embeddings Model (HuggingFace all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={'device': 'cpu'},
        encode_kwargs={'normalize_embeddings': True}  # Better for similarity search
    )
    
    # Create vector database with advanced configuration
    print("💾 Creating Vector Database (ChromaDB)...")
    
    # Delete existing database if it exists
    db_path = "./chroma_db_advanced"
    if os.path.exists(db_path):
        import shutil
        shutil.rmtree(db_path)
        print(f"🗑️  Removed existing database at {db_path}")
    
    vector_db = Chroma.from_documents(
        documents=all_documents,
        embedding=embeddings,
        persist_directory=db_path,
        collection_name="techstream_knowledge"
    )
    
    print(f"✅ Success! {len(all_documents)} chunks ingested into vector database")
    print(f"📁 Database saved to '{db_path}'")
    print("\n📊 Database Statistics:")
    print(f"   - Total Documents: {len(data)}")
    print(f"   - Total Chunks: {len(all_documents)}")
    print(f"   - Categories: {len(set(d.metadata['category'] for d in all_documents))}")
    print(f"   - Average Chunks per Document: {len(all_documents) / len(data):.1f}")
    
    # Test the database
    print("\n🧪 Testing database with sample query...")
    test_query = "How do I fix slow internet?"
    results = vector_db.similarity_search(test_query, k=3)
    print(f"\nTop 3 results for '{test_query}':")
    for i, doc in enumerate(results, 1):
        print(f"\n{i}. [{doc.metadata['category']}] {doc.metadata['title']}")
        print(f"   Preview: {doc.page_content[:100]}...")

if __name__ == "__main__":
    ingest_advanced_data()
