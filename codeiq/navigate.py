import os
import ast
import re
from pyvis.network import Network
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from graphviz import Digraph

# 🔹 folders to skip automatically
IGNORE_DIRS = {".git", ".venv", "__pycache__", "tests", "docs", "migrations"}


class Navigator:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.components = []   # functions/classes/methods
        self.edges = []        # (caller → callee)
        self.graph = nx.DiGraph()

    def scan(self):
        target_path = os.path.join(self.repo_path, "src")
        if not os.path.isdir(target_path):
            target_path = self.repo_path  # fallback if no src folder

        for root, dirs, files in os.walk(target_path):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

            for f in files:
                if f.endswith(".py") or f.endswith(".js"):
                    filepath = os.path.join(root, f)
                    self._analyze_file(filepath)

        self.graph.add_edges_from(self.edges)

    def _analyze_file(self, filepath: str):
        if filepath.endswith(".py"):
            with open(filepath, "r", encoding="utf-8") as f:
                try:
                    tree = ast.parse(f.read(), filename=filepath)
                except SyntaxError:
                    return  # skip broken files

            visitor = _ComponentVisitor(filepath)
            visitor.visit(tree)

            self.components.extend(visitor.components)
            self.edges.extend(visitor.edges)

        elif filepath.endswith(".js"):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            func_defs = re.findall(r'function\s+([a-zA-Z0-9_]+)\s*\(', content)
            for func_name in func_defs:
                fqname = func_name
                self.components.append({
                    "type": "function",
                    "fqname": fqname,
                    "file": filepath
                })

            func_calls = re.findall(r'([a-zA-Z0-9_]+)\s*\(', content)
            dummy_caller = "__global__"
            self.components.append({
                "type": "function",
                "fqname": dummy_caller,
                "file": filepath
            })

            for call in func_calls:
                self.edges.append((dummy_caller, call))

    def report(self):
        print("\n📂 Repository Structure:")
        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)
            print(f" - {comp['type']} {comp['fqname']} (in {relfile})")

        print("\n🔗 Dependencies:")
        for u, v in self.edges:
            print(f" {u}  -->  {v}")

        print("\n✅ Topological Order:")
        try:
            for node in nx.topological_sort(self.graph):
                print(" ", node)
        except nx.NetworkXUnfeasible:
            print(" Graph has cycles, cannot topologically sort.")

    def visualize(self, output_file="graph.html"):
        net = Network(directed=True, notebook=False)

        for comp in self.components:
            net.add_node(
                comp["fqname"],
                label=comp["fqname"],
                title=comp["type"],
                color="lightblue" if comp["type"] == "function" else "lightgreen"
            )

        nodes = set(net.get_nodes())
        for u, v in self.edges:
            if u in nodes and v in nodes:
                net.add_edge(u, v)

        net.write_html(output_file)
        print(f"📊 Graph saved to {output_file}. Open it in your browser.")

    def visualize_hierarchy(self, output_file="hierarchy.html"):
        net = Network(directed=True, notebook=False, height="750px", width="100%")
        net.barnes_hut()

        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)
            folder = os.path.dirname(relfile) or "src"
            file_node = relfile

            net.add_node(folder, label=f"📂 {folder}", shape="box", color="orange")
            net.add_node(file_node, label=f"📄 {file_node}", shape="box", color="lightblue")
            net.add_edge(folder, file_node)

            net.add_node(
                comp["fqname"],
                label=f"{comp['type']} {comp['fqname']}",
                shape="ellipse",
                color="lightgreen" if comp["type"] == "class" else "lightyellow"
            )
            net.add_edge(file_node, comp["fqname"])

        for u, v in self.edges:
            net.add_edge(u, v, color="red", arrows="to", physics=False)

        net.set_options("""
        var options = {
          layout: { hierarchical: { enabled:true, direction: "UD", sortMethod: "hubsize" } },
          interaction: { navigationButtons: true, keyboard: true }
        }
        """)
        net.write_html(output_file)
        print(f"📊 Hierarchy graph saved to {output_file}. Open it in your browser.")

    def visualize_png(self, output_file="graph.png"):
        plt.figure(figsize=(8, 6))
        try:
            pos = nx.spring_layout(self.graph)
        except Exception:
            pos = nx.kamada_kawai_layout(self.graph)
        nx.draw(
            self.graph, pos,
            with_labels=True,
            node_size=2000,
            node_color="lightblue",
            font_size=8,
            arrows=True
        )
        plt.savefig(output_file, format="PNG")
        print(f"🖼 Graph saved to {output_file}")

    def tree_view(self):
        file_map = defaultdict(list)
        calls_map = defaultdict(list)

        for comp in self.components:
            file_map[comp["file"]].append(comp)

        for u, v in self.edges:
            calls_map[u].append(v)

        print(f"\n📂 {self.repo_path}")
        for f, comps in file_map.items():
            relfile = os.path.relpath(f, self.repo_path)
            print(f" ├── {relfile}")
            for comp in comps:
                print(f" │    ├── {comp['type']} {comp['fqname']}")
                if comp['fqname'] in calls_map:
                    for callee in calls_map[comp['fqname']]:
                        print(f" │    │    └── calls → {callee}")

    def export_graphviz(self, output_file="repo_tree"):
        dot = Digraph(comment="Repository Structure", format="png")
        dot.attr(rankdir="TB", size="8")

        dot.node(self.repo_path, shape="folder", color="black")
        seen_files = {}

        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)

            if relfile not in seen_files:
                dot.node(relfile, shape="tab", color="blue")
                dot.edge(self.repo_path, relfile)
                seen_files[relfile] = True

            node_id = comp["fqname"]
            shape = "ellipse" if comp["type"] == "function" else "box"
            color = "lightblue" if comp["type"] == "function" else "lightgreen"

            dot.node(node_id, label=f"{comp['type']} {comp['fqname']}", shape=shape, style="filled", color=color)
            dot.edge(relfile, node_id)

        for u, v in self.edges:
            dot.edge(u, v, color="red", style="dashed", label="calls")

        dot.render(output_file, cleanup=True)
        print(f"📊 Graphical tree saved as {output_file}.png")

    def visualize_tree(self, output_file="repo_tree.png"):
        G = nx.DiGraph()

        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)
            G.add_node(relfile, color="blue", shape="s")
            G.add_node(comp["fqname"], color="green" if comp["type"] == "class" else "skyblue")
            G.add_edge(relfile, comp["fqname"])

        for u, v in self.edges:
            G.add_edge(u, v)

        pos = nx.kamada_kawai_layout(G, scale=2.0)
        colors = [G.nodes[n].get("color", "lightgrey") for n in G.nodes]

        plt.figure(figsize=(10, 8))
        nx.draw(G, pos, with_labels=True, node_size=2000, node_color=colors, font_size=8, arrows=True)
        plt.savefig(output_file)
        plt.close()
        print(f"📊 Repo graph saved to {output_file}")


class _ComponentVisitor(ast.NodeVisitor):
    def __init__(self, filepath):
        self.filepath = filepath
        self.components = []
        self.edges = []
        self.scope = []

    def visit_FunctionDef(self, node):
        fqname = ".".join(self.scope + [node.name])
        self.components.append({
            "type": "function",
            "fqname": fqname,
            "file": self.filepath
        })
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_ClassDef(self, node):
        fqname = ".".join(self.scope + [node.name])
        self.components.append({
            "type": "class",
            "fqname": fqname,
            "file": self.filepath
        })
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            callee = node.func.id
            if self.scope:
                caller = ".".join(self.scope)
                self.edges.append((caller, callee))
        self.generic_visit(node)
