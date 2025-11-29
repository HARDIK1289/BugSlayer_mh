from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from backend.app.database.mongodb import get_database, connect_to_mongo # Added connect_to_mongo
from backend.app.config.settings import settings
from googleapiclient.discovery import build
import pandas as pd
import numpy as np
from typing import Dict, Any, List

# --- YouTube API Client Setup ---
YOUTUBE_SERVICE = build(
    serviceName="youtube", 
    version="v3", 
    developerKey=settings.YOUTUBE_API_KEY
)

CHANNEL_COLLECTION = "channel_baselines"

# --- Helper Functions ---
def calculate_channel_baseline(video_history: List[Dict[str, Any]], current_subs: int) -> Dict[str, Any]:
    if not video_history:
        return {"avgViews": 0, "subscriberToViewRatio": 0, "typicalViewRange": {}, "baselineAgeDays": 0}

    df = pd.DataFrame(video_history)
    df['views'] = pd.to_numeric(df['views'], errors='coerce').fillna(0)
    
    avg_views_sample = df['views'].mean()
    sub_to_view_ratio = (avg_views_sample / current_subs) if current_subs else 0
    
    typical_view_range = {
        "Q25": df['views'].quantile(0.25),
        "Q75": df['views'].quantile(0.75),
        "median": df['views'].median()
    }
    
    return {
        "avgViews": round(avg_views_sample),
        "subscriberToViewRatio": round(sub_to_view_ratio, 4),
        "typicalViewRange": typical_view_range,
        "baselineAgeDays": 0 
    }

# --- AGENT FUNCTION ---
async def channel_profiler_agent(state: AnalysisState) -> AnalysisState:
    state["current_agent"] = "channel_profiler"
    
    if state["normalized_data"] is None:
        return state 
        
    channel_id = state["normalized_data"].channel.channelId
    subscribers = state["normalized_data"].channel.subscribers
    
    # --- FAILSAFE DB CONNECTION ---
    db = get_database()
    if db is None:
        logger.warning("Database connection missing in Agent. Attempting reconnect...")
        await connect_to_mongo()
        db = get_database()
        
    if db is None:
        # If still failing, we skip cache and proceed without crashing
        logger.error("CRITICAL: Could not connect to DB. Skipping baseline cache.")
        cached_baseline = None
    else:
        cached_baseline = await db[CHANNEL_COLLECTION].find_one({"_id": channel_id})
    
    if cached_baseline:
        state["channel_baseline"] = cached_baseline['baseline']
        action = "Loaded channel baseline from cache."
        add_timeline_event(state, action, "completed")
        state["next_action"] = "metric_coherence"
        return state
        
    # --- Fetch History (No Cache Found) ---
    video_history: List[Dict[str, Any]] = []
    try:
        uploads_playlist_id = channel_id.replace('UC', 'UU', 1) 
        playlist_items_response = YOUTUBE_SERVICE.playlistItems().list(
            playlistId=uploads_playlist_id, part='contentDetails', maxResults=20
        ).execute()
        
        video_ids = [item['contentDetails']['videoId'] for item in playlist_items_response['items']]
        
        if video_ids:
            videos_response = YOUTUBE_SERVICE.videos().list(
                part='snippet,statistics', id=','.join(video_ids)
            ).execute()
            
            for item in videos_response['items']:
                video_history.append({
                    "id": item['id'],
                    "views": item['statistics'].get('viewCount', 0),
                })
                
        action = f"Fetched {len(video_history)} historical videos."

    except Exception as e:
        logger.error(f"History fetch failed: {e}")
        action = "Warning: History fetch failed. Using empty baseline."

    # --- Calculate & Cache ---
    baseline = calculate_channel_baseline(video_history, subscribers)
    
    if video_history and db is not None:
        await db[CHANNEL_COLLECTION].replace_one(
            {"_id": channel_id},
            {"_id": channel_id, "baseline": baseline},
            upsert=True
        )
    
    state["channel_baseline"] = baseline
    state["next_action"] = "metric_coherence"
    add_timeline_event(state, action, "completed")
    
    return state