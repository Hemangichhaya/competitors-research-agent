# workflow/graph.py
from langgraph.graph import StateGraph, END
from workflow.state import VendorState
from workflow.nodes import node_ingest, node_classify, node_summarize, node_tag

graph = StateGraph(VendorState)

graph.add_node("ingest", node_ingest)
graph.add_node("classify", node_classify)
graph.add_node("summarize", node_summarize)
graph.add_node("tag", node_tag)

graph.set_entry_point("ingest")
graph.add_edge("ingest", "classify")
graph.add_edge("classify", "summarize")
graph.add_edge("summarize", "tag")
graph.add_edge("tag", END)

multi_agent_graph = graph.compile()
