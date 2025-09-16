import os
import ast
from pyvis.network import Network
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from graphviz import Digraph

class Navigator:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.components = []   # functions/classes/methods
        self.edges = []        # (caller → callee)
        self.graph = nx.DiGraph()

    def scan(self):
        """Walk through repo and analyze Python files."""
        for root, _, files in os.walk(self.repo_path):
            for f in files:
                if f.endswith(".py"):
                    filepath = os.path.join(root, f)
                    self._analyze_file(filepath)

        # build graph
        self.graph.add_edges_from(self.edges)

    def _analyze_file(self, filepath: str):
        """Parse one .py file into AST and extract defs + calls."""
        with open(filepath, "r", encoding="utf-8") as f:
            try:
                tree = ast.parse(f.read(), filename=filepath)
            except SyntaxError:
                return  # skip broken files

        visitor = _ComponentVisitor(filepath)
        visitor.visit(tree)

        # save components + edges
        self.components.extend(visitor.components)
        self.edges.extend(visitor.edges)

    def report(self):
        """Print repo structure + dependencies in readable form."""
        print("\n📂 Repository Structure:")
        for comp in self.components:
            print(f" - {comp['type']} {comp['fqname']} (in {comp['file']})")

        print("\n🔗 Dependencies:")
        for u, v in self.edges:
            print(f" {u}  -->  {v}")

        print("\n✅ Topological Order:")
        try:
            for node in nx.topological_sort(self.graph):
                print(" ", node)
        except nx.NetworkXUnfeasible:
            print(" Graph has cycles, cannot topologically sort.")

    # 🔹 Visualization methods belong here
    def visualize(self, output_file="graph.html"):
        """Save an interactive graph visualization to HTML using PyVis."""
        net = Network(directed=True, notebook=False)

    # add nodes
        for comp in self.components:
            net.add_node(
                comp["fqname"],
                label=comp["fqname"],
                title=comp["type"],
                color="lightblue" if comp["type"] == "function" else "lightgreen"
            )

    # add edges
        nodes = set(net.get_nodes())
        for u, v in self.edges:
            if u in nodes and v in nodes:
                net.add_edge(u, v)

    # FIX: use write_html instead of show
        net.write_html(output_file)
        print(f"📊 Graph saved to {output_file}. Open it in your browser.")


    def visualize_png(self, output_file="graph.png"):
        """Save a static PNG using NetworkX + Matplotlib."""
        plt.figure(figsize=(8, 6))
        pos = nx.spring_layout(self.graph)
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
        """Print a folder → file → defs → calls tree."""
        file_map = defaultdict(list)
        calls_map = defaultdict(list)

        # group by file
        for comp in self.components:
            file_map[comp["file"]].append(comp)

        # build call map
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
        """Export repository structure as a Graphviz tree (PDF/PNG)."""
        dot = Digraph(comment="Repository Structure", format="png")
        dot.attr(rankdir="TB", size="8")

        # Add folder node
        dot.node(self.repo_path, shape="folder", color="black")

        # Track seen files and components
        seen_files = {}

        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)

            # Add file node if not already added
            if relfile not in seen_files:
                dot.node(relfile, shape="tab", color="blue")
                dot.edge(self.repo_path, relfile)
                seen_files[relfile] = True

            # Add component (function/class)
            node_id = comp["fqname"]
            shape = "ellipse" if comp["type"] == "function" else "box"
            color = "lightblue" if comp["type"] == "function" else "lightgreen"

            dot.node(node_id, label=f"{comp['type']} {comp['fqname']}", shape=shape, style="filled", color=color)
            dot.edge(relfile, node_id)

        # Add dependencies (calls)
        for u, v in self.edges:
            dot.edge(u, v, color="red", style="dashed", label="calls")

        # Save and render
        dot.render(output_file, cleanup=True)
        print(f"📊 Graphical tree saved as {output_file}.png")
        
        
    def visualize_tree(self, output_file="repo_tree.png"):
        """Visualize repo structure with NetworkX (no Graphviz needed)."""
        G = nx.DiGraph()

    # Add files + components
        for comp in self.components:
            relfile = os.path.relpath(comp["file"], self.repo_path)
            G.add_node(relfile, color="blue", shape="s")
            G.add_node(comp["fqname"], color="green" if comp["type"]=="class" else "skyblue")
            G.add_edge(relfile, comp["fqname"])

    # Add dependencies
        for u, v in self.edges:
            G.add_edge(u, v)

    # Draw
        pos = nx.spring_layout(G, seed=42)   # layout positions
        colors = [G.nodes[n].get("color", "lightgrey") for n in G.nodes]

        plt.figure(figsize=(10, 8))
        nx.draw(G, pos, with_labels=True, node_size=2000, node_color=colors, font_size=8, arrows=True)
        plt.savefig(output_file)
        plt.close()
        print(f"📊 Repo graph saved to {output_file}")
        
        
class _ComponentVisitor(ast.NodeVisitor):
    """AST Visitor to collect functions, classes, and calls."""
    def __init__(self, filepath):
        self.filepath = filepath
        self.components = []
        self.edges = []
        self.scope = []  # track nesting (Class → Method)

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
        """Record function call edges (simplified)."""
        if isinstance(node.func, ast.Name):
            callee = node.func.id
            if self.scope:
                caller = ".".join(self.scope)
                self.edges.append((caller, callee))
        self.generic_visit(node)
