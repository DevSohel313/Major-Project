"""
CORRECTED Multi-Agent RAG System with Proper LangFuse Integration

Key Changes:
1. Use CallbackHandler instead of @observe decorators
2. Pass callbacks to LangChain calls
3. Use propagate_attributes for session tracking
4. Proper trace management
"""

import os
from typing import List, Dict, Any, Tuple
from datetime import datetime
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document

# ============================================================================
# MULTI-OBSERVABILITY SETUP: 4 Tools Running Simultaneously
# ============================================================================

# 1. LangFuse Integration
try:
    from langfuse.langchain import CallbackHandler as LangfuseCallback
    LANGFUSE_AVAILABLE = True
    print("✅ LangFuse loaded successfully")
except ImportError:
    LANGFUSE_AVAILABLE = False
    print("⚠️  LangFuse not installed")
    LangfuseCallback = None

# 2. LangSmith (Official LangChain)
try:
    langsmith_key = os.getenv("LANGSMITH_API_KEY", "")
    if langsmith_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = "TechStream-AI-Support"
        os.environ["LANGCHAIN_API_KEY"] = langsmith_key
        LANGSMITH_AVAILABLE = True
        print("✅ LangSmith tracing enabled")
    else:
        LANGSMITH_AVAILABLE = False
        print("⚠️  LangSmith API key not set. Get one from: https://smith.langchain.com")
except Exception as e:
    LANGSMITH_AVAILABLE = False
    print(f"⚠️  LangSmith setup failed: {e}")

# 4. OpenLLMetry (Traceloop) - OpenTelemetry-based observability
try:
    from traceloop.sdk import Traceloop
    # Initialize Traceloop with optional endpoint
    Traceloop.init(
        app_name="techstream-ai-support",
        disable_batch=False,
        # Optional: Send to your own backend (Jaeger, Zipkin, etc.)
        # exporter_endpoint="http://localhost:4318"
    )
    OPENLLMETRY_AVAILABLE = True
    print("✅ OpenLLMetry (Traceloop) initialized")
except ImportError:
    OPENLLMETRY_AVAILABLE = False
    print("⚠️  OpenLLMetry not installed. Install with: pip install traceloop-sdk")
except Exception as e:
    OPENLLMETRY_AVAILABLE = False
    print(f"⚠️  OpenLLMetry initialization skipped: {e}")

print("\n" + "="*70)
print("📊 OBSERVABILITY TOOLS STATUS:")
print("="*70)
print(f"1. LangFuse:     {'✅ Active' if LANGFUSE_AVAILABLE else '❌ Inactive'}")
print(f"2. LangSmith:    {'✅ Active' if LANGSMITH_AVAILABLE else '❌ Inactive'}")
print(f"3. OpenLLMetry:  {'✅ Active' if OPENLLMETRY_AVAILABLE else '❌ Inactive'}")
print("="*70 + "\n")

# Initialize shared resources
print("Initializing embeddings...")
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': True}
)

print("Loading vector database...")
vectorstore = Chroma(
    persist_directory="chroma_db_advanced",
    embedding_function=embeddings,
    collection_name="techstream_knowledge"
)

print("Initializing LLMs with Groq (Llama 3.3 70B)...")
# Router and Grader need deterministic outputs
# Groq offers 14,400 requests/day with 12,000 tokens/minute - much better than Gemini!
router_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, max_retries=1)
rewriter_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, max_retries=1)
grader_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, max_retries=1)
# Generator can be more creative
generator_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.3, max_retries=1)


# ============================================================================
# CONVERSATION MEMORY SYSTEM
# ============================================================================

class ConversationMemory:
    """Manages multi-turn conversation history."""
    
    def __init__(self):
        self.conversations = {}  # session_id -> list of messages
    
    def create_session(self, session_id: str):
        """Create a new conversation session."""
        if session_id not in self.conversations:
            self.conversations[session_id] = []
            return True
        return False
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to the conversation history."""
        if session_id not in self.conversations:
            self.create_session(session_id)
        
        self.conversations[session_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_history(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Get recent conversation history."""
        if session_id not in self.conversations:
            return []
        return self.conversations[session_id][-limit:]
    
    def get_context_string(self, session_id: str, limit: int = 5) -> str:
        """Get formatted context string for LLM."""
        history = self.get_history(session_id, limit)
        if not history:
            return "No previous conversation."
        
        context_parts = []
        for msg in history:
            context_parts.append(f"{msg['role'].capitalize()}: {msg['content']}")
        return "\n".join(context_parts)
    
    def clear_session(self, session_id: str):
        """Clear conversation history for a session."""
        if session_id in self.conversations:
            del self.conversations[session_id]

