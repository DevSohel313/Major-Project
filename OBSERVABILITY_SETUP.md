# 🔍 Multi-Observability Setup Guide

Your TechStream AI Support now has **4 LLM Observability Tools** running simultaneously!

---

## 📊 Active Observability Tools

### 1. **LangFuse** ✅ (Already Configured)
- **Purpose:** Primary LLM tracing and monitoring
- **Dashboard:** https://us.cloud.langfuse.com
- **Status:** Active
- **Features:**
  - Unlimited traces (free tier)
  - Cost tracking
  - User feedback
  - Session management
  - Beautiful UI

### 2. **Phoenix (Arize AI)** 🔥 (NEW)
- **Purpose:** Local debugging and embedding visualization
- **Dashboard:** http://localhost:6006
- **Status:** Auto-starts with your app
- **Features:**
  - 100% Free & Open Source
  - Runs locally (no cloud needed)
  - Real-time trace visualization
  - Embedding analysis
  - LLM evaluation
  - No API keys required

### 3. **LangSmith** 🔗 (NEW)
- **Purpose:** Official LangChain observability
- **Dashboard:** https://smith.langchain.com
- **Status:** Requires API key (see setup below)
- **Features:**
  - Free tier: 5,000 traces/month
  - Best LangChain integration
  - Dataset management
  - A/B testing
  - Debugging tools

### 4. **OpenLLMetry (Traceloop)** 📡 (NEW)
- **Purpose:** OpenTelemetry-based universal observability
- **Dashboard:** View in any OpenTelemetry backend (Jaeger, Zipkin, etc.)
- **Status:** Auto-works (no setup needed)
- **Features:**
  - 100% Free & Open Source
  - OpenTelemetry standard
  - Works with any backend
  - Auto-instrumentation
  - No API keys required
  - Export to multiple backends

---

## 🚀 Quick Start

### Run Your App
```bash
# With Chainlit
chainlit run app_chainlit.py -w

# With Gradio
python app_gradio.py
```

### What Happens:
1. **LangFuse** - Traces sent to cloud dashboard
2. **Phoenix** - Local UI opens at http://localhost:6006
3. **LangSmith** - Traces sent if API key configured
4. **OpenLLMetry** - Auto-captures all LLM calls (can export to any backend)

---

## 🔧 Setup Instructions

### LangFuse (Already Done) ✅
No additional setup needed - already configured with your API keys!

### Phoenix (Already Done) ✅
Automatically launches when you run the app. 
- Local UI: http://localhost:6006
- No configuration needed!

### LangSmith (Optional Setup)

1. **Get API Key:**
   - Go to https://smith.langchain.com
   - Sign up for free account
   - Get API key from Settings

2. **Configure:**
   ```bash
   # Windows PowerShell
   $env:LANGSMITH_API_KEY="your-api-key-here"
   
   # Or add to .env file
   LANGSMITH_API_KEY=your-api-key-here
   ```

3. **Run app** - LangSmith will automatically activate!

### OpenLLMetry (Already Done) ✅
No setup needed! Automatically captures all LLM calls.

**Optional: Export to your own backend**
If you want to view traces in Jaeger or Zipkin:

```python
# Edit agents_fixed.py, uncomment line:
exporter_endpoint="http://localhost:4318"  # Your OpenTelemetry endpoint
```

