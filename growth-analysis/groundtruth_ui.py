import streamlit as st
import asyncio
import json
from backend.app.agents.coordinator import groundtruth_app
from backend.app.database.mongodb import connect_to_mongo, close_mongo_connection
from uuid import uuid4
from datetime import datetime
from typing import Any # Added missing import

st.set_page_config(page_title="GroundTruth Engine", page_icon="🔍", layout="wide")

# --- Helper: Initialize Resources ---
@st.cache_resource
def init_resources():
    return True

# --- Helper: Run Analysis ---
async def run_analysis(input_type: str, input_data: Any):
    await connect_to_mongo()
    try:
        session_id = str(uuid4())
        
        # Prepare Input Data
        value_to_send = input_data
        
        # If input is a JSON string (from text area), parse it
        if input_type == "json_file" and isinstance(input_data, str):
             try:
                value_to_send = json.loads(input_data)
             except json.JSONDecodeError:
                return {"error": "Invalid JSON format", "status": "failed"}

        initial_state = {
            "sessionId": session_id, "input_type": input_type, "input_value": value_to_send,
            "normalized_data": None, "channel_baseline": None, "current_agent": "initialization", 
            "findings": {}, "signals": {}, "memory_context": {}, "intermediate_scores": {}, 
            "final_score": None, "tier": None, "confidence": None, "reasoning_bullets": [], 
            "recommended_action": None, "network_graph": None, "should_continue": True, 
            "needs_human_review": False, "scoring_weights": {},
            "process_timeline": [{"step": 0, "agent": "UI", "action": "Started", "timestamp": datetime.now().isoformat(), "status": "completed"}],
        }

        status_text = st.empty()
        progress_bar = st.progress(0)
        final_state = None
        step_count = 0
        
        async for state_update in groundtruth_app.astream(initial_state):
            for node_name, update in state_update.items():
                step_count += 1
                progress_bar.progress(min(step_count * 10, 95))
                status_text.markdown(f"⚡ **Agent Active:** `{node_name}`")
                if final_state is None: final_state = update
                else: final_state.update(update)

        progress_bar.progress(100)
        status_text.success("Analysis Pipeline Finished")
        return final_state

    finally:
        await close_mongo_connection()

# --- UI LAYOUT ---
st.title("🔍 GroundTruth Engine")

with st.form("analysis_form"):
    # Input Type Selector
    input_method = st.radio("Select Data Source:", ["YouTube URL", "Upload JSON File", "Paste JSON Text"], horizontal=True)
    
    user_input = None
    input_type_code = "youtube_url"

    if input_method == "YouTube URL":
        user_input = st.text_input("Enter URL", value="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        input_type_code = "youtube_url"
    
    elif input_method == "Upload JSON File":
        uploaded_file = st.file_uploader("Upload Normalized JSON", type=["json"])
        if uploaded_file is not None:
            try:
                user_input = json.load(uploaded_file)
                input_type_code = "json_file"
                st.caption(f"✅ Loaded file: {uploaded_file.name}")
            except Exception as e:
                st.error(f"Error reading file: {e}")

    elif input_method == "Paste JSON Text":
        user_input = st.text_area("Paste JSON Data", height=300)
        input_type_code = "json_file"

    submitted = st.form_submit_button("Run Analysis", type="primary")

if submitted:
    if not user_input:
        st.warning("Please provide input data.")
    else:
        with st.spinner("Running GroundTruth Agents..."):
            try:
                state = asyncio.run(run_analysis(input_type_code, user_input))
                
                if not state:
                    st.error("System Error: No state returned.")
                    st.stop()

                # --- FAILSAFE REPORT RENDERING ---
                # 1. Check for Critical Failures first
                timeline = state.get("process_timeline", [])
                last_step = timeline[-1] if timeline else {}
                
                if state.get("next_action") == "terminate_error":
                    st.error(f"❌ Analysis Terminated Early")
                    st.error(f"Reason: {state.get('recommended_action')}")
                    with st.expander("Debug Timeline"):
                        st.write(timeline)
                    st.stop()

                # 2. Extract Data (Try final report, fallback to raw state)
                report = state.get("final_report")
                
                # Data fallback logic
                score = 0
                verdict = "Unknown"
                bullets = []
                signals = {}
                context = {}

                if report:
                    # Happy Path: We have a structured report
                    results = report.get("analysisResults", {})
                    context = report.get("channelContext", {})
                    score = results.get("amplificationScore", 0)
                    verdict = results.get("verdict", "Unknown")
                    bullets = results.get("reasoningBullets", [])
                    signals = results.get("signals", {})
                    action = results.get("recommendedAction", "Monitor")
                else:
                    # Fallback Path: Construct UI from raw state findings
                    st.warning("⚠️ Report Builder skipped. Showing raw analysis data.")
                    score = state.get("final_score", 0) or 0
                    signals = state.get("signals", {})
                    context = {"isAnomalousGiant": state.get("findings", {}).get("isAnomalousGiant", False)}
                    bullets = state.get("reasoning_bullets", [])
                    
                    # Calculate verdict manually if missing
                    if score > 70: verdict = "Suspicious"
                    elif score > 30: verdict = "Mixed"
                    else: verdict = "Organic"
                    action = state.get("recommended_action", "Monitor")

                # --- DISPLAY UI ---
                verdict_color = "green"
                if verdict == "Suspicious": verdict_color = "red"
                elif verdict == "Mixed": verdict_color = "orange"

                st.markdown(f"## Verdict: :{verdict_color}[{verdict}]")

                c1, c2, c3 = st.columns(3)
                c1.metric("Amplification Score", f"{score}/100")
                c2.metric("Confidence", f"{state.get('confidence', 0.9):.2f}")
                c3.metric("Tier", str(state.get('tier', 'Unknown')).upper())
                
                st.info(f"**Recommendation:** {action}")

                if context.get("isAnomalousGiant"):
                    st.warning(f"⚠️ **Anomalous Giant Detected** (Incoherent Metrics)")

                st.divider()

                col_a, col_b = st.columns([2, 1])
                with col_a:
                    st.subheader("🤖 AI Reasoning")
                    if bullets:
                        for b in bullets:
                            st.markdown(f"- {b}")
                    else:
                        st.info("No specific reasoning generated.")
                
                with col_b:
                    st.subheader("📊 Signals")
                    st.json(signals)

                with st.expander("View Agent Execution Timeline"):
                    for step in timeline:
                        ts = step.get('timestamp', '')
                        time_str = ts[11:19] if len(ts) > 18 else ts
                        status_icon = "✅" if step.get('status') == 'completed' else "❌"
                        st.write(f"{status_icon} `{time_str}` : **{step.get('agent')}** -> {step.get('action')}")
                
                with st.expander("Inspect Raw Data"):
                    st.write(state)

            except Exception as e:
                st.error(f"UI Error: {e}")
                import traceback
                st.text(traceback.format_exc())