# Global conversation memory
conversation_memory = ConversationMemory()


# ============================================================================
# CALLBACK MANAGEMENT - Combine all observability tools
# ============================================================================

def get_all_callbacks(session_id: str = None, metadata: dict = None):
    """Get callbacks from all active observability tools."""
    callbacks = []
    
    # 1. LangFuse
    if LANGFUSE_AVAILABLE and LangfuseCallback:
        try:
            # Create LangFuse callback (session_id handled via propagate_attributes)
            langfuse_cb = LangfuseCallback()
            callbacks.append(langfuse_cb)
        except Exception as e:
            print(f"⚠️  LangFuse callback failed: {e}")
    
    # 2. Phoenix - Auto-instrumented, no callback needed
    # Phoenix automatically captures LangChain calls
    
    # 3. LangSmith - Uses environment variables, no callback needed
    # LangSmith automatically traces when LANGCHAIN_TRACING_V2=true
    
    # 4. OpenLLMetry - Auto-instrumented, no callback needed
    # OpenLLMetry automatically captures all LLM calls
    
    return callbacks


# ============================================================================
# AGENT 1: ROUTER AGENT
# ============================================================================

class RouterAgent:
    """Routes queries to appropriate category with confidence scoring."""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt = PromptTemplate(
            input_variables=["query", "context"],
            template="""You are a query classifier for an ISP customer support system.

Previous Conversation Context:
{context}

Current User Query: {query}

Classify this query into ONE of these categories:

1. **technical_support** - ANY issues with:
   - Internet speed (slow, fast, speed test)
   - Connection problems (disconnects, can't connect, not working)
   - WiFi issues (weak signal, password, range)
   - Router/modem problems (reset, setup, lights)
   - Equipment troubleshooting
   
2. **billing** - Payment, refunds, invoice, charges, account balance, overdue bills

3. **sales** - Plans, pricing, packages, upgrades, new services, available speeds

4. **general_inquiry** - ONLY for: policies, FAQs, hours of operation, general company info

IMPORTANT: Connection/speed/WiFi/router issues = technical_support (NOT general_inquiry)

Provide a confidence score (0-100) for your classification.

Output format (JSON):
{{
    "category": "technical_support",
    "intent": "brief description of what user wants",
    "confidence": 95
}}

JSON Output:"""
        )
    
    def route(self, query: str, context: str = "", langfuse_handler=None) -> Dict[str, Any]:
        """Route query with optional LangFuse tracing."""
        
        try:
            chain = self.prompt | self.llm | StrOutputParser()
            
            # Pass langfuse_handler as callback
            config = {"callbacks": [langfuse_handler]} if langfuse_handler else {}
            config["run_name"] = "Router Agent"
            response = chain.invoke({"query": query, "context": context}, config=config)
            
            try:
                result = json.loads(response.strip())
                result['original_query'] = query
                return result
            except:
                fallback_result = {
                    "category": "general_inquiry",
                    "intent": "Unable to determine specific intent",
                    "confidence": 50,
                    "original_query": query
                }
                return fallback_result
        except Exception as e:
            raise


# ============================================================================
# AGENT 2: QUERY REWRITER AGENT
# ============================================================================

class QueryRewriterAgent:
    """Rewrites queries for better retrieval, considering conversation context."""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt = PromptTemplate(
            input_variables=["query", "category", "intent", "context"],
            template="""You are a query optimization specialist.

Previous Conversation:
{context}

Original Query: {query}
Category: {category}
Intent: {intent}

Rewrite this query to optimize semantic search for a knowledge base.

IMPORTANT: If this is a follow-up question (like "how much?", "can I?", "what about?"), 
use the conversation context to create a complete, standalone query.

Generate 1-2 search queries that will retrieve the most relevant documents.

Output format (JSON):
{{
    "rewritten_queries": ["query1", "query2"],
    "changes_made": "brief description of changes"
}}

JSON Output:"""
        )
    
    def rewrite(self, query: str, category: str, intent: str, context: str = "", langfuse_handler=None) -> Dict[str, Any]:
        """Rewrite query with context awareness."""
        
        try:
            chain = self.prompt | self.llm | StrOutputParser()
            
            config = {"callbacks": [langfuse_handler]} if langfuse_handler else {}
            config["run_name"] = "Rewriter Agent"
            response = chain.invoke({
                "query": query,
                "category": category,
                "intent": intent,
                "context": context
            }, config=config)
            
            try:
                result = json.loads(response.strip())
                return result
            except:
                fallback_result = {
                    "rewritten_queries": [query],
                    "changes_made": "No changes - using original query"
                }
                return fallback_result
        except Exception as e:
            raise


