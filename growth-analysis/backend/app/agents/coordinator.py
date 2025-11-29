from langgraph.graph import StateGraph, END
from backend.app.models.state import AnalysisState
# Import all built agents
from backend.app.agents.data_orchestrator import data_source_router_agent, data_ingestion_agent
from backend.app.agents.channel_profiler import channel_profiler_agent
from backend.app.agents.metric_coherence import metric_coherence_agent
from backend.app.agents.timeline_analyzer import timeline_analyzer_agent 
from backend.app.agents.user_profiler import user_profiler_agent 
from backend.app.agents.network_mapper import network_mapper_agent 
from backend.app.agents.cluster_detector import cluster_detector_agent 
from backend.app.agents.memory_matcher import memory_matcher_agent 
from backend.app.agents.anomaly_scorer import anomaly_scorer_agent 
from backend.app.agents.context_scanner import context_scanner_agent 
from backend.app.agents.explanation_generator import explanation_generator_agent 
from backend.app.agents.report_builder import report_builder_agent 

from typing import Literal, Dict, Any, Optional

# --- Termination Agent ---
def termination_agent(state: AnalysisState) -> AnalysisState:
    """Handles termination, either error or completion."""
    state["current_agent"] = "termination_agent"
    print(f"Workflow Terminated. Reason: {state.get('recommended_action', 'Completed.')}")
    return state

# --- Conditional Routing Functions ---

def route_after_ingestion(state: AnalysisState) -> Literal["channel_profiler", "terminate_error"]:
    if state.get("should_continue", True) and state.get("normalized_data") is not None:
        return "channel_profiler"
    return "terminate_error"

def route_after_profiling(state: AnalysisState) -> Literal["timeline_analyzer"]:
    return "timeline_analyzer" 

def route_after_timeline(state: AnalysisState) -> Literal["user_profiler", "network_mapper"]:
    """Routes based on the decision made by the timeline_analyzer agent."""
    if state.get("next_action") == "deep_dive_analysis": 
        return "network_mapper"
    return "user_profiler" 

def route_after_user_profiling(state: AnalysisState) -> Literal["network_mapper", "memory_matcher"]:
    """Routes based on the decision made by the user_profiler agent."""
    return state.get("next_action", "memory_matcher")

def route_after_scorer(state: AnalysisState) -> Literal["context_scanner", "explanation_generator"]:
    """Routes based on the decision made by the anomaly_scorer agent."""
    return state.get("next_action", "explanation_generator")
    
def route_after_report_builder(state: AnalysisState) -> Literal["done"]:
    """Final check to end the graph."""
    return "done"


# --- WORKFLOW BUILDER ---

def build_workflow():
    """Builds and compiles the GroundTruth LangGraph workflow."""
    
    workflow = StateGraph(AnalysisState)

    # 2. Add Nodes
    workflow.add_node("data_source_router", data_source_router_agent)
    workflow.add_node("data_ingestion_agent", data_ingestion_agent)
    workflow.add_node("channel_profiler", channel_profiler_agent)
    workflow.add_node("metric_coherence", metric_coherence_agent)
    workflow.add_node("timeline_analyzer", timeline_analyzer_agent) 
    workflow.add_node("user_profiler", user_profiler_agent) 
    workflow.add_node("network_mapper", network_mapper_agent) 
    workflow.add_node("cluster_detector", cluster_detector_agent) 
    workflow.add_node("memory_matcher", memory_matcher_agent) 
    workflow.add_node("anomaly_scorer", anomaly_scorer_agent) 
    workflow.add_node("context_scanner", context_scanner_agent) 
    workflow.add_node("explanation_generator", explanation_generator_agent) 
    workflow.add_node("report_builder", report_builder_agent) 
    workflow.add_node("terminate_error", termination_agent) 

    # 3. Define Entry Point
    workflow.set_entry_point("data_source_router")
    
    # 4. Define Edges (Flow)
    
    # Data & Profiling Phase
    workflow.add_edge("data_source_router", "data_ingestion_agent")
    workflow.add_conditional_edges("data_ingestion_agent", route_after_ingestion, {"channel_profiler": "channel_profiler", "terminate_error": "terminate_error"})
    workflow.add_edge("channel_profiler", "metric_coherence")
    workflow.add_conditional_edges("metric_coherence", route_after_profiling, {"timeline_analyzer": "timeline_analyzer"})

    # Timeline/User Analysis Phase
    workflow.add_conditional_edges("timeline_analyzer", route_after_timeline, {"user_profiler": "user_profiler", "network_mapper": "network_mapper"})
    workflow.add_conditional_edges("user_profiler", route_after_user_profiling, {"network_mapper": "network_mapper", "memory_matcher": "memory_matcher"})
    
    # Network Mapping Phase
    workflow.add_edge("network_mapper", "cluster_detector")
    workflow.add_edge("cluster_detector", "memory_matcher")
    
    # Synthesis Phase
    workflow.add_edge("memory_matcher", "anomaly_scorer")
    workflow.add_conditional_edges("anomaly_scorer", route_after_scorer, {"context_scanner": "context_scanner", "explanation_generator": "explanation_generator"})
    
    # Context scan joins the main line
    workflow.add_edge("context_scanner", "explanation_generator")

    workflow.add_edge("explanation_generator", "report_builder")
    
    # Final Termination
    workflow.add_conditional_edges("report_builder", route_after_report_builder, {"done": END})
    
    # Error Path -> END
    workflow.add_edge("terminate_error", END)
    
    # 5. Compile the Graph
    app = workflow.compile()
    return app

# Initialize the workflow application instance
groundtruth_app = build_workflow()