from rag_service.clients.openai_client import chat_completion
from rag_service.prompts.store import PromptStore

def _build_context(docs):
    chunks = []
    for d in docs[:5]:
        snippet = d.get("content", "")[:800]
        chunks.append(f"[{d.get('doc_id','?')}] {snippet}")
    return "\n\n".join(chunks)

def generate(state: dict, settings, prompts: PromptStore) -> dict:
    if state.get("out_of_scope"):
        state["draft"] = "I don't have information on this topic."
        state["tokens"] = {"prompt": 0, "completion": 0}
        return state

    system = prompts.get("generate.system")
    context = _build_context(state.get("docs", []))
    user = prompts.render("generate.user", QUERY=state.get("query"), CONTEXT=context)

    text, usage = chat_completion(
        system=system,
        user=user,
        model=settings.openai_model_chat,
        temperature=0.2,
        max_tokens=350,
    )
    state["draft"] = text
    state["tokens"] = usage
    return state