# 🤖 TechStream AI Support - Multi-Agent RAG System

An advanced AI customer support system powered by **5 specialized AI agents**, **Multi-RAG architecture** with 4 category-specific databases, and **real-time observability** across 3 monitoring platforms.

## 🌟 Features

- **5-Agent Pipeline**: Router → Query Rewriter → Retriever → Grader → Generator
- **Multi-RAG System**: 4 separate vector databases for technical support, billing, sales, and general inquiries
- **Triple Observability**: LangFuse, LangSmith, and OpenLLMetry for comprehensive tracing
- **Conversation Memory**: Multi-turn context-aware conversations
- **Fast LLM**: Groq API with Llama 3.3 70B (14,400 requests/day)
- **Modern UI**: Chainlit-based web interface with chat history

---

## 📋 Prerequisites

- **Python 3.10+** (3.12 recommended)
- **Git** (for cloning)
- **API Keys** (see Environment Variables section)

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/DevSohel313/Major-Project.git
cd Major-Project
```

### 2. Create Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Installation time:** ~5-10 minutes (includes TensorFlow and sentence-transformers)

---

## 🔑 Environment Variables Setup

### 1. Create `.env` File

Create a file named `.env` in the project root directory:


### 2. Add Required API Keys

Open `.env` in a text editor and add:

```env
# === REQUIRED: LLM API Key ===
GROQ_API_KEY=your_groq_api_key_here

# === OPTIONAL: Observability Tools ===
# LangFuse (Cloud Tracing)
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://us.cloud.langfuse.com

# LangSmith (Official LangChain Tracing)
LANGSMITH_API_KEY=your_langsmith_api_key

# OpenLLMetry/Traceloop (OpenTelemetry)
TRACELOOP_API_KEY=your_traceloop_api_key

# === Chainlit Authentication ===
CHAINLIT_AUTH_SECRET=your_random_secret_key_here
```

### 3. Get Your API Keys

| Service | URL | Free Tier |
|---------|-----|-----------|
| **Groq** (Required) | https://console.groq.com | 14,400 req/day |
| **LangFuse** (Optional) | https://cloud.langfuse.com | 50k events/month |
| **LangSmith** (Optional) | https://smith.langchain.com | 5k traces/month |
| **Traceloop** (Optional) | https://app.traceloop.com | 100k spans/month |

**Generate Chainlit Auth Secret:**
To generate a secure secret key for your CHAINLIT_AUTH_SECRET, run this command in your terminal:

```Bash
chainlit create-secret
```
This will output a long random string. Copy that string and paste it into your .env file like this:

CHAINLIT_AUTH_SECRET=your_copied_string_here
---

## 📦 Database Setup (Run Once)

### Step 1: Ingest Data into Multi-RAG Databases

Run the Multi-RAG ingestion script:

```bash
python ingest_multi_rag.py
```

**What this does:**
- Creates 4 separate ChromaDB vector databases:
  - `chroma_db_technical/` - Technical support documents
  - `chroma_db_billing/` - Billing information
  - `chroma_db_sales/` - Sales and pricing
  - `chroma_db_general/` - General inquiries
- Embeds all documents using `sentence-transformers/all-MiniLM-L6-v2`
- Saves embeddings locally (no API calls needed)

**Expected output:**
```
✅ Loaded 45 technical support documents
✅ Loaded 23 billing documents
✅ Loaded 18 sales documents
✅ Loaded 12 general inquiry documents
✅ Multi-RAG databases created successfully!
```

**Time:** ~2-5 minutes (one-time setup)

---

## ▶️ Running the Application

### Start the Chainlit App

```bash
chainlit run app_chainlit.py
```

**Expected output:**
```
✅ LangFuse loaded successfully
✅ LangSmith tracing enabled
✅ OpenLLMetry (Traceloop) initialized

======================================================================
📊 OBSERVABILITY TOOLS STATUS:
======================================================================
1. LangFuse:     ✅ Active
2. LangSmith:    ✅ Active
3. OpenLLMetry:  ✅ Active
======================================================================

🚀 Chainlit app running at: http://localhost:8000
```

### Access the Application

**Web Interface:** http://localhost:8000

**Default Login:**
- **Username:** `admin`
- **Password:** `admin`

---

## 🎯 Testing the System

### 1. Test via Web Interface

1. Open http://localhost:8000
2. Login with `admin`/`admin`
3. Try these sample queries:

```
My internet is very slow, how can I fix it?
What fiber internet plans do you offer?
How much does the 100 Mbps plan cost?
How can I contact technical support?
```

### 2. Test via Command Line (Optional)

```bash
python agents_fixed.py
```

This runs 3 test queries and displays results in the terminal.

---

## 📊 Viewing Traces & Monitoring

After running queries, view detailed traces in all 3 observability platforms:

### 1. **LangFuse** (Cloud-based)
- URL: https://us.cloud.langfuse.com
- **What you see:**
  - Named traces: "Router Agent", "Rewriter Agent", "Retriever Agent", etc.
  - Input/output for each agent
  - Token usage and latency
  - Session tracking

### 2. **LangSmith** (Official LangChain)
- URL: https://smith.langchain.com
- Project: `TechStream-AI-Support`
- **What you see:**
  - Full LangChain execution trace
  - Prompt templates and outputs
  - Error tracking
  - Performance metrics

### 3. **OpenLLMetry** (Traceloop)
- URL: https://app.traceloop.com
- **What you see:**
  - OpenTelemetry-based spans
  - Groq API call monitoring
  - Model performance
  - Cost tracking

---

## 🏗️ Architecture Overview

### Multi-Agent Pipeline

```
User Query
    ↓
