"""
TechStream AI Support - Chainlit Implementation
Multi-Agent RAG System with LangFuse Tracing
"""

import os
import chainlit as cl
from chainlit.types import ThreadDict
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv
from chainlit.data.sql_alchemy import SQLAlchemyDataLayer
import asyncio

# Load environment variables from .env file BEFORE importing Chainlit modules
load_dotenv()

# CRITICAL: Ensure Chainlit auth secret is set from .env
# Chainlit looks for this environment variable at startup
if "CHAINLIT_AUTH_SECRET" in os.environ:
    print(f"✅ CHAINLIT_AUTH_SECRET loaded from .env")
else:
    print("⚠️  WARNING: CHAINLIT_AUTH_SECRET not found in environment!")

# Import working agents
from agents_fixed import query_with_memory, conversation_memory

# --- 1. DATA LAYER CONFIGURATION (SQLite) ---
# CRITICAL: This decorator registers the data layer for chat history
@cl.data_layer
def get_data_layer():
    """Initialize and return the SQLAlchemy data layer"""
    return SQLAlchemyDataLayer(conninfo="sqlite+aiosqlite:///.chainlit/chainlit.db")

# Simple authentication to enable chat history sidebar
# This creates a default "guest" user that enables data persistence
@cl.password_auth_callback
def auth_callback(username: str, password: str):
    # Hardcoded check for admin/admin
    if (username, password) == ("admin", "admin"):
        return cl.User(
            identifier="admin", 
            metadata={"role": "admin", "provider": "credentials"}
        )
    else:
        # If they type anything else, login fails (Access Denied)
        return None

@cl.on_chat_resume
async def on_chat_resume(thread: ThreadDict):
    """Resume a persisted chat thread - CRITICAL: Restores conversation memory"""
    # Get the thread ID and restore session
    thread_id = thread.get("id")
    session_id = f"resumed_{thread_id}"
    cl.user_session.set("session_id", session_id)
    
    # Don't show welcome message on resume
    cl.user_session.set("first_message", False)
    
    # CRITICAL: Restore conversation memory from thread history
    # This ensures the RAG agent has context from previous messages
    steps = thread.get("steps", [])
    
    # Create new session in conversation memory
    conversation_memory.create_session(session_id)
    
    # Iterate through thread steps and rebuild conversation context
    for step in steps:
        step_type = step.get("type")
        step_output = step.get("output", "")
        
        # User messages
        if step_type == "user_message":
            conversation_memory.add_message(session_id, "user", step_output)
        
        # Assistant/AI messages
        elif step_type == "assistant_message" or step_type == "ai_message":
            conversation_memory.add_message(session_id, "assistant", step_output)
    
    # Chainlit automatically displays previous messages from the database
    # No need to manually send messages - the UI will show the history


def format_agent_steps(result: Dict[str, Any]) -> str:
    """Format agent pipeline trace as steps"""
    steps_text = "### 🔄 Agent Pipeline\n\n"
    
    # Step 1: Router
    steps_text += f"**📍 Step 1: Router Agent**\n"
    steps_text += f"- Category: {result['category'].replace('_', ' ').title()}\n"
    steps_text += f"- Confidence: {result['confidence']}%\n"
    steps_text += f"- Intent: {result.get('intent', 'Query classification')}\n\n"
    
    # Step 2: Query Rewriter
    steps_text += f"**✏️ Step 2: Query Rewriter Agent**\n"
    steps_text += f"- Optimized Queries: {len(result.get('rewritten_queries', []))} variations\n"
    if result.get('rewritten_queries'):
        steps_text += f"- Example: \"{result['rewritten_queries'][0][:60]}...\"\n\n"
    
    # Step 3: Retriever
    steps_text += f"**🔍 Step 3: Retriever Agent**\n"
    steps_text += f"- Documents Retrieved: {result['documents_retrieved']}\n"
    steps_text += f"- Vector Search: ChromaDB similarity search\n"
    steps_text += f"- Embedding Model: all-MiniLM-L6-v2\n\n"
    
    # Step 4: Grader
    steps_text += f"**⭐ Step 4: Grader Agent**\n"
    steps_text += f"- Relevant Docs: {result['documents_graded']}/{result['documents_retrieved']}\n"
    steps_text += f"- Avg Relevance: {result['avg_relevance_score']:.1f}%\n"
    confidence = 'High' if result['avg_relevance_score'] > 70 else 'Medium' if result['avg_relevance_score'] > 50 else 'Low'
    steps_text += f"- Confidence: {confidence}\n\n"
    
    # Step 5: Generator
    steps_text += f"**💬 Step 5: Generator Agent**\n"
    steps_text += f"- Model: Gemini 2.0 Flash Lite\n"
    steps_text += f"- Temperature: 0.3\n"
    steps_text += f"- Sources Used: {len(result.get('sources', []))}\n"
    
    return steps_text


