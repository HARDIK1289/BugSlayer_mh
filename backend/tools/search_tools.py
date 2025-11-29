import os
from pathlib import Path
from dotenv import load_dotenv
from tavily import TavilyClient
from serpapi import GoogleSearch

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Initialize Tavily
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def perform_web_search(query: str):
    """Searches the web for recent news using Tavily."""
    print(f"🔍 [TOOL] Web Searching for: {query}")
    try:
        response = tavily_client.search(query, search_depth="advanced")
        # Simplify results for the AI
        clean_results = []
        for res in response.get('results', [])[:3]:
            clean_results.append({
                "title": res.get('title'),
                "url": res.get('url'),
                "snippet": res.get('content')
            })
        return clean_results
    except Exception as e:
        return [{"error": str(e)}]

def perform_reverse_image_search(image_url: str):
    """
    Searches for the image source using SerpAPI.
    For Hackathon: We use a Mock if keys are missing or to save credits.
    """
    print(f"🖼️ [TOOL] Reverse Image Searching: {image_url}")
    
    # ⚠️ SAFETY: If no image provided, return empty
    if not image_url or "test" in image_url:
        return {"source": "MOCK", "results": [{"title": "Example Result", "url": "google.com"}]}

    try:
        params = {
            "engine": "google_reverse_image",
            "image_url": image_url,
            "api_key": os.getenv("SERPAPI_API_KEY")
        }
        search = GoogleSearch(params)
        results = search.get_dict()
        
        # Extract meaningful data
        image_results = []
        if "image_results" in results:
            for item in results["image_results"][:3]:
                image_results.append({
                    "title": item.get("title"),
                    "link": item.get("link"),
                    "source": item.get("source")
                })
        return {"source": "SerpAPI", "results": image_results}
        
    except Exception as e:
        return {"error": str(e)}