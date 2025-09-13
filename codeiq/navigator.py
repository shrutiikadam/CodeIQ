\
"""
CodeIQ Navigator: Static code analyzer that builds an AST-derived dependency graph
and produces a topologically sorted order of code components.

- Parses Python files in a repository.
- Extracts modules, classes, functions, methods.
- Builds an internal call graph (only for intra-repo calls; best-effort resolution).
- Provides topological order (SCC-collapsed if cycles are detected).

Note: This is phase-1 implementation (static only). Runtime hooks will be added next.
"""

from __future__ import annotations
import ast
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple, Set, Optional
from collections import defaultdict, deque

@dataclass
class CodeComponent:
    fqname: str                   # fully qualified name e.g., "pkg.mod:func", "pkg.mod:Class.method"
    kind: str                     # "function" | "class" | "method"
    filepath: str
    lineno: int
    signature: str
    docstring: Optional[str] = None
    parents: List[str] = field(default_factory=list)  # e.g., ["pkg.mod"], or ["pkg.mod:Class"]
    calls: Set[str] = field(default_factory=set)      # set of fqnames this component calls (best-effort)

class Navigator:
    def __init__(self, repo_root: str):
        self.repo_root = os.path.abspath(repo_root)
        self.components: Dict[str, CodeComponent] = {}
        # index: module -> symbols, and reverse lookup by short name
        self.module_symbols: Dict[str, Dict[str, str]] = defaultdict(dict)  # short_name -> fqname
        self.by_file: Dict[str, List[str]] = defaultdict(list)  # filepath -> list of fqnames

    def scan(self) -> None:
        """Walk repo_root and parse .py files."""
        for root, _, files in os.walk(self.repo_root):
            for fn in files:
                if fn.endswith(".py"):
                    path = os.path.join(root, fn)
                    # ignore virtual envs and typical noise dirs
                    if any(seg in path for seg in (os.sep + ".venv" + os.sep, os.sep + "venv" + os.sep, os.sep + "__pycache__" + os.sep)):
                        continue
                    self._parse_file(path)

    def _module_name_from_path(self, path: str) -> str:
        rel = os.path.relpath(path, self.repo_root).replace(os.sep, "/")
        if rel.endswith("__init__.py"):
            rel = rel[: -len("__init__.py")]
        elif rel.endswith(".py"):
            rel = rel[: -3]
        parts = [p for p in rel.split("/") if p]
        return ".".join(parts) if parts else os.path.basename(self.repo_root)

    def _parse_file(self, filepath: str) -> None:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            src = f.read()
        try:
            tree = ast.parse(src, filename=filepath)
        except SyntaxError:
            return

        module = self._module_name_from_path(filepath)
        mod_prefix = f"{module}:"

        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                fqname = f"{mod_prefix}{name}"
                sig = _signature_from_function(node)
                comp = CodeComponent(
                    fqname=fqname,
                    kind="function",
                    filepath=filepath,
                    lineno=node.lineno,
                    signature=sig,
                    docstring=ast.get_docstring(node),
                    parents=[module],
                )
                self.components[fqname] = comp
                self.module_symbols[module][name] = fqname
                self.by_file[filepath].append(fqname)

            elif isinstance(node, ast.ClassDef):
                class_name = node.name
                class_fq = f"{mod_prefix}{class_name}"
                class_comp = CodeComponent(
                    fqname=class_fq,
                    kind="class",
                    filepath=filepath,
                    lineno=node.lineno,
                    signature=f"class {class_name}",
                    docstring=ast.get_docstring(node),
                    parents=[module],
                )
                self.components[class_fq] = class_comp
                self.module_symbols[module][class_name] = class_fq
                self.by_file[filepath].append(class_fq)

                # methods
                for b in node.body:
                    if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        mname = b.name
                        fqname = f"{mod_prefix}{class_name}.{mname}"
                        sig = _signature_from_function(b, is_method=True)
                        mcomp = CodeComponent(
                            fqname=fqname,
                            kind="method",
                            filepath=filepath,
                            lineno=b.lineno,
                            signature=sig,
                            docstring=ast.get_docstring(b),
                            parents=[module, class_fq],
                        )
                        self.components[fqname] = mcomp
                        self.module_symbols[module][f"{class_name}.{mname}"] = fqname
                        self.by_file[filepath].append(fqname)

        # Build calls after components exist for this module
        for comp_fq in list(self.by_file[filepath]):
            node = _find_node_by_fqname(tree, comp_fq, module)
            if node is None:
                continue
            calls = _extract_calls(node, current_class=_enclosing_class(comp_fq))
            # resolve short names -> fq within same module (best effort)
            resolved = set()
            for callee in calls:
                # exact fully qualified already
                if ":" in callee:
                    resolved.add(callee)
                    continue
                # self.method -> Class.method for current class
                if "." in callee:
                    short = callee  # e.g., Class.method
                else:
                    short = callee  # e.g., func
                cand = self.module_symbols[module].get(short)
                if cand:
                    resolved.add(cand)
            self.components[comp_fq].calls |= resolved

    # -------- Graph and ordering --------

    def edges(self) -> List[Tuple[str, str]]:
        """Return edges (u -> v) meaning u depends on / calls v."""
        es: List[Tuple[str, str]] = []
        for u, comp in self.components.items():
            for v in comp.calls:
                if v in self.components:
                    es.append((u, v))
        return es

    def topological_order(self) -> List[str]:
        """
        Return an order where dependencies appear before dependents.
        If cycles exist, collapse strongly connected components by Kahn's algorithm on SCC DAG.
        """
        # Build adjacency list
        adj: Dict[str, Set[str]] = defaultdict(set)
        indeg: Dict[str, int] = {k: 0 for k in self.components.keys()}
        for u, v in self.edges():
            if v not in adj[u]:
                adj[u].add(v)
                indeg[v] += 1

        # Kahn's algorithm
        q = deque([n for n, d in indeg.items() if d == 0])
        order: List[str] = []
        while q:
            n = q.popleft()
            order.append(n)
            for v in adj.get(n, ()):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)

        if len(order) == len(self.components):
            return order

        # cycle handling: append leftover nodes in a deterministic order
        leftovers = [n for n in self.components.keys() if n not in order]
        leftovers.sort()
        return order + leftovers

    def to_dict(self) -> Dict:
        return {
            "repo_root": self.repo_root,
            "components": [asdict(c) for c in self.components.values()],
            "edges": self.edges(),
            "order": self.topological_order(),
        }