1. Router Agent (Classifies: technical/billing/sales/general)
    ↓
2. Query Rewriter (Optimizes for semantic search)
    ↓
3. Retriever Agent (Multi-RAG: queries category-specific database)
    ↓
4. Grader Agent (Scores document relevance)
    ↓
5. Generator Agent (Creates final answer with citations)
    ↓
Response with Sources
```

### Multi-RAG System

- **Technical Support DB**: Connection issues, speed problems, WiFi setup
- **Billing DB**: Payment, invoices, refunds, account management
- **Sales DB**: Plans, pricing, packages, upgrades
- **General DB**: Policies, FAQs, company info, hours of operation

**Fallback Logic:** If no results in category-specific DB → falls back to general DB

---

## 📁 Project Structure

```
Major-Project/
├── agents_fixed.py              # Main multi-agent orchestrator
├── app_chainlit.py              # Chainlit web UI
├── ingest_multi_rag.py          # Database creation script
├── create_general_kb.py         # KB generation script
├── requirements.txt             # Python dependencies
├── .env                         # Environment variables (create this)
├── README.md                    # This file
│
├── technical_support_kb.json   # Technical support knowledge base
├── billing_kb.json             # Billing knowledge base
├── sales_kb.json               # Sales knowledge base
├── general_inquiry_kb.json     # General inquiries knowledge base
├── knowledge_base_comprehensive.json  # Combined KB (legacy)
│
├── chroma_db_technical/        # Technical support vector DB
├── chroma_db_billing/          # Billing vector DB
├── chroma_db_sales/            # Sales vector DB
├── chroma_db_general/          # General inquiry vector DB
│
├── .chainlit/                  # Chainlit chat history database
├── public/                     # Static assets (CSS)
└── __pycache__/               # Python cache (auto-generated)
```

---

## 🔧 Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'langfuse'`
**Solution:** Run `pip install -r requirements.txt`

### Issue: `Groq API error: 502 - service_unavailable`
**Solution:** Groq servers are temporarily down. Wait 1-2 minutes and retry.

### Issue: `Rate limit exceeded`
**Solution:** You've hit Groq's 14,400 requests/day limit. Wait for quota reset or use a different API key.

### Issue: Chainlit shows "Authentication required"
**Solution:** Make sure `CHAINLIT_AUTH_SECRET` is set in `.env` file.

### Issue: No traces showing in LangFuse/LangSmith
**Solution:** 
1. Check API keys in `.env`
2. Ensure observability tools show "✅ Active" on startup
3. Wait ~30 seconds for traces to appear in dashboards

### Issue: `chroma_db_technical/` folder not found
**Solution:** Run `python ingest_multi_rag.py` to create databases

---

## 🎓 Usage Tips

### 1. **Multi-turn Conversations**
The system remembers conversation context:
```
User: "My internet is slow"
AI: [provides troubleshooting steps]
User: "How much does it cost to upgrade?"  ← System knows context
AI: [provides upgrade pricing]
```

### 2. **Category-Specific Routing**
Queries are automatically routed to the right database:
- "Speed test" → Technical DB
- "Invoice" → Billing DB
- "100 Mbps plan" → Sales DB
- "Business hours" → General DB

### 3. **Source Citations**
Every answer includes source references:
```
[Source: Diagnosing Slow Internet Speeds - Step-by-Step Guide]
```

---

## 🤝 Contributing

Feel free to submit issues, fork the repository, and create pull requests!

---

## 📝 License

MIT License - See LICENSE file for details

---

## 👨‍💻 Author

**DevSohel313**
- GitHub: [@DevSohel313](https://github.com/DevSohel313)
- Project: [Major-Project](https://github.com/DevSohel313/Major-Project)

---

## 🙏 Acknowledgments

- **LangChain** - Multi-agent orchestration framework
- **Groq** - Lightning-fast LLM inference
- **Chainlit** - Conversational AI UI framework
- **ChromaDB** - Vector database for embeddings
- **LangFuse, LangSmith, OpenLLMetry** - Observability platforms

---

**⭐ If this project helped you, please give it a star on GitHub!**
