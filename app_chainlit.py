"""
TechStream AI Support - Chainlit Implementation
Multi-Agent RAG System with LangFuse Tracing
"""

import os
import chainlit as cl
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import working agents
from agents_fixed import query_with_memory, conversation_memory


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
    
    # Welcome message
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
        
        # Create main response message
        response_msg = cl.Message(content="")
        
        # Add the answer
        response_msg.content = result['answer']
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
            sources_text = "### 📚 Source Documents\n\n"
            for i, source in enumerate(result['sources'], 1):
                sources_text += f"**[{i}]** {source}\n"
            
            sources_msg = cl.Message(
                content=sources_text,
                author="Sources"
            )
            await sources_msg.send()
        
        # Add observability traces for all 4 tools
        trace_content = "### 📊 View Detailed Traces in Observability Tools\n\n"
        trace_content += "**1. 🔵 LangFuse** (Cloud Tracing)\n"
        trace_content += f"   → [View Session Traces](https://us.cloud.langfuse.com)\n"
        trace_content += f"   → Session ID: `{session_id}`\n\n"
        
        trace_content += "**2. 🟠 Phoenix** (Local Dashboard)\n"
        trace_content += "   → [Open Phoenix UI](http://localhost:6006)\n"
        trace_content += "   → Real-time trace visualization & debugging\n\n"
        
        trace_content += "**3. 🟢 LangSmith** (Official LangChain)\n"
        trace_content += "   → [View in LangSmith](https://smith.langchain.com)\n"
        trace_content += "   → Project: `TechStream-AI-Support`\n\n"
        
        trace_content += "**4. 🔴 OpenLLMetry** (Traceloop)\n"
        trace_content += "   → [View in Traceloop](https://app.traceloop.com)\n"
        trace_content += "   → OpenTelemetry-based monitoring\n\n"
        
        trace_content += "---\n"
        trace_content += "*💡 Tip: Each tool provides different insights - explore all 4 for comprehensive monitoring!*"
        
        trace_link_msg = cl.Message(
            content=trace_content,
            author="Observability"
        )
        await trace_link_msg.send()
        
        # Remove thinking message
        await thinking_msg.remove()
        
    except Exception as e:
        error_msg = str(e)
        
        # Check for rate limit
        if "429" in error_msg or "quota" in error_msg.lower():
            error_response = """## ⚠️ Rate Limit Reached

**Gemini API free tier quota exceeded.**

### Solutions:
1. ⏰ **Wait 60 seconds** (quota resets automatically)
2. 🔑 Enable billing on your Google AI API key
3. 🔄 Use a different API key

Please try again in a moment!"""
        else:
            error_response = f"""## ❌ Error Occurred

**Error:** {error_msg}

Please try rephrasing your question or contact support if the issue persists."""
        
        thinking_msg.content = error_response
        await thinking_msg.update()


@cl.on_chat_end
async def on_chat_end():
    """Handle chat session end"""
    session_id = cl.user_session.get("session_id")
    if session_id:
        # Clear conversation memory
        conversation_memory.clear_session(session_id)
    
    await cl.Message(
        content="👋 **Session ended.** Thank you for using TechStream AI Support!"
    ).send()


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