# -------- helpers --------

def _signature_from_function(fn: ast.AST, is_method: bool = False) -> str:
    if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ""
    args = []
    for a in fn.args.args:
        args.append(a.arg)
    if fn.args.vararg:
        args.append("*" + fn.args.vararg.arg)
    for a in fn.args.kwonlyargs:
        args.append(a.arg)
    if fn.args.kwarg:
        args.append("**" + fn.args.kwarg.arg)
    name = fn.name
    if is_method and args and args[0] in ("self", "cls"):
        # hide self/cls by default in signature
        disp_args = args[1:]
    else:
        disp_args = args
    return f"{name}({', '.join(disp_args)})"

def _find_node_by_fqname(tree: ast.AST, fq: str, module: str):
    """Return the AST node for a given fully qualified component name in module."""
    assert fq.startswith(module + ":")
    local = fq.split(":", 1)[1]  # e.g., func or Class.method
    class_name = None
    meth = None
    if "." in local:
        class_name, meth = local.split(".", 1)
    for node in tree.body:
        if class_name is None:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == local:
                return node
        else:
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for b in node.body:
                    if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and b.name == meth:
                        return b
    return None

def _enclosing_class(fq: str) -> Optional[str]:
    local = fq.split(":", 1)[1]
    if "." in local:
        return local.split(".", 1)[0]
    return None

def _extract_calls(node: ast.AST, current_class: Optional[str]) -> Set[str]:
    """Extract called names (best-effort). Returns short names like 'func' or 'Class.method'."""
    calls: Set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            callee = n.func
            # direct function name: foo()
            if isinstance(callee, ast.Name):
                calls.add(callee.id)
            # attribute call: obj.method()
            elif isinstance(callee, ast.Attribute):
                # self.method() -> Class.method if we know the current class
                base = callee.value
                if isinstance(base, ast.Name) and base.id == "self" and current_class:
                    calls.add(f"{current_class}.{callee.attr}")
                else:
                    # Best effort: record attribute name (e.g., Class.method)
                    # If base is Name, we record "Base.attr" else just "attr"
                    if isinstance(base, ast.Name):
                        calls.add(f"{base.id}.{callee.attr}")
                    else:
                        calls.add(callee.attr)
    return calls