**To disable** (if you don't want it):
```python
# In agents_fixed.py, change line 66:
OPENLLMETRY_AVAILABLE = False
```

---

## 📊 What Each Tool Shows

### LangFuse Dashboard
- Complete conversation traces
- Agent step-by-step execution
- Token usage and costs
- User sessions
- Performance metrics

### Phoenix Dashboard (http://localhost:6006)
- Real-time trace visualization
- Embedding space visualization
- LLM response quality
- Retrieval performance
- Local debugging

### LangSmith Dashboard
- LangChain-specific traces
- Dataset management
- Prompt versioning
- A/B test results
- Debugging tools

### W&B Dashboard
- Experiment metrics
- Model performance charts
- Cost over time
- Team collaboration
- Production monitoring

---

## 🎯 When to Use Each Tool

| Use Case | Best Tool |
|----------|-----------|
| **Production monitoring** | LangFuse + W&B |
| **Local development** | Phoenix |
| **LangChain debugging** | LangSmith |
| **Cost tracking** | LangFuse |
| **Embedding analysis** | Phoenix |
| **A/B testing** | LangSmith |
| **Team collaboration** | W&B |
| **Quick debugging** | Phoenix |

---

## 🔍 Viewing Your Traces

### After running a query:

1. **LangFuse** (Cloud)
   - Go to: https://us.cloud.langfuse.com
   - View sessions, traces, and metrics

2. **Phoenix** (Local)
   - Go to: http://localhost:6006
   - See real-time traces and embeddings

3. **LangSmith** (Cloud - if configured)
   - Go to: https://smith.langchain.com
   - Project: "TechStream-AI-Support"

4. **W&B** (Cloud - if configured)
   - Go to: https://wandb.ai
   - Project: "techstream-ai-support"

---

## 🎨 Console Output

When you start the app, you'll see:

```
✅ LangFuse loaded successfully
✅ Phoenix loaded - UI at http://localhost:6006
✅ LangSmith tracing enabled
✅ Weights & Biases initialized

======================================================================
📊 OBSERVABILITY TOOLS STATUS:
======================================================================
1. LangFuse:  ✅ Active
2. Phoenix:   ✅ Active (http://localhost:6006)
3. LangSmith: ✅ Active
4. W&B:       ✅ Active
======================================================================
```

---

## ⚙️ Configuration

### Disable Specific Tools

Edit `agents_fixed.py`:

```python
# Disable Phoenix
PHOENIX_AVAILABLE = False

# Disable LangSmith
os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Disable W&B
wandb.init(..., mode="disabled")
```

### Change Phoenix Port

```python
phoenix_session = px.launch_app(port=7007)  # Default: 6006
```

---

## 🐛 Troubleshooting

### Issue: Phoenix won't start
**Solution:** Port 6006 might be in use
```bash
# Kill process on port 6006
netstat -ano | findstr :6006
taskkill /PID <PID> /F
```

### Issue: W&B asks for login
**Solution:** Either login or disable it
```bash
wandb login
# OR
# Set mode="disabled" in agents_fixed.py
```

### Issue: LangSmith not showing traces
**Solution:** Check API key is set
```bash
echo $env:LANGSMITH_API_KEY  # Should show your key
```

### Issue: Too many tools slowing down
**Solution:** Disable the ones you don't need (see Configuration section)

---

## 📈 Performance Impact

| Tool | Overhead | When Active |
|------|----------|-------------|
| **LangFuse** | ~5-10ms | Every request |
| **Phoenix** | ~2-5ms | Every request |
| **LangSmith** | ~5-10ms | Every request |
| **OpenLLMetry** | ~3-8ms | Every request |
| **Total** | ~15-35ms | Minimal impact |

---

## 💡 Pro Tips

1. **Use Phoenix for development** - It's local and fast
2. **Use LangFuse for production** - Best for live monitoring
3. **Use LangSmith for LangChain issues** - Best debugging tools
4. **Use OpenLLMetry for flexibility** - Works with any backend

5. **Selective activation:**
   - Development: Phoenix + OpenLLMetry
   - Production: LangFuse + LangSmith
   - Debugging: All 4 tools

---

## 🎉 Next Steps

1. **Run your app** and test all dashboards
2. **Send a test query** to see traces in all tools
3. **Explore Phoenix UI** at http://localhost:6006
4. **Optional:** Configure LangSmith and W&B for full experience

---

## 🔗 Quick Links

- **LangFuse:** https://us.cloud.langfuse.com
- **Phoenix:** http://localhost:6006 (when app is running)
- **LangSmith:** https://smith.langchain.com
- **W&B:** https://wandb.ai

---

**You now have enterprise-grade observability for free! 🚀**