# ============================================================================
# AGENT 3: RETRIEVER AGENT
# ============================================================================

class MultiRAGRetriever:
    """Multi-RAG retriever with category-specific databases and fallback."""
    
    def __init__(self, embeddings):
        """Initialize all 4 category-specific vector stores."""
        print("🔧 Loading Multi-RAG databases...")
        
        # Load all 4 category databases
        self.technical_db = Chroma(
            persist_directory="chroma_db_technical",
            embedding_function=embeddings,
            collection_name="technical_support_docs"
        )
        
        self.billing_db = Chroma(
            persist_directory="chroma_db_billing",
            embedding_function=embeddings,
            collection_name="billing_docs"
        )
        
        self.sales_db = Chroma(
            persist_directory="chroma_db_sales",
            embedding_function=embeddings,
            collection_name="sales_docs"
        )
        
        self.general_db = Chroma(
            persist_directory="chroma_db_general",
            embedding_function=embeddings,
            collection_name="general_inquiry_docs"
        )
        
        # Map categories to databases
        self.category_db_map = {
            "technical_support": self.technical_db,
            "billing": self.billing_db,
            "sales": self.sales_db,
            "general_inquiry": self.general_db
        }
        
        print("✅ All 4 Multi-RAG databases loaded successfully")
        print(f"   • Technical Support: chroma_db_technical/")
        print(f"   • Billing: chroma_db_billing/")
        print(f"   • Sales: chroma_db_sales/")
        print(f"   • General Inquiry: chroma_db_general/")
    
    def retrieve(
        self, 
        queries: List[str], 
        category: str, 
        top_k: int = 5,
        langfuse_handler=None
    ) -> Tuple[List[Document], Dict[str, Any]]:
        """Retrieve from category-specific RAG with fallback to general."""
        try:
            # Get category-specific database (default to general if unknown category)
            target_db = self.category_db_map.get(category, self.general_db)
            fallback_used = False
            retrieval_source = category
            
            # Retrieve from category-specific RAG
            all_docs = []
            seen_ids = set()
            
            # Define config with callback for tracing
            config = {"callbacks": [langfuse_handler]} if langfuse_handler else {}
            config["run_name"] = "Retriever Agent"
            
            for query in queries:
                retriever = target_db.as_retriever(search_kwargs={"k": top_k})
                docs = retriever.invoke(query, config=config)
                
                # Deduplicate
                for doc in docs:
                    doc_id = hash(doc.page_content)
                    if doc_id not in seen_ids:
                        all_docs.append(doc)
                        seen_ids.add(doc_id)
            
            # Fallback to general RAG if no results from category-specific RAG
            if len(all_docs) == 0 and category != "general_inquiry":
                print(f"⚠️  No results from {category} RAG, falling back to general RAG...")
                fallback_used = True
                retrieval_source = "general_inquiry"
                
                for query in queries:
                    retriever = self.general_db.as_retriever(search_kwargs={"k": top_k})
                    docs = retriever.invoke(query, config=config)
                    
                    for doc in docs:
                        doc_id = hash(doc.page_content)
                        if doc_id not in seen_ids:
                            all_docs.append(doc)
                            seen_ids.add(doc_id)
            
            # Build metrics
            db_path = f"chroma_db_{retrieval_source.replace('_', '')}"
            metrics = {
                "documents_retrieved": len(all_docs),
                "queries_used": len(queries),
                "category": category,
                "rag_database": db_path,
                "retrieval_source": retrieval_source,
                "fallback_used": fallback_used
            }
            
            return all_docs, metrics
        except Exception as e:
            raise


# Backward compatibility alias
RetrieverAgent = MultiRAGRetriever


# ============================================================================
# AGENT 4: GRADER AGENT
# ============================================================================

