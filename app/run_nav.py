from codeiq.navigate import Navigator
import os
import networkx as nx
from pyvis.network import Network

def analyze_and_visualize(repo_path):
    nav = Navigator(repo_path)
    nav.scan()

    print("\n📂 Repository Components:")
    file_map = {}
    for comp in nav.components:
        relfile = os.path.relpath(comp["file"], repo_path)
        file_map.setdefault(relfile, []).append(comp)

    for f, comps in file_map.items():
        print(f"\n📄 {f}")
        for comp in comps:
            print(f"    - {comp['type']} {comp['fqname']}")

    print("\n🔧 Generating Interactive Hierarchical DAG (HTML)")

    net = Network(height="750px", width="100%", directed=True)
    repo_node = "Repo: " + os.path.basename(repo_path)
    net.add_node(repo_node, label=repo_node, color="orange", shape="box")

    folder_nodes = {}
    for f in file_map.keys():
        parts = f.split(os.sep)
        parent = repo_node

        # Add folders
        for i in range(len(parts)-1):
            folder_path = os.path.join(*parts[:i+1])
            folder_label = f"Folder: {folder_path}"

            if folder_path not in folder_nodes:
                folder_nodes[folder_path] = folder_label
                net.add_node(folder_label, label=folder_label, color="lightblue", shape="box")
                net.add_edge(parent, folder_label)
            parent = folder_nodes[folder_path]

        # Add file node
        file_node = f"File: {f}"
        net.add_node(file_node, label=file_node, color="lightgreen", shape="box")
        net.add_edge(parent, file_node)

        # Add component nodes and connect to file
        for comp in file_map[f]:
            comp_node = f"{comp['type']}: {comp['fqname']}"
            net.add_node(comp_node, label=comp_node, color="lightyellow", shape="ellipse")
            net.add_edge(file_node, comp_node)

    # Add call edges between components
    comp_nodes_set = {f"{comp['type']}: {comp['fqname']}" for comp in nav.components}

    for u, v in nav.edges:
        u_node = next((cn for cn in comp_nodes_set if cn.endswith(u)), None)
        v_node = next((cn for cn in comp_nodes_set if cn.endswith(v)), None)
        if u_node and v_node:
            net.add_edge(u_node, v_node, color="red", arrows="to", title="calls")

    net.set_options('{"nodes": {"shape": "dot"}}')

    output_html = "repo_hierarchy_dag.html"
    net.write_html(output_html)
    print(f"✅ Interactive HTML DAG saved as {output_html}")

if __name__ == "__main__":
    analyze_and_visualize("sample_repo")
