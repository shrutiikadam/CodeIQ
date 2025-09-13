# CodeIQ — Phase 1 (Navigator + Agent Stubs)

This is the starter implementation for your **CodeIQ** project, aligned with your PPT and the DocAgent paper.
It provides:
- Static Navigator (AST parsing + dependency edges + topological order)
- Agent skeletons (Reader, Searcher, Writer, Verifier, Orchestrator)
- A CLI to analyze a repo and optionally emit placeholder role-specific docs

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # optional for later phases
python app/main.py /path/to/python/repo -o analysis.json --emit-docs --role developer
```

This writes `analysis.json` containing:
- `analysis.components`: list of discovered components
- `analysis.edges`: call dependencies (best effort, intra-repo)
- `analysis.order`: topological-ish order with cycles handled
- `docs`: placeholder generated docs + verification flags

## Next Phases

- **Runtime Validator**: add safe execution hooks to collect I/O traces.
- **LLM Integration**: replace WriterAgent template with LLM prompts (role-specific).
- **Web UI**: Streamlit/FastAPI to upload a repo and visualize graphs + docs.

## Notes

- The call graph resolution is best-effort and focuses on intra-repo references.
- Improve resolution by tracking imports and attribute bindings in future iterations.
