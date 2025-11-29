from backend.app.models.schemas import (
    NormalizedInputData, PostMetadata, ChannelMetadata, 
    EngagementEvent, UserMetadata, AnalysisRequest
)
from datetime import datetime
from typing import Dict, List, Any, Literal
from backend.app.utils.logger import logger

def normalize_youtube_data(
    video_id: str,
    raw_video_meta: Dict[str, Any],
    raw_channel_meta: Dict[str, Any],
    raw_comments: List[Dict[str, Any]],
) -> NormalizedInputData:
    """
    Transforms raw data fetched from YouTube Data API/yt-dlp into the 
    platform-agnostic NormalizedInputData schema.
    """
    platform: Literal["youtube"] = "youtube"
    
    try:
        # --- 1. Normalize Post Metadata ---
        post_data = PostMetadata(
            postId=video_id,
            platform=platform,
            url=f"https://www.youtube.com/watch?v={video_id}",
            title=raw_video_meta.get('title', 'Untitled Video'),
            # Convert ISO format timestamp to datetime object
            publishTime=datetime.fromisoformat(raw_video_meta.get('publishedAt').replace('Z', '+00:00')),
            viewCount=int(raw_video_meta.get('viewCount', 0)),
            likeCount=int(raw_video_meta.get('likeCount', 0)),
            commentCount=len(raw_comments), 
        )

        # --- 2. Normalize Channel Metadata ---
        channel_data = ChannelMetadata(
            channelId=raw_channel_meta.get('channelId'),
            channelName=raw_channel_meta.get('title', 'Unknown Channel'),
            # Subscriber count comes from channel statistics
            subscribers=int(raw_channel_meta.get('subscriberCount', 0)), 
        )
        
        # --- 3. Process Engagements and Users (from comments) ---
        engagements: List[EngagementEvent] = []
        users: Dict[str, UserMetadata] = {}

        for comment in raw_comments:
            # VITAL FIX: Handle both String and Dict formats for authorChannelId
            raw_author_id = comment.get('authorChannelId')
            user_id = None
            
            if isinstance(raw_author_id, dict):
                user_id = raw_author_id.get('value')
            elif isinstance(raw_author_id, str):
                user_id = raw_author_id
                
            # Fallback if ID is missing
            if not user_id:
                user_id = f"user_{comment.get('authorDisplayName')}"

            # Add engagement event (comment)
            engagements.append(EngagementEvent(
                eventType="comment",
                timestamp=datetime.fromisoformat(comment.get('publishedAt').replace('Z', '+00:00')),
                userId=user_id,
            ))
            
            # Add user to dictionary (filling limited metadata from comments)
            if user_id not in users:
                users[user_id] = UserMetadata(
                    userId=user_id,
                    username=comment.get('authorDisplayName'),
                    # We default age/follower counts to 0 as they aren't in comment snippets
                    accountAgeDays=0, 
                    followerCount=0,
                    reputationScore=0.0
                )
                
        
        return NormalizedInputData(
            post=post_data,
            channel=channel_data,
            engagements=engagements,
            users=users,
        )

    except Exception as e:
        logger.error("Normalization Error", platform=platform, error=str(e), post_id=video_id)
        # Re-raise the error as a standard ValueError for the caller (Agent) to handle
        raise ValueError(f"Failed to normalize YouTube data: {e}")

# Placeholder for other platforms
def normalize_reddit_data(raw_data: Dict[str, Any]) -> NormalizedInputData:
    """Placeholder for Reddit normalization."""
    raise NotImplementedError("Reddit normalization not yet implemented.")

def normalize_manual_data(raw_data: Dict[str, Any], input_request: AnalysisRequest) -> NormalizedInputData:
    """Normalizes data loaded from a manual JSON/CSV file."""
    try:
        normalized_data = NormalizedInputData.model_validate(raw_data)
        logger.info("Manual data validated successfully.")
        return normalized_data
    except Exception as e:
        logger.error("Manual Data Validation Error", error=str(e), input_type=input_request.input_type)
        raise ValueError(f"Manual data file failed validation against schema: {e}")