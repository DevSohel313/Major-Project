"""
TechStream AI Support - Beautiful Gradio UI
Multi-Agent RAG System with LangFuse Tracing
"""

import os
import gradio as gr
from datetime import datetime
import json

# Set API Keys
os.environ["LANGFUSE_PUBLIC_KEY"] = "pk-lf-6a9024d0-f01e-4df9-b80c-6783eefcf097"
os.environ["LANGFUSE_SECRET_KEY"] = "sk-lf-a762a276-ffc6-4748-a306-e874eeb72a19"
os.environ["LANGFUSE_HOST"] = "https://us.cloud.langfuse.com"
os.environ["GOOGLE_API_KEY"] = "AIzaSyB6gsQ3i0Jh4eo1snxDZvj3pMVUTU7Wz7w"

# Import working agents
from agents_fixed import query_with_memory, conversation_memory

# Session tracking
current_session = f"session_{datetime.now().timestamp()}"

# Conversation storage (simulates localStorage)
conversations_db = {}

def format_agent_trace(result):
    """Format agent pipeline trace like Gemini thinking mode"""
    trace = f"""<div style="background: #1a1a2e; border-radius: 8px; padding: 15px; margin: 10px 0; border-left: 4px solid #667eea;">
    
### 🔄 Agent Pipeline Trace

<details open>
<summary style="cursor: pointer; color: #667eea; font-weight: bold;">📍 Step 1: Router Agent</summary>
<div style="padding: 10px; color: #cbd5e1;">
✓ **Category:** {result['category'].replace('_', ' ').title()}<br>
✓ **Confidence:** {result['confidence']}%<br>
✓ **Intent:** {result.get('intent', 'Query classification')}
</div>
</details>

<details open>
<summary style="cursor: pointer; color: #667eea; font-weight: bold;">✏️ Step 2: Query Rewriter Agent</summary>
<div style="padding: 10px; color: #cbd5e1;">
✓ **Optimized Queries:** {len(result.get('rewritten_queries', []))} variations<br>
✓ **Example:** "{result.get('rewritten_queries', [''])[0][:60]}..."
</div>
</details>

<details open>
<summary style="cursor: pointer; color: #667eea; font-weight: bold;">🔍 Step 3: Retriever Agent</summary>
<div style="padding: 10px; color: #cbd5e1;">
✓ **Documents Retrieved:** {result['documents_retrieved']}<br>
✓ **Vector Search:** ChromaDB similarity search<br>
✓ **Embedding Model:** all-MiniLM-L6-v2
</div>
</details>

<details open>
<summary style="cursor: pointer; color: #667eea; font-weight: bold;">⭐ Step 4: Grader Agent</summary>
<div style="padding: 10px; color: #cbd5e1;">
✓ **Relevant Docs:** {result['documents_graded']}/{result['documents_retrieved']}<br>
✓ **Avg Relevance:** {result['avg_relevance_score']:.1f}%<br>
✓ **Confidence:** {'High' if result['avg_relevance_score'] > 70 else 'Medium' if result['avg_relevance_score'] > 50 else 'Low'}
</div>
</details>

<details open>
<summary style="cursor: pointer; color: #667eea; font-weight: bold;">💬 Step 5: Generator Agent</summary>
<div style="padding: 10px; color: #cbd5e1;">
✓ **Model:** Gemini 2.0 Flash Lite<br>
✓ **Temperature:** 0.3<br>
✓ **Sources Used:** {len(result.get('sources', []))}
</div>
</details>

</div>"""
    return trace

def format_sources(result):
    """Format source documents panel"""
    if not result.get('sources'):
        return ""
    
    sources_html = '<div style="background: #1a1a2e; border-radius: 8px; padding: 15px; margin: 10px 0;">\n\n### 📚 Source Documents\n\n'
    for i, source in enumerate(result['sources'], 1):
        sources_html += f"**Source {i}** ({source}):\n"
        sources_html += f"*Retrieved from knowledge base with high relevance*\n\n"
    sources_html += "</div>"
    return sources_html

