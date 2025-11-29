import sys
import os
# Fix path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.agents.graph import app

print("🚀 STARTING AGENT WORKFLOW...")

# 1. Define Inputs (Real user scenario)
inputs = {
    "media_file": "tweet-image.png", # Your test image
    "user_context": "Is this tweet real?",
    "reasoning_steps": [],
    "tools_executed": [],
    "web_search_results": [] # Init empty list
}

# 2. Run the Graph
# We use .invoke() to run it synchronously
try:
    final_state = app.invoke(inputs)
    
    print("\n✅ WORKFLOW FINISHED!")
    print("--------------------------------------------------")
    print(f"🗣️ CLAIM: {final_state['primary_claim']}")
    print(f"📊 REPORT: {final_state['final_report']}")
    print("--------------------------------------------------")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()