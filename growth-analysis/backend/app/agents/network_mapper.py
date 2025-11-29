from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
import networkx as nx
from typing import Dict, Any, List

# --- AGENT FUNCTION ---

async def network_mapper_agent(state: AnalysisState) -> AnalysisState:
    """
    Builds the engagement graph using NetworkX based on users and posts.
    Stores the JSON-serializable components in 'findings' and the NetworkX 
    object in a temporary key for the next agent.
    """
    state["current_agent"] = "network_mapper"

    users = state["normalized_data"].users
    engagements = state["normalized_data"].engagements
    post_id = state["normalized_data"].post.postId
    
    # 1. Initialize Graph
    graph = nx.DiGraph()
    
    # 2. Add Nodes (Users and the Post itself)
    graph.add_node(post_id, type='post', suspicious=False)
    for user_id, user_data in users.items():
        is_suspicious_user = user_data.accountAgeDays <= 30 or user_data.isBotPattern
        # Ensure metadata is stored as a standard dictionary
        graph.add_node(user_id, type='user', suspicious=is_suspicious_user, metadata=user_data.model_dump())
        
    # 3. Add Edges (Engagements)
    engagement_count = 0
    for engagement in engagements:
        user_id = engagement.userId
        # Edge from user to post (represents a comment/like/share)
        graph.add_edge(user_id, post_id, type=engagement.eventType, timestamp=engagement.timestamp.isoformat())
        engagement_count += 1
        
    # 4. Store Serializable Data and the Temporary Graph Object
    graph_data = {
        # Store JSON-serializable components for the final report
        "nodes": list(graph.nodes(data=True)),
        "edges": list(graph.edges(data=True)),
        "num_nodes": graph.number_of_nodes(),
        "num_edges": graph.number_of_edges(),
    }
    
    state["findings"]["network_mapping"] = graph_data
    
    action = f"Built graph with {graph_data['num_nodes']} nodes and {graph_data['num_edges']} edges."
    add_timeline_event(state, action, "completed")
    
    # VITAL FIX: Store the NetworkX object in a temporary key that will be deleted later
    state["temp_networkx_graph"] = graph 
    
    state["next_action"] = "cluster_detector" # Move to cluster detection
    
    return state