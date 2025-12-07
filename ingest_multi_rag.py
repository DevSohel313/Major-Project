"""
Multi-RAG Knowledge Base Ingestion Script
Loads 4 category-specific JSON knowledge bases into separate ChromaDB databases

Usage:
    python ingest_multi_rag.py
"""

import json
import os
from typing import List, Dict
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document


class MultiRAGIngester:
    """Ingests multiple knowledge bases into separate vector databases"""
    
    def __init__(self):
        """Initialize embeddings model (shared across all databases)"""
        print("Initializing embeddings model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        print("✓ Embeddings model loaded\n")
        
        # Define database configurations
        self.db_configs = {
            "technical_support": {
                "json_file": "technical_support_kb.json",
                "db_path": "chroma_db_technical",
                "collection_name": "technical_support_docs"
            },
            "billing": {
                "json_file": "billing_kb.json",
                "db_path": "chroma_db_billing",
                "collection_name": "billing_docs"
            },
            "sales": {
                "json_file": "sales_kb.json",
                "db_path": "chroma_db_sales",
                "collection_name": "sales_docs"
            },
            "general_inquiry": {
                "json_file": "general_inquiry_kb.json",
                "db_path": "chroma_db_general",
                "collection_name": "general_inquiry_docs"
            }
        }
    
    def load_json_knowledge_base(self, json_file: str) -> List[Dict]:
        """Load knowledge base from JSON file"""
        print(f"  Loading {json_file}...")
        
        if not os.path.exists(json_file):
            print(f"  ✗ ERROR: {json_file} not found!")
            return []
        
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"  ✓ Loaded {len(data)} documents from {json_file}")
        return data
    
    def prepare_documents(self, knowledge_base: List[Dict], category: str) -> List[Document]:
        """Convert JSON documents to LangChain Document objects"""
        documents = []
        
        for item in knowledge_base:
            # Create comprehensive text content
            content = f"""
Title: {item.get('title', 'N/A')}

Category: {item.get('category', 'N/A')}
Subcategory: {item.get('subcategory', 'N/A')}

Content:
{item.get('content', '')}

Tags: {', '.join(item.get('tags', []))}
Priority: {item.get('priority', 'N/A')}
Last Updated: {item.get('last_updated', 'N/A')}
"""
            
            # Create metadata for filtering and retrieval
            metadata = {
                "id": item.get('id', ''),
                "category": item.get('category', category),
                "subcategory": item.get('subcategory', ''),
                "title": item.get('title', ''),
                "tags": ', '.join(item.get('tags', [])),
                "priority": item.get('priority', 'medium'),
                "last_updated": item.get('last_updated', ''),
                "source": f"{category}_kb"
            }
            
            doc = Document(page_content=content, metadata=metadata)
            documents.append(doc)
        
        return documents
    
    def ingest_category(self, category: str, config: Dict) -> bool:
        """Ingest a single category knowledge base into its ChromaDB"""
        print(f"\n{'='*60}")
        print(f"Ingesting {category.upper()} Knowledge Base")
        print(f"{'='*60}")
        
        # Load JSON knowledge base
        kb_data = self.load_json_knowledge_base(config['json_file'])
        if not kb_data:
            return False
        
        # Prepare documents
        print(f"  Preparing documents for embedding...")
        documents = self.prepare_documents(kb_data, category)
        print(f"  ✓ Prepared {len(documents)} documents")
        
        # Create/update ChromaDB
        print(f"  Creating ChromaDB at {config['db_path']}...")
        try:
            # Remove existing database if it exists
            if os.path.exists(config['db_path']):
                print(f"  ⚠ Existing database found, will be overwritten")
            
            # Create new vector store
            vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=config['db_path'],
                collection_name=config['collection_name']
            )
            
            # Persist to disk
            vectorstore.persist()
            print(f"  ✓ Successfully created ChromaDB with {len(documents)} documents")
            
            # Verify database
            collection = vectorstore._collection
            count = collection.count()
            print(f"  ✓ Verified: {count} documents in database")
            
            return True
            
        except Exception as e:
            print(f"  ✗ ERROR creating database: {e}")
            return False
    
    def test_retrieval(self, category: str, config: Dict, test_query: str):
        """Test retrieval from a category database"""
        print(f"\n  Testing retrieval from {category}...")
        try:
            vectorstore = Chroma(
                persist_directory=config['db_path'],
                embedding_function=self.embeddings,
                collection_name=config['collection_name']
            )
            
            results = vectorstore.similarity_search(test_query, k=2)
            print(f"  ✓ Retrieved {len(results)} documents")
            
            if results:
                print(f"\n  Top result:")
                print(f"    Title: {results[0].metadata.get('title', 'N/A')}")
                print(f"    Category: {results[0].metadata.get('category', 'N/A')}")
                print(f"    Subcategory: {results[0].metadata.get('subcategory', 'N/A')}")
            
        except Exception as e:
            print(f"  ✗ ERROR testing retrieval: {e}")
    
    def ingest_all(self):
        """Ingest all category knowledge bases"""
        print("\n" + "="*60)
        print("MULTI-RAG KNOWLEDGE BASE INGESTION")
        print("="*60)
        print(f"\nIngesting {len(self.db_configs)} category knowledge bases...")
        print(f"  • Technical Support → {self.db_configs['technical_support']['db_path']}")
        print(f"  • Billing → {self.db_configs['billing']['db_path']}")
        print(f"  • Sales → {self.db_configs['sales']['db_path']}")
        print(f"  • General Inquiry → {self.db_configs['general_inquiry']['db_path']}")
        
        results = {}
        
        # Ingest each category
        for category, config in self.db_configs.items():
            success = self.ingest_category(category, config)
            results[category] = success
        
        # Test retrieval from each database
        print(f"\n{'='*60}")
        print("TESTING RETRIEVAL FROM EACH DATABASE")
        print(f"{'='*60}")
        
        test_queries = {
            "technical_support": "How do I reset my router?",
            "billing": "How can I change my payment method?",
            "sales": "What internet plans are available?",
            "general_inquiry": "What are your customer service hours?"
        }
        
        for category, config in self.db_configs.items():
            if results[category]:
                self.test_retrieval(category, config, test_queries[category])
        
        # Summary
        print(f"\n{'='*60}")
        print("INGESTION SUMMARY")
        print(f"{'='*60}")
        
        successful = sum(1 for success in results.values() if success)
        total = len(results)
        
        for category, success in results.items():
            status = "✓ SUCCESS" if success else "✗ FAILED"
            print(f"  {category.ljust(25)} {status}")
        
        print(f"\n  Total: {successful}/{total} databases created successfully")
        
        if successful == total:
            print(f"\n  🎉 All category databases ready for Multi-RAG system!")
            print(f"  Next step: Update agents_fixed.py to use category-specific databases")
        else:
            print(f"\n  ⚠ Some databases failed to create. Check errors above.")
        
        return results


def main():
    """Main execution function"""
    ingester = MultiRAGIngester()
    results = ingester.ingest_all()
    
    # Return exit code based on success
    if all(results.values()):
        return 0
    else:
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