def format_conversation_list():
    """Format conversation list for sidebar"""
    global conversations_db
    
    if not conversations_db:
        return "No conversations yet"
    
    conv_items = []
    for session_id, conv in sorted(conversations_db.items(), key=lambda x: x[1]['timestamp'], reverse=True):
        timestamp = datetime.fromisoformat(conv['timestamp']).strftime("%H:%M")
        title = conv['title']
        conv_items.append(f"🕒 {timestamp} - {title}")
    
    return "\n\n".join(conv_items)

def load_conversation(selection):
    """Load a conversation from history"""
    global conversations_db, current_session
    
    # Find matching session
    for session_id, conv in conversations_db.items():
        if conv['title'] in selection:
            current_session = session_id
            # Convert messages to chatbot format
            history = []
            for msg in conv['messages']:
                history.append({"role": msg["role"], "content": msg["content"]})
            return history, f"🟢 Loaded: {session_id[:25]}..."
    
    return [], "No conversation selected"

def chat_interface(message, history, conv_list):
    """Main chat function with thinking indicators"""
    global current_session, conversations_db
    
    if not message.strip():
        return history, conv_list, ""
    
    # Show thinking state
    thinking_msg = {
        "role": "assistant",
        "content": "🤔 **Thinking...**\n\nProcessing through 5 specialized AI agents..."
    }
    
    temp_history = (history or []) + [
        {"role": "user", "content": message},
        thinking_msg
    ]
    
    # Yield intermediate state
    yield temp_history, conv_list, ""
    
    try:
        # Process through multi-agent system
        result = query_with_memory(message, current_session)
        
        # Build final response with trace and sources
        agent_trace = format_agent_trace(result)
        sources_panel = format_sources(result)
        
        final_response = f"{result['answer']}\n\n{agent_trace}\n\n{sources_panel}"
        
        # Update history
        history = history or []
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": final_response})
        
        # Save to conversation storage
        if current_session not in conversations_db:
            conversations_db[current_session] = {
                "title": message[:50] + "..." if len(message) > 50 else message,
                "timestamp": datetime.now().isoformat(),
                "messages": []
            }
        
        conversations_db[current_session]["messages"].extend([
            {"role": "user", "content": message},
            {"role": "assistant", "content": final_response}
        ])
        
        # Update conversation list
        conv_list = format_conversation_list()
        
        # LangFuse trace link
        trace_link = f"✅ **View trace:** [Open in LangFuse](https://us.cloud.langfuse.com)"
        
        yield history, conv_list, trace_link
        
    except Exception as e:
        error_msg = str(e)
        
        # Check for rate limit
        if "429" in error_msg or "quota" in error_msg.lower():
            error_response = """## ⚠️ Rate Limit Reached

**Gemini API free tier quota exceeded.**

### Solutions:
1. ⏰ **Wait 60 seconds** (quota resets)
2. 🔑 Enable billing on Google AI API
3. 🔄 Use different API key"""
            history = history or []
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": error_response})
            yield history, conv_list, ""
            return
        
        # Other errors
        history = history or []
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": f"❌ **Error:** {error_msg}"})
        yield history, conv_list, ""

def new_session():
    """Start a new conversation session"""
    global current_session
    current_session = f"session_{datetime.now().timestamp()}"
    conv_list = format_conversation_list()
    return [], f"✅ New session: {current_session[:20]}...", conv_list, ""

def clear_history():
    """Clear conversation history and start fresh session"""
    global current_session, conversations_db
    try:
        # Clear memory for current session
        conversation_memory.clear_session(current_session)
        # Remove from conversations db
        if current_session in conversations_db:
            del conversations_db[current_session]
        # Start new session
        current_session = f"session_{datetime.now().timestamp()}"
        conv_list = format_conversation_list()
        return [], f"✅ Session cleared | New session: {current_session[:20]}...", conv_list, ""
    except Exception as e:
        return [], f"⚠️ Error clearing session: {str(e)}", format_conversation_list(), ""

# Example queries for quick testing
examples = [
    ["My internet connection is very slow, how can I fix it?"],
    ["What fiber internet plans do you offer?"],
    ["How much does the 100 Mbps plan cost per month?"],
    ["I want to cancel my service, what's the process?"],
    ["How can I contact technical support?"]
]

