#!/usr/bin/env python3
"""
CLI entry to run the CodeIQ Navigator and (optionally) orchestrate doc generation.
"""
import argparse, json, os, sys
from codeiq.navigator import Navigator
from codeiq.agents import Orchestrator

def main():
    parser = argparse.ArgumentParser(description="CodeIQ — Navigator & Agentic Doc Generation (phase-1)")
    parser.add_argument("repo", help="Path to a Python repository or folder")
    parser.add_argument("--role", default="developer", choices=["developer","tester","devops"], help="Role-specific doc flavor")
    parser.add_argument("--emit-docs", action="store_true", help="Generate docstrings via agents (template-based placeholder)")
    parser.add_argument("-o", "--out", default="analysis.json", help="Path to write analysis JSON")
    args = parser.parse_args()

    if not os.path.isdir(args.repo):
        print(f"Not a directory: {args.repo}", file=sys.stderr)
        sys.exit(2)

    nav = Navigator(args.repo)
    nav.scan()
    data = nav.to_dict()

    # Simple orchestration over components (placeholder writer/verifier)
    docs = {}
    if args.emit_docs:
        orch = Orchestrator()
        for comp in data["components"]:
            fq = comp["fqname"]
            # deps for this component from edges
            deps = [v for (u, v) in data["edges"] if u == fq]
            res = orch.run(comp, {"deps": deps}, role=args.role)
            docs[fq] = res

    out_data = {"analysis": data, "docs": docs}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2, default=list)


    print(f"Wrote {args.out}. Components: {len(data['components'])}. Edges: {len(data['edges'])}. Docs: {len(docs)}.")

if __name__ == "__main__":
    main()
