import re
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from backend.app.config.settings import settings
from backend.app.utils.logger import logger
from backend.app.tools.normalizer import normalize_youtube_data
from backend.app.models.schemas import NormalizedInputData
from typing import Dict, Any, List, Optional

# --- YouTube Data API Client Setup ---
YOUTUBE_SERVICE = build(
    serviceName="youtube", 
    version="v3", 
    developerKey=settings.YOUTUBE_API_KEY
)

def extract_video_id(url: str) -> str:
    """
    Extracts the 11-character YouTube video ID from various URL formats.
    """
    # 1. Handle standard URLs (youtube.com/watch?v=ID)
    if "v=" in url:
        match = re.search(r'v=([a-zA-Z0-9_-]{11})', url)
        if match:
            return match.group(1)

    # 2. Handle shortened URLs (youtu.be/ID)
    if "youtu.be" in url:
        # Matches the ID after the slash, stopping before ? or &
        match = re.search(r'youtu\.be\/([a-zA-Z0-9_-]{11})', url)
        if match:
            return match.group(1)

    # 3. Handle Shorts (youtube.com/shorts/ID)
    if "shorts/" in url:
        match = re.search(r'shorts\/([a-zA-Z0-9_-]{11})', url)
        if match:
            return match.group(1)

    logger.error("Invalid URL format", url=url)
    raise ValueError(f"Could not extract a valid 11-char YouTube ID from: {url}")

def fetch_youtube_data(url: str) -> NormalizedInputData:
    """
    Fetches raw video, channel, and engagement data from YouTube, then normalizes it.
    """
    try:
        video_id = extract_video_id(url)
    except ValueError as e:
        raise e

    logger.info("Fetching YouTube data initiated", video_id=video_id, url=url)

    # Placeholders for raw data
    video_meta: Dict[str, Any] = {}
    raw_channel_meta: Dict[str, Any] = {}
    raw_comments: List[Dict[str, Any]] = []

    # --- 1. Fetch Video Metadata ---
    try:
        video_response = YOUTUBE_SERVICE.videos().list(
            part='snippet,statistics',
            id=video_id
        ).execute()
        
        if not video_response.get('items'):
            logger.error("Video Not Found", video_id=video_id)
            raise ValueError(f"Video ID {video_id} not found or is private.")
            
        video_meta = video_response['items'][0]
        channel_id = video_meta['snippet']['channelId']
        video_stats = video_meta['statistics']
        
        # Merge video snippet and statistics for normalization
        raw_video_meta = {**video_meta['snippet'], **video_stats}

    except HttpError as e:
        logger.error("YouTube API Error (Video Fetch)", error=str(e))
        raise ConnectionError(f"YouTube API failed to fetch video {video_id}. Status: {e.resp.status}")

    # --- 2. Fetch Channel Metadata ---
    try:
        channel_response = YOUTUBE_SERVICE.channels().list(
            part='snippet,statistics',
            id=channel_id
        ).execute()
        
        if channel_response.get('items'):
            channel_stats = channel_response['items'][0]['statistics']
            raw_channel_meta = {
                **channel_response['items'][0]['snippet'],
                'subscriberCount': channel_stats.get('subscriberCount', 0),
                'channelId': channel_id
            }
        else:
            logger.warning("Channel data unavailable.", channel_id=channel_id)

    except HttpError as e:
        logger.error("YouTube API Error (Channel Fetch)", error=str(e))
        pass 

    # --- 3. Fetch Comments ---
    try:
        comments_response = YOUTUBE_SERVICE.commentThreads().list(
            part='snippet',
            videoId=video_id,
            maxResults=100, 
            textFormat='plainText'
        ).execute()
        
        for item in comments_response.get('items', []):
            snippet = item['snippet']['topLevelComment']['snippet']
            author_data = {
                'authorChannelId': snippet.get('authorChannelId', {}).get('value'),
                'authorDisplayName': snippet.get('authorDisplayName'),
                'publishedAt': snippet.get('publishedAt')
            }
            raw_comments.append(author_data)

    except HttpError as e:
        logger.warning("YouTube API Warning (Comments Restricted)", video_id=video_id, error=str(e))

    # --- 4. Normalize and Return ---
    logger.info("Raw data fetched successfully. Starting normalization.")
    
    return normalize_youtube_data(
        video_id=video_id,
        raw_video_meta=raw_video_meta,
        raw_channel_meta=raw_channel_meta,
        raw_comments=raw_comments,
    )