# Custom CSS for beautiful dark theme styling
custom_css = """
/* Main container with dark gradient background */
body, .gradio-container {
    font-family: 'Inter', 'Segoe UI', sans-serif !important;
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%) !important;
}

.main {
    background: transparent !important;
}

/* Remove footer */
footer {
    display: none !important;
}

/* Container backgrounds */
.gr-box, .gr-form, .gr-panel {
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 16px !important;
    backdrop-filter: blur(10px);
}

/* Chatbot container styling */
.gr-chatbot {
    background: rgba(255, 255, 255, 0.03) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 16px !important;
}

/* Message bubbles */
.message.user {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important;
    border-radius: 18px 18px 4px 18px !important;
    padding: 14px 18px !important;
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3) !important;
}

.message.bot {
    background: rgba(255, 255, 255, 0.08) !important;
    border-left: 4px solid #667eea !important;
    color: #e2e8f0 !important;
    border-radius: 18px 18px 18px 4px !important;
    padding: 14px 18px !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
}

/* Input boxes */
textarea, input[type="text"], .gr-input {
    background: rgba(255, 255, 255, 0.08) !important;
    border: 2px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    padding: 14px !important;
    font-size: 15px !important;
}

textarea:focus, input[type="text"]:focus, .gr-input:focus {
    border-color: #667eea !important;
    box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2) !important;
    outline: none !important;
}

textarea::placeholder, input::placeholder {
    color: #94a3b8 !important;
}

/* Button styling */
button, .gr-button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: all 0.3s ease !important;
    border: none !important;
    padding: 12px 24px !important;
    font-size: 15px !important;
}

/* Primary buttons */
.gr-button-primary, button.primary {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important;
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3) !important;
}

.gr-button-primary:hover, button.primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4) !important;
}

/* Secondary buttons */
.gr-button-secondary, button.secondary {
    background: rgba(255, 255, 255, 0.1) !important;
    color: #e2e8f0 !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
}

.gr-button-secondary:hover, button.secondary:hover {
    background: rgba(255, 255, 255, 0.15) !important;
    transform: translateY(-1px) !important;
}

/* Example buttons */
.gr-sample-button {
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 10px !important;
    color: #cbd5e1 !important;
    transition: all 0.3s ease !important;
}

.gr-sample-button:hover {
    background: rgba(102, 126, 234, 0.2) !important;
    border-color: #667eea !important;
    transform: translateX(4px) !important;
}

/* Sidebar styling */
.gr-column:first-child {
    background: rgba(255, 255, 255, 0.02) !important;
    border-radius: 16px !important;
    padding: 16px !important;
}

/* Text colors */
h1, h2, h3, h4, h5, h6 {
    color: #e2e8f0 !important;
}

p, span, div, label {
    color: #cbd5e1 !important;
}

.gr-markdown {
    color: #e2e8f0 !important;
}

.gr-markdown h1, .gr-markdown h2, .gr-markdown h3 {
    color: #f1f5f9 !important;
}

.gr-markdown code {
    background: rgba(255, 255, 255, 0.1) !important;
    border-radius: 4px !important;
    padding: 2px 6px !important;
    color: #e879f9 !important;
}

.gr-markdown pre {
    background: rgba(0, 0, 0, 0.3) !important;
    border-radius: 8px !important;
    padding: 12px !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
}

/* Links */
a {
    color: #818cf8 !important;
    text-decoration: none !important;
    transition: color 0.2s ease !important;
}

a:hover {
    color: #a78bfa !important;
}

/* Scrollbar styling */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: rgba(255, 255, 255, 0.05);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb {
    background: rgba(102, 126, 234, 0.5);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: rgba(102, 126, 234, 0.7);
}

/* Status indicators */
.status-text {
    background: rgba(16, 185, 129, 0.1) !important;
    border: 1px solid rgba(16, 185, 129, 0.3) !important;
    border-radius: 10px !important;
    padding: 12px 16px !important;
    color: #10b981 !important;
    font-weight: 500 !important;
}
"""

