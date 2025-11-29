from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
import community.community_louvain as community_louvain 
import networkx as nx
from typing import Dict, Any, List, Tuple

# --- Configuration Constants ---
MIN_SUSPICIOUS_CLUSTER_SIZE = 5 
MIN_SUSPICIOUS_DENSITY = 0.6 

# --- Helper Functions ---

def detect_clusters(graph: nx.Graph, post_id: str) -> List[Dict[str, Any]]:
    """
    Applies the Louvain method to detect tightly connected communities (clusters).
    """
    
    # 1. Prepare User Subgraph
    user_nodes = [n for n, data in graph.nodes(data=True) if data.get('type') == 'user']
    if len(user_nodes) < MIN_SUSPICIOUS_CLUSTER_SIZE:
        return []

    user_graph = graph.subgraph(user_nodes).to_undirected() 
    user_graph.remove_nodes_from(list(nx.isolates(user_graph)))
    
    if user_graph.number_of_edges() == 0:
        return []
        
    # 2. Apply Louvain Algorithm
    partition = community_louvain.best_partition(user_graph, weight='weight')
    
    # 3. Process Clusters
    clusters: Dict[int, List[str]] = {}
    for node, cluster_id in partition.items():
        if cluster_id not in clusters:
            clusters[cluster_id] = []
        clusters[cluster_id].append(node)
        
    suspicious_clusters: List[Dict[str, Any]] = [] # <-- VITAL FIX: Correct variable name

    for cluster_id, node_list in clusters.items():
        size = len(node_list)
        if size < MIN_SUSPICIOUS_CLUSTER_SIZE:
            continue
            
        cluster_subgraph = user_graph.subgraph(node_list)
        density = nx.density(cluster_subgraph)
        
        if density >= MIN_SUSPICIOUS_DENSITY:
            # VITAL FIX: Correct variable name
            suspicious_clusters.append({ 
                "id": f"cluster_{cluster_id}",
                "size": size,
                "density": round(density, 4),
                "suspicionScore": min(1.0, (density * 0.5) + (size / 100)),
                "member_ids": node_list
            })
            
    return suspicious_clusters

# --- AGENT FUNCTION ---

async def cluster_detector_agent(state: AnalysisState) -> AnalysisState:
    """
    Detects tightly connected user clusters and flags coordinated behavior.
    """
    state["current_agent"] = "cluster_detector"
    
    # VITAL FIX: Retrieve the graph object from the temporary key
    graph = state.get("temp_networkx_graph") 
    post_id = state["normalized_data"].post.postId

    if graph is None:
        action = "Skipped cluster detection: Network graph not available."
        state["next_action"] = "memory_matcher"
        # VITAL FIX: Delete the key anyway if it exists but is None
        if "temp_networkx_graph" in state:
            del state["temp_networkx_graph"] 
        add_timeline_event(state, action, "completed")
        return state

    # 1. Detect Clusters
    suspicious_clusters = detect_clusters(graph, post_id)
    
    # 2. Update State and Findings
    state["findings"]["suspicious_clusters"] = suspicious_clusters
    
    cluster_presence = len(suspicious_clusters) > 0 and suspicious_clusters[0]['suspicionScore'] > 0.5
    state["signals"]["suspiciousClusterPresence"] = 1.0 if cluster_presence else 0.0

    action = f"Found {len(suspicious_clusters)} clusters (min size {MIN_SUSPICIOUS_CLUSTER_SIZE}). Cluster Presence Score: {state['signals']['suspiciousClusterPresence']:.2f}"
    add_timeline_event(state, action, "completed")
    
    # VITAL FIX: Remove the temporary NetworkX object before returning the state
    if "temp_networkx_graph" in state:
        del state["temp_networkx_graph"] 
        
    state["next_action"] = "memory_matcher"
    
    return state