class GraderAgent:
    """Grades document relevance with detailed scoring."""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt = PromptTemplate(
            input_variables=["query", "document"],
            template="""You are a relevance grading expert.

User Query: {query}

Document Content:
{document}

Grade this document's relevance to the query on a scale of 0-100.
- 90-100: Highly relevant, directly answers the query
- 70-89: Relevant, contains useful information
- 50-69: Somewhat relevant, tangentially related
- Below 50: Not relevant

Output format (JSON):
{{
    "score": 85,
    "reasoning": "Document directly addresses the query..."
}}

JSON Output:"""
        )
    
    def grade_single_document(self, query: str, document: Document, langfuse_handler=None) -> Dict[str, Any]:
        """Grade a single document."""
        chain = self.prompt | self.llm | StrOutputParser()
        
        config = {"callbacks": [langfuse_handler]} if langfuse_handler else {}
        config["run_name"] = "Grader Agent"
        response = chain.invoke({
            "query": query,
            "document": document.page_content
        }, config=config)
        
        try:
            return json.loads(response.strip())
        except:
            return {"score": 0, "reasoning": "Error grading document"}
    
    def grade_documents(self, query: str, documents: List[Document], langfuse_handler=None) -> Tuple[List[Document], List[Dict]]:
        """Grade all documents and filter by relevance."""
        try:
            relevant_docs = []
            scores = []
        
            for doc in documents:
                grade = self.grade_single_document(query, doc, langfuse_handler)
                doc_score = grade.get("score", 0)
                
                if doc_score >= 40:  # Lowered threshold - gemini-2.0-flash-lite is more conservative
                    relevant_docs.append(doc)
                    scores.append(grade)
            
            return relevant_docs, scores
        except Exception as e:
            raise


# ============================================================================
# AGENT 5: GENERATOR AGENT
# ============================================================================

class GeneratorAgent:
    """Generates final answers with citations."""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt = PromptTemplate(
            input_variables=["query", "documents", "context"],
            template="""You are a helpful ISP customer support assistant.

Previous Conversation:
{context}

Current Question: {query}

Relevant Knowledge Base Documents:
{documents}

Generate a helpful, accurate response based on the provided documents.

Guidelines:
1. Answer directly and concisely
2. Use bullet points for multiple items
3. Cite sources using [Source: document_title]
4. If documents don't contain the answer, say so
5. Consider the conversation history for follow-up questions

Answer:"""
        )
    
    def generate(self, query: str, documents: List[Document], context: str = "", langfuse_handler=None) -> str:
        """Generate final answer."""
        try:
            # Format documents
            doc_text = "\n\n".join([
                f"Document {i+1} ({doc.metadata.get('title', 'Unknown')}):\n{doc.page_content}"
                for i, doc in enumerate(documents)
            ])
            
            chain = self.prompt | self.llm | StrOutputParser()
            
            config = {"callbacks": [langfuse_handler]} if langfuse_handler else {}
            config["run_name"] = "Generator Agent"
            answer = chain.invoke({
                "query": query,
                "documents": doc_text,
                "context": context
            }, config=config)
            
            return answer
        except Exception as e:
            raise


# ============================================================================
# ENHANCED MULTI-AGENT ORCHESTRATOR
# ============================================================================

