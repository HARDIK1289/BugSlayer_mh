from pydantic import BaseModel, Field, conint, conlist
from datetime import datetime
from typing import Optional, Dict, List, Literal, Annotated

# Use Annotated for cleaner type definitions when combining types and constraints
PositiveInt = Annotated[int, Field(ge=0)]

# --- 1. Basic Metadata Models ---

class UserMetadata(BaseModel):
    """Normalized metadata for an engaging user."""
    userId: str
    username: Optional[str] = None
    
    # CORRECTED: Use PositiveInt type alias for cleaner syntax
    accountAgeDays: PositiveInt = 0
    followerCount: PositiveInt = 0
    
    reputationScore: float = 0.0  # e.g., Reddit Karma or YouTube engagement history
    isBotPattern: bool = False

class EngagementEvent(BaseModel):
    """Normalized single engagement event (like, comment, view)."""
    eventType: Literal["view", "like", "comment", "share"]
    timestamp: datetime
    userId: str

class PostMetadata(BaseModel):
    """Normalized metadata for the central viral post/video."""
    postId: str
    platform: Literal["youtube", "reddit", "json"]
    url: str
    title: str
    publishTime: datetime
    
    # CORRECTED: Use PositiveInt type alias for cleaner syntax
    viewCount: PositiveInt = 0
    likeCount: PositiveInt = 0
    commentCount: PositiveInt = 0
    
class ChannelMetadata(BaseModel):
    """Normalized metadata for the post creator's channel/account."""
    channelId: str
    channelName: str
    
    # CORRECTED: Use PositiveInt type alias for cleaner syntax
    subscribers: PositiveInt = 0

# --- 2. Normalized Input Data Structure ---

class NormalizedInputData(BaseModel):
    """Unified structure holding all raw data after ingestion."""
    post: PostMetadata
    channel: ChannelMetadata
    
    # CORRECTED: Use list[EngagementEvent] and place conlist/Field in the default metadata
    engagements: List[EngagementEvent] = Field(default_factory=list)
    users: Dict[str, UserMetadata] = Field(default_factory=dict) # Key: userId

# --- 3. Input Model for the API Endpoint ---

class AnalysisRequest(BaseModel):
    """Model for the initial API request."""
    sessionId: str
    input_type: Literal["youtube_url", "reddit_url", "json_file"]
    input_value: str