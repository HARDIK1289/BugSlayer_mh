from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from backend.app.config.settings import settings
import chromadb
from chromadb.utils import embedding_functions
from typing import Dict, Any, List
from datetime import datetime, timezone # FIXED: Added datetime and timezone imports

# --- ChromaDB Setup ---
# Initialize ChromaDB client and embedding function
# NOTE: The embedding function is initialized here but is not strictly used 
# for the simple ID match. It is required by the collection creation logic.
CHROMA_CLIENT = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
EMBEDDING_FUNCTION = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
# Get/create the collection for suspicious users
SUSPICIOUS_USERS_COLLECTION = CHROMA_CLIENT.get_or_create_collection(
    name=settings.CHROMA_COLLECTION,
    embedding_function=EMBEDDING_FUNCTION,
    metadata={"hnsw:space": "cosine"}
)

# --- Configuration Constants ---
MIN_FLAGGED_APPEARANCES = 2 # Minimum times a user must have appeared to be considered a 'repeat booster'

# --- AGENT FUNCTION ---

async def memory_matcher_agent(state: AnalysisState) -> AnalysisState:
    """
    Queries ChromaDB for users previously flagged as suspicious boosters.
    """
    state["current_agent"] = "memory_matcher"

    users = state["normalized_data"].users
    
    # 1. Identify Target Users for Query
    user_ids_to_check = list(users.keys())
    
    repeat_boosters_count = 0
    total_users_checked = len(user_ids_to_check)
    memory_findings: List[Dict[str, Any]] = []

    if total_users_checked == 0:
        logger.info("Skipped memory check: No users to analyze.")
        state["signals"]["repeatBoostersRatio"] = 0.0
        state["next_action"] = "anomaly_scorer"
        add_timeline_event(state, "Skipped memory check.", "completed")
        return state

    try:
        # 2. Query ChromaDB by ID
        results = SUSPICIOUS_USERS_COLLECTION.get(
            ids=user_ids_to_check,
            include=['metadatas'] 
        )
        
        # 3. Process Results
        if results['ids']:
            for user_id, metadata in zip(results['ids'], results['metadatas']):
                # Mocking logic: We assume metadata exists if they were previously flagged
                appearance_count = metadata.get('appearance_count', 1) 
                
                if appearance_count >= MIN_FLAGGED_APPEARANCES:
                    repeat_boosters_count += 1
                    memory_findings.append({
                        "userId": user_id,
                        "appearedInPosts": appearance_count,
                        "lastFlagged": metadata.get('last_flagged', datetime.now(timezone.utc).isoformat()),
                        "suspicionScore": metadata.get('suspicion_score', 0.9)
                    })
        
    except Exception as e:
        logger.error("ChromaDB Query Failed", error=str(e))
        
    # 4. Calculate Final Signal
    repeat_boosters_ratio = repeat_boosters_count / total_users_checked
    state["signals"]["repeatBoostersRatio"] = round(repeat_boosters_ratio, 4)
    state["memory_context"]["repeatBoosters"] = memory_findings
    
    action = f"Memory check complete. Found {repeat_boosters_count} repeat boosters ({repeat_boosters_ratio:.2f} ratio)."
    add_timeline_event(state, action, "completed")
    
    # After memory check, proceed to the final scoring aggregation
    state["next_action"] = "anomaly_scorer"
    
    return state