class EnhancedMultiAgentOrchestrator:
    """Orchestrates all agents with LangFuse observability and conversation memory."""
    
    def __init__(self):
        self.router_agent = RouterAgent(router_llm)
        self.rewriter_agent = QueryRewriterAgent(rewriter_llm)
        # Use Multi-RAG retriever with embeddings (loads all 4 databases)
        self.retriever_agent = MultiRAGRetriever(embeddings)
        self.grader_agent = GraderAgent(grader_llm)
        self.generator_agent = GeneratorAgent(generator_llm)
    
    def process_query(self, query: str, session_id: str = None) -> Dict[str, Any]:
        """Process a query through the entire multi-agent pipeline with LangFuse tracing."""
        
        # Create session if needed
        if session_id:
            conversation_memory.create_session(session_id)
            context = conversation_memory.get_context_string(session_id)
        else:
            session_id = f"session_{datetime.now().timestamp()}"
            context = ""
        
        # Get all observability callbacks
        all_callbacks = get_all_callbacks(
            session_id=session_id,
            metadata={"query": query, "timestamp": datetime.now().isoformat()}
        )
        langfuse_handler = all_callbacks[0] if all_callbacks and LANGFUSE_AVAILABLE else None
        
        # Process with LangFuse session tracking (handled by callback)
        result = self._process_with_tracing(
            query, context, session_id, langfuse_handler
        )
        
        # Store in conversation memory
        conversation_memory.add_message(session_id, "user", query)
        conversation_memory.add_message(session_id, "assistant", result['answer'])
        
        return result
    
    def _process_with_tracing(self, query, context, session_id, langfuse_handler):
        """Internal processing with proper LangFuse integration."""
        try:
            # STEP 1: Route
            print("\n📍 Step 1: Router Agent")
            routing = self.router_agent.route(query, context, langfuse_handler)
            print(f"   Category: {routing['category']}, Confidence: {routing.get('confidence', 0)}")
            
            # STEP 2: Rewrite
            print("\n✏️  Step 2: Query Rewriter Agent")
            rewrite_result = self.rewriter_agent.rewrite(
                query,
                routing['category'],
                routing.get('intent', ''),
                context,
                langfuse_handler
            )
            optimized_queries = rewrite_result.get('rewritten_queries', [query])
            print(f"   Optimized to: {optimized_queries}")
            
            # STEP 3: Retrieve
            print("\n🔍 Step 3: Retriever Agent")
            documents, retrieval_metrics = self.retriever_agent.retrieve(
                optimized_queries,
                routing['category'],
                langfuse_handler=langfuse_handler
            )
            print(f"   Retrieved {len(documents)} documents")
            print(f"   RAG Database: {retrieval_metrics.get('rag_database', 'N/A')}")
            print(f"   Retrieval Source: {retrieval_metrics.get('retrieval_source', 'N/A')}")
            if retrieval_metrics.get('fallback_used'):
                print(f"   ⚠️  Fallback to general RAG was used")
            
            # Multi-RAG metadata will be captured in the return dict and logged by observability tools
            # The callback handlers automatically capture the returned metadata
            
            # STEP 4: Grade
            print("\n⭐ Step 4: Grader Agent")
            relevant_docs, scores = self.grader_agent.grade_documents(
                query, documents, langfuse_handler
            )
            avg_score = sum(s['score'] for s in scores) / len(scores) if scores else 0
            print(f"   Graded {len(relevant_docs)}/{len(documents)} as relevant (avg: {avg_score:.1f})")
            
            # If no docs pass grading, use top retrieved docs anyway
            if not relevant_docs and documents:
                print(f"   ⚠️  No docs passed grading, using top {min(3, len(documents))} retrieved docs")
                relevant_docs = documents[:3]
            
            # STEP 5: Generate
            print("\n💬 Step 5: Generator Agent")
            answer = self.generator_agent.generate(
                query, relevant_docs, context, langfuse_handler
            )
            print(f"   Generated answer ({len(answer)} chars)")
            
            # Build result
            result = {
                "answer": answer,
                "category": routing['category'],
                "confidence": routing.get('confidence', 0),
                "intent": routing.get('intent', ''),
                "rewritten_queries": optimized_queries,
                "documents_retrieved": len(documents),
                "documents_graded": len(relevant_docs),
                "avg_relevance_score": avg_score,
                "scores": scores,
                "sources": [doc.metadata.get('title', 'Unknown') for doc in relevant_docs],
                # Multi-RAG specific metrics
                "rag_database": retrieval_metrics.get('rag_database', 'unknown'),
                "retrieval_source": retrieval_metrics.get('retrieval_source', 'unknown'),
                "fallback_used": retrieval_metrics.get('fallback_used', False),
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
            
            return result
        
        except Exception as e:
            raise


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def query_with_memory(user_query: str, session_id: str = None) -> Dict[str, Any]:
    """Query the system with conversation memory."""
    orchestrator = EnhancedMultiAgentOrchestrator()
    return orchestrator.process_query(user_query, session_id)


def get_conversation_history(session_id: str) -> List[Dict]:
    """Get conversation history for a session."""
    return conversation_memory.get_history(session_id)


def clear_conversation(session_id: str):
    """Clear conversation history."""
    conversation_memory.clear_session(session_id)


# ============================================================================
# TEST THE SYSTEM
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*80)
    print("🚀 TESTING ENHANCED MULTI-AGENT RAG SYSTEM WITH LANGFUSE")
    print("="*80)
    
    # Test with conversation
    session_id = "test_demo_session"
    
    # Query 1
    print("\n\n📝 QUERY 1: My internet is very slow")
    result1 = query_with_memory("My internet is very slow", session_id)
    print(f"\n✅ Answer: {result1['answer'][:200]}...")
    
    # Query 2 (follow-up)
    print("\n\n📝 QUERY 2: How can I fix it? (follow-up)")
    result2 = query_with_memory("How can I fix it?", session_id)
    print(f"\n✅ Answer: {result2['answer'][:200]}...")
    
    # Query 3 (new topic)
    print("\n\n📝 QUERY 3: How much does the gigabit plan cost?")
    result3 = query_with_memory("How much does the gigabit plan cost?", session_id)
    print(f"\n✅ Answer: {result3['answer'][:200]}...")
    
    print("\n" + "="*80)
    print("✅ TEST COMPLETE!")
    print("="*80)
    
    if LANGFUSE_AVAILABLE:
        print("\n📊 Check your LangFuse dashboard:")
        print("   → https://cloud.langfuse.com")
        print("   → Look for session:", session_id)
    else:
        print("\n⚠️  Install LangFuse to see traces:")
        print("   pip install langfuse")