@cl.on_chat_start
async def on_chat_start():
    """Initialize chat session"""
    # Create unique session ID
    session_id = f"session_{datetime.now().timestamp()}"
    cl.user_session.set("session_id", session_id)
    
    # Set flag to indicate first message
    cl.user_session.set("first_message", True)
    
    # Welcome message (only shown once)
    welcome_msg = f"""# 🤖 Welcome to TechStream AI Support!

I'm your **Advanced Multi-Agent AI Assistant**, powered by 5 specialized AI agents working together to provide accurate, context-aware support.

### 🎯 What I Can Help You With:
- 🌐 Internet connectivity and troubleshooting
- 📦 Service plans and pricing
- 🔧 Technical support issues
- 📞 Account and billing questions
- 💬 General inquiries

### 🤖 How It Works:
1. **Router Agent** - Classifies your question
2. **Query Rewriter** - Optimizes search queries
3. **Retriever Agent** - Finds relevant information
4. **Grader Agent** - Validates document relevance
5. **Generator Agent** - Creates personalized responses

---

**Session ID:** `{session_id[:30]}...`

**📊 View detailed traces:** [LangFuse Dashboard](https://us.cloud.langfuse.com)

---

💡 **Try asking:** "My internet is slow, how can I fix it?"
"""
    
    await cl.Message(content=welcome_msg).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Handle incoming messages"""
    
    # Get session ID
    session_id = cl.user_session.get("session_id")
    
    # Check if this is the first message (skip welcome on subsequent messages)
    is_first = cl.user_session.get("first_message", False)
    if is_first:
        cl.user_session.set("first_message", False)
    
    # Create thinking message with steps
    thinking_msg = cl.Message(content="")
    await thinking_msg.send()
    
    # Show processing steps
    steps = [
        "🤔 Analyzing your question...",
        "🔄 Routing through specialized agents...",
        "🔍 Searching knowledge base...",
        "⭐ Validating relevance...",
        "💬 Generating response..."
    ]
    
    for i, step in enumerate(steps, 1):
        thinking_msg.content = f"**Processing ({i}/{len(steps)})**\n\n{step}"
        await thinking_msg.update()
        
    try:
        # Process through multi-agent system
        result = query_with_memory(message.content, session_id)
        
        # Create main response message with spacing
        response_msg = cl.Message(content="")
        
        # Add the answer with spacing
        response_msg.content = "\n" + result['answer'] + "\n"
        await response_msg.send()
        
        # Create expandable agent trace
        agent_trace = format_agent_steps(result)
        
        # Send agent pipeline as a separate collapsible message
        trace_msg = cl.Message(
            content=agent_trace,
            author="Agent Pipeline"
        )
        await trace_msg.send()
        
        # Add source citations if available
        if result.get('sources'):
            sources_text = "\n### 📚 Source Documents\n\n"
            for i, source in enumerate(result['sources'], 1):
                sources_text += f"**[{i}]** {source}\n"
            sources_text += "\n"
            
            sources_msg = cl.Message(
                content=sources_text,
                author="Sources"
            )
            await sources_msg.send()
        
        # Add observability traces for all 4 tools
        trace_content = "\n### 📊 View Detailed Traces in Observability Tools\n\n"
        trace_content += "**1. 🔵 LangFuse** (Cloud Tracing)\n"
        trace_content += f"   → [View Session Traces](https://us.cloud.langfuse.com)\n"
        trace_content += f"   → Session ID: `{session_id}`\n\n"
        
        trace_content += "**2. 🟠 Phoenix** (Local Dashboard)\n"
        trace_content += "   → [Open Phoenix UI](http://localhost:6006)\n"
        trace_content += "   → Real-time trace visualization & debugging\n\n"
        
        trace_content += "**3. 🟢 LangSmith** (Official LangChain)\n"
        trace_content += "   → [View in LangSmith](https://smith.langchain.com)\n"
        trace_content += "   → Project: `TechStream-AI-Support`\n\n"
        
        trace_content += "**4. 🔴 OpenLLMetry** (Traceloop)\n"
        trace_content += "   → [View in Traceloop](https://app.traceloop.com)\n"
        trace_content += "   → OpenTelemetry-based monitoring\n\n"
        
        trace_content += "---\n"
        trace_content += "*💡 Tip: Each tool provides different insights - explore all 4 for comprehensive monitoring!*\n"
        
        trace_link_msg = cl.Message(
            content=trace_content,
            author="Observability"
        )
        await trace_link_msg.send()
        
        # Remove thinking message
        await thinking_msg.remove()
        
    except Exception as e:
        error_msg = str(e)
        
        # 1. Remove the "Thinking..." spinner so it doesn't get stuck in history
        await thinking_msg.remove()
        
        # 2. Determine the correct error message
        final_error_content = ""
        if "429" in error_msg or "quota" in error_msg.lower() or "ResourceExhausted" in error_msg:
            # Extract retry time if available
            retry_time = "~60 seconds"
            if "retry in" in error_msg.lower():
                import re
                match = re.search(r'retry in (\d+\.?\d*)', error_msg.lower())
                if match:
                    retry_time = f"~{int(float(match.group(1)))} seconds"
            
            final_error_content = f"""## 🚫 API Quota Exceeded

