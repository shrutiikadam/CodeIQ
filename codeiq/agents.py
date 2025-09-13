from dataclasses import dataclass
from typing import Dict, Any, List

@dataclass
class AgentResponse:
    content: str
    meta: Dict[str, Any]

class ReaderAgent:
    def plan(self, component: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """Decide what info is needed for this component (dependencies, examples, external docs)."""
        plan_text = f"Read {component['fqname']} and gather its dependencies, signature, and docstring needs."
        return AgentResponse(content=plan_text, meta={"needs": ["deps", "signature", "examples"]})

class SearcherAgent:
    def retrieve(self, component: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """Collect internal info from DAG (and external doc hooks in future)."""
        deps = context.get("deps", [])
        return AgentResponse(content=f"Retrieved {len(deps)} deps for {component['fqname']}", meta={"deps": deps})

class WriterAgent:
    def write(self, component: Dict[str, Any], context: Dict[str, Any], role: str = "developer") -> AgentResponse:
        """Generate a Google-style docstring (template-based placeholder for now)."""
        sig = component.get("signature", "()")
        summary = f"{component['fqname']} — auto-generated documentation."
        body = [
            f"Args:",
            f"    ...",
            f"Returns:",
            f"    ...",
            f"Raises:",
            f"    ...",
            f"Examples:",
            f"    # example coming soon",
        ]
        role_note = f"Role: {role}. Focus on {'logic and deps' if role=='developer' else ('I/O & edge cases' if role=='tester' else 'environment & reliability')}"
        doc = "\n".join([summary, "", *body, "", role_note])
        return AgentResponse(content=doc, meta={"role": role})

class VerifierAgent:
    def verify(self, component: Dict[str, Any], doc: str, context: Dict[str, Any]) -> AgentResponse:
        """Basic completeness checks; runtime validation will be added later."""
        required_sections = ["Args:", "Returns:", "Raises:", "Examples:"]
        missing = [s for s in required_sections if s not in doc]
        ok = not missing
        msg = "Docstring complete" if ok else f"Missing: {', '.join(missing)}"
        return AgentResponse(content=msg, meta={"ok": ok, "missing": missing})

class Orchestrator:
    def __init__(self):
        self.reader = ReaderAgent()
        self.searcher = SearcherAgent()
        self.writer = WriterAgent()
        self.verifier = VerifierAgent()

    def run(self, component: Dict[str, Any], context: Dict[str, Any], role: str = "developer") -> Dict[str, Any]:
        plan = self.reader.plan(component, context)
        search = self.searcher.retrieve(component, {**context, **plan.meta})
        draft = self.writer.write(component, {**context, **search.meta}, role=role)
        check = self.verifier.verify(component, draft.content, {**context, **search.meta})
        return {
            "component": component["fqname"],
            "doc": draft.content,
            "verification": check.meta,
        }
