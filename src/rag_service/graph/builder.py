from langgraph.graph import StateGraph, END
from rag_service.graph.state import RAGState
from rag_service.graph.nodes.classify_scope import classify_scope
from rag_service.graph.nodes.retrieve import retrieve
from rag_service.graph.nodes.generate import generate
from rag_service.graph.nodes.cite import cite
from rag_service.graph.nodes.guardrails import guardrails
from rag_service.config import Settings
from rag_service.prompts.store import PromptStore

def _route_after_classify(state: dict) -> str:
    return "guardrails" if state.get("out_of_scope") else "retrieve"

def build_graph(settings: Settings):
    prompts = PromptStore(settings.prompts_path)

    g = StateGraph(RAGState)
    g.add_node("classify_scope", lambda s: classify_scope(s, settings, prompts))
    g.add_node("retrieve", retrieve)
    g.add_node("generate", lambda s: generate(s, settings, prompts))
    g.add_node("cite", cite)
    g.add_node("guardrails", lambda s: guardrails(s, settings))

    g.set_entry_point("classify_scope")
    g.add_conditional_edges("classify_scope", _route_after_classify,
                            {"retrieve": "retrieve", "guardrails": "guardrails"})
    g.add_edge("retrieve", "generate")
    g.add_edge("generate", "cite")
    g.add_edge("cite", END)
    g.add_edge("guardrails", END)

    return g.compile()