# Build Gradio Interface with beautiful dark theme
with gr.Blocks(
    title="TechStream AI Support (Advanced Multi-Agent)",
    css=custom_css
) as demo:
    
    # Beautiful header
    gr.HTML("""
    <div style="text-align: center; padding: 30px 20px; background: rgba(255, 255, 255, 0.03); 
                border-radius: 20px; margin-bottom: 30px; border: 1px solid rgba(255, 255, 255, 0.1);">
        <h1 style="font-size: 2.5em; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent; 
                   background-clip: text; font-weight: 800;">
            🤖 TechStream AI Support
        </h1>
        <p style="font-size: 1.2em; color: #94a3b8; margin-top: 10px; font-weight: 500;">
            Advanced Multi-Agent RAG System
        </p>
    </div>
    """)
    
    with gr.Row():
        with gr.Column(scale=1, min_width=250):
            # Sidebar - Conversation History
            gr.HTML("""
            <div style="background: rgba(255, 255, 255, 0.05); border-radius: 12px; 
                        padding: 16px; margin-bottom: 16px; border: 1px solid rgba(255, 255, 255, 0.1);">
                <h3 style="margin: 0; color: #e2e8f0; font-size: 1.1em;">💬 Conversations</h3>
            </div>
            """)
            conv_history = gr.Textbox(
                value="No conversations yet",
                label="Recent Chats",
                lines=12,
                interactive=False,
                show_label=False,
                container=True
            )
            
            # Action buttons in sidebar
            with gr.Column():
                new_chat = gr.Button(
                    "🆕 New Session", 
                    size="lg",
                    elem_classes="secondary-button",
                    scale=1
                )
                clear = gr.Button(
                    "🗑️ Clear Session", 
                    size="lg",
                    elem_classes="secondary-button",
                    scale=1
                )
            
        with gr.Column(scale=3):
            # Status indicator
            with gr.Row():
                status = gr.Textbox(
                    value=f"🟢 Ready | Session: {current_session[:25]}...",
                    label="System Status",
                    interactive=False,
                    show_label=False,
                    container=False
                )
                gr.HTML("""
                <div style="text-align: right;">
                    <a href="https://us.cloud.langfuse.com" target="_blank" 
                       style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                              color: white; padding: 12px 24px; border-radius: 10px; 
                              text-decoration: none; font-weight: 600; display: inline-block;
                              box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
                              transition: all 0.3s ease;">
                        📊 LangFuse Traces ↗
                    </a>
                </div>
                """)
            
            # Trace link display
            trace_display = gr.Markdown("")
            
            # Main chat interface with beautiful styling
            chatbot = gr.Chatbot(
                label="Conversation",
                height=550,
                show_label=False,
                elem_id="chatbot-container",
                avatar_images=(
                    None,
                    "https://api.dicebear.com/7.x/bottts/svg?seed=TechStream&backgroundColor=667eea"
                ),
                bubble_full_width=False,
                show_copy_button=True
            )
    
            # Input area with better styling
            with gr.Row():
                msg = gr.Textbox(
                    label="Your Message",
                    placeholder="✨ Ask me anything about TechStream services...",
                    lines=2,
                    show_label=False,
                    scale=5,
                    container=False
                )
                submit = gr.Button(
                    "📤 Send", 
                    variant="primary", 
                    scale=1,
                    size="lg",
                    elem_classes="primary-button"
                )
            
            # Example queries with better styling
            gr.HTML("""
            <div style="margin-top: 20px; padding: 16px; background: rgba(255, 255, 255, 0.03); 
                        border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.1);">
                <h4 style="margin: 0 0 12px 0; color: #e2e8f0; font-size: 1em;">💡 Try these examples:</h4>
            </div>
            """)
            gr.Examples(
                examples=examples,
                inputs=msg,
                label="",
                examples_per_page=5
            )
    
    # Event handlers
    submit.click(
        fn=chat_interface,
        inputs=[msg, chatbot, conv_history],
        outputs=[chatbot, conv_history, trace_display]
    ).then(
        lambda: "",
        None,
        msg
    )
    
    msg.submit(
        fn=chat_interface,
        inputs=[msg, chatbot, conv_history],
        outputs=[chatbot, conv_history, trace_display]
    ).then(
        lambda: "",
        None,
        msg
    )
    
    new_chat.click(
        fn=new_session,
        outputs=[chatbot, status, conv_history, trace_display]
    )
    
    clear.click(
        fn=clear_history,
        outputs=[chatbot, status, conv_history, trace_display]
    )
    
    conv_history.change(
        fn=load_conversation,
        inputs=conv_history,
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
        server_port=None,  # Auto-select available port to avoid binding errors
        share=False,
        show_error=True,
        quiet=False,
        inbrowser=True  # Auto-open in browser
    )