**You've reached the Gemini API free tier limit (200 requests/day).**

### 📊 What Happened:
- **Limit:** 200 requests per day for `gemini-2.0-flash-lite`
- **Status:** Daily quota exhausted
- **Reset:** Wait approximately **{retry_time}** or until next day

### 💡 Solutions:

**Option 1: Wait & Retry** ⏰
- Free tier resets after the wait time shown above
- Or wait until tomorrow for fresh quota

**Option 2: Get a New API Key** 🔑
- Visit [Google AI Studio](https://aistudio.google.com/apikey)
- Create a new API key
- Update your `.env` file with the new key

**Option 3: Enable Billing** 💳
- [Enable billing](https://console.cloud.google.com/billing) on your Google Cloud project
- Upgrade to paid tier for higher limits
- Free trial credits may be available

### 📚 Learn More:
- [Gemini API Rate Limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Monitor Usage](https://ai.dev/usage?tab=rate-limit)

---
*💡 Tip: Consider switching to `gemini-1.5-flash` which has higher free tier limits*

*(This error is now saved to history)*"""
        
        elif "expired" in error_msg.lower() or "invalid" in error_msg.lower():
            final_error_content = """## 🔑 API Key Issue

**Your Google API key is expired or invalid.**

### Solutions:
1. Generate a new API key at [Google AI Studio](https://aistudio.google.com/apikey)
2. Update the `GOOGLE_API_KEY` in your `.env` file
3. Restart the Chainlit app

Need help? Check the error logs for more details."""
        
        else:
            final_error_content = f"""## ❌ Error Occurred

**Something went wrong while processing your request.**

### Error Details:
```
{error_msg[:500]}
```

### What to try:
- Rephrase your question
- Wait a moment and try again
- Check the terminal logs for detailed error information
- Contact support if the issue persists

### 📊 Observability:
Check the observability dashboards for detailed traces:
- [LangFuse](https://us.cloud.langfuse.com)
- [Phoenix](http://localhost:6006)
- [LangSmith](https://smith.langchain.com)"""
        
        # 3. CRITICAL: Send as a NEW message so it saves to the database
        await cl.Message(
            content=final_error_content,
            author="System Error"
        ).send()
@cl.on_chat_end
async def on_chat_end():
    """Handle chat session end"""
    session_id = cl.user_session.get("session_id")
    if session_id:
        # Clear conversation memory
        conversation_memory.clear_session(session_id)
    
    # Don't send a message on chat end - it interferes with chat resume


@cl.action_callback("clear_session")
async def clear_session_callback(action: cl.Action):
    """Handle clear session action"""
    session_id = cl.user_session.get("session_id")
    
    if session_id:
        conversation_memory.clear_session(session_id)
        
        # Create new session
        new_session_id = f"session_{datetime.now().timestamp()}"
        cl.user_session.set("session_id", new_session_id)
        
        await cl.Message(
            content=f"✅ **Session cleared!**\n\nNew session: `{new_session_id[:30]}...`"
        ).send()
    
    await action.remove()


# Custom settings for Chainlit
@cl.set_starters
async def set_starters():
    """Set starter/example prompts"""
    return [
        cl.Starter(
            label="🌐 Internet Issues",
            message="My internet connection is very slow, how can I fix it?",
            icon="🌐"
        ),
        cl.Starter(
            label="📦 Service Plans",
            message="What fiber internet plans do you offer?",
            icon="📦"
        ),
        cl.Starter(
            label="💰 Pricing",
            message="How much does the 100 Mbps plan cost per month?",
            icon="💰"
        ),
        cl.Starter(
            label="🔧 Technical Support",
            message="How can I contact technical support?",
            icon="🔧"
        ),
    ]
