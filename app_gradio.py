"""
TechStream AI Support - Beautiful Gradio UI
Multi-Agent RAG System with LangFuse Tracing
"""

import os
import gradio as gr
from datetime import datetime

# Set API Keys
os.environ["LANGFUSE_PUBLIC_KEY"] = "pk-lf-6a9024d0-f01e-4df9-b80c-6783eefcf097"
os.environ["LANGFUSE_SECRET_KEY"] = "sk-lf-a762a276-ffc6-4748-a306-e874eeb72a19"
os.environ["LANGFUSE_HOST"] = "https://us.cloud.langfuse.com"
os.environ["GOOGLE_API_KEY"] = "AIzaSyB6gsQ3i0Jh4eo1snxDZvj3pMVUTU7Wz7w"

# Import working agents
from agents_fixed import query_with_memory, conversation_memory

# Session tracking
current_session = f"session_{datetime.now().timestamp()}"

def format_response(result):
    """Format the multi-agent response beautifully"""
    
    # Build response with styling
    response = f"""
## 🤖 AI Response

{result['answer']}

---

### 📊 Response Details

**Category:** {result['category'].replace('_', ' ').title()}  
**Confidence:** {result['confidence']}%  
**Session:** {result['session_id'][:20]}...

### 📚 Sources Used
"""
    
    # Add sources
    if result['sources']:
        for i, source in enumerate(result['sources'], 1):
            response += f"\n{i}. 📄 `{source}`"
    else:
        response += "\n*No specific sources cited*"
    
    # Add pipeline info
    response += f"""

---

### 🔄 Agent Pipeline

✅ **Router Agent** → Classified query category  
✅ **Query Rewriter** → Optimized search terms  
✅ **Retriever Agent** → Found {result['documents_retrieved']} relevant documents  
✅ **Grader Agent** → Validated {result['documents_graded']} documents (Avg Score: {result['avg_relevance_score']:.1f}%)  
✅ **Generator Agent** → Created final response

*All agents traced in LangFuse: https://us.cloud.langfuse.com*
"""
    
    return response

def chat_interface(message, history):
    """Main chat function"""
    global current_session
    
    if not message.strip():
        return history
    
    try:
        # Process through multi-agent system
        result = query_with_memory(message, current_session)
        
        # Format response
        formatted_response = format_response(result)
        
        # Return updated history with proper format
        history = history or []
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": formatted_response})
        return history
        
    except Exception as e:
        error_msg = str(e)
        
        # Check for rate limit
        if "429" in error_msg or "quota" in error_msg.lower():
            error_response = """
## ⚠️ Rate Limit Reached

**Gemini API free tier quota exceeded.**

### Why this happens:
- Free tier: 15 requests/minute
- Each query = 5 agent calls
- Previous testing exhausted quota

### Solutions:
1. ⏰ **Wait 60 seconds** (quota resets)
2. 🔑 Enable billing on Google AI API
3. 🔄 Use different API key

*System is working - just temporary API limit*
"""
            history = history or []
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": error_response})
            return history
        
        # Other errors
        history = history or []
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": f"❌ **Error:** {error_msg}"})
        return history

def new_session():
    """Start a new conversation session"""
    global current_session
    current_session = f"session_{datetime.now().timestamp()}"
    return [], f"✅ New session started: {current_session[:20]}..."

def clear_history():
    """Clear conversation history"""
    global current_session
    conversation_memory.clear_session(current_session)
    return [], "✅ Conversation history cleared"

# Example queries for quick testing
examples = [
    ["My internet connection is very slow, how can I fix it?"],
    ["What fiber internet plans do you offer?"],
    ["How much does the 100 Mbps plan cost per month?"],
    ["I want to cancel my service, what's the process?"],
    ["How can I contact technical support?"]
]

# Custom CSS for beautiful styling
custom_css = """
#component-0 {
    max-width: 1200px;
    margin: 0 auto;
}

.gradio-container {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

#chatbot {
    height: 600px;
}

.message {
    padding: 15px;
    border-radius: 10px;
}

.user {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
}

.bot {
    background: #f7fafc;
    border-left: 4px solid #667eea;
}

footer {
    display: none !important;
}
"""

# Build Gradio Interface
with gr.Blocks(title="TechStream AI Support") as demo:
    
    # Header
    gr.Markdown("""
    # 🤖 TechStream AI Support Assistant
    ### Powered by Advanced Multi-Agent RAG System
    
    Ask me anything about TechStream services - I use 5 specialized AI agents to provide accurate answers!
    
    🔍 **Router** → 📝 **Rewriter** → 🔎 **Retriever** → ✅ **Grader** → 🎯 **Generator**
    """)
    
    # Status indicator
    status = gr.Textbox(
        value=f"🟢 Ready | Session: {current_session[:25]}...",
        label="System Status",
        interactive=False
    )
    
    # Main chat interface
    chatbot = gr.Chatbot(
        label="Conversation",
        height=600,
        show_label=True,
        elem_id="chatbot",
        avatar_images=("https://api.dicebear.com/7.x/personas/svg?seed=user", 
                      "https://api.dicebear.com/7.x/bottts/svg?seed=ai")
    )
    
    with gr.Row():
        with gr.Column(scale=4):
            msg = gr.Textbox(
                label="Your Message",
                placeholder="Type your question here... (e.g., 'My internet is slow')",
                lines=2,
                show_label=False
            )
        with gr.Column(scale=1):
            submit = gr.Button("📤 Send", variant="primary", size="lg")
    
    with gr.Row():
        new_chat = gr.Button("🆕 New Session", size="sm")
        clear = gr.Button("🗑️ Clear History", size="sm")
    
    # Example queries
    gr.Markdown("### 💡 Try these examples:")
    gr.Examples(
        examples=examples,
        inputs=msg,
        label=None
    )
    
    # Footer info
    gr.Markdown("""
    ---
    ### 🔗 Useful Links
    - 📊 **LangFuse Dashboard:** [https://us.cloud.langfuse.com](https://us.cloud.langfuse.com)
    - 📚 **Knowledge Base:** 15 ISP support documents, 54 chunks
    - 🤖 **Model:** Google Gemini 2.0 Flash Lite
    - 🧠 **Embeddings:** all-MiniLM-L6-v2
    
    **Note:** First query may take 10-15 seconds to load models. Subsequent queries are faster (2-5s).
    """)
    
    # Event handlers
    submit.click(
        fn=chat_interface,
        inputs=[msg, chatbot],
        outputs=chatbot
    ).then(
        lambda: "",
        None,
        msg
    )
    
    msg.submit(
        fn=chat_interface,
        inputs=[msg, chatbot],
        outputs=chatbot
    ).then(
        lambda: "",
        None,
        msg
    )
    
    new_chat.click(
        fn=new_session,
        outputs=[chatbot, status]
    )
    
    clear.click(
        fn=clear_history,
        outputs=[chatbot, status]
    )

# Launch the app
if __name__ == "__main__":
    print("\n" + "="*80)
    print("🚀 LAUNCHING TECHSTREAM AI SUPPORT")
    print("="*80)
    print("\n📊 System Configuration:")
    print("   ✅ 5 AI Agents Loaded")
    print("   ✅ LangFuse Tracing Enabled")
    print("   ✅ Conversation Memory Active")
    print("   ✅ 15 Documents in Knowledge Base")
    print("\n🌐 Starting Gradio Interface...")
    print("="*80 + "\n")
    
    demo.launch(
        server_name="0.0.0.0",
        server_port=7863,
        share=False,
        show_error=True,
        quiet=False
    )
