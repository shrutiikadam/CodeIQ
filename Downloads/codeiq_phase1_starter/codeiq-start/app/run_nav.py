from codeiq.navigate import Navigator

if __name__ == "__main__":
    nav = Navigator("sample_repo")   # path to your repo
    nav.scan()
    nav.report()
    nav.visualize("graph.html")
    nav.visualize_png("graph.png") 
    nav.tree_view()
    
    nav.visualize_tree("repo_tree.png")


from codeiq.multilan import Navigator

if __name__ == "__main__":
    nav = Navigator("sample_repo")
    nav.scan()
    nav.report()


# import sys
# import os
# import tempfile
# import subprocess
# from codeiq.multilan import Navigator

# def clone_repo(github_url: str) -> str:
#     """Clone a GitHub repo into a temp directory and return path."""
#     tmpdir = tempfile.mkdtemp()
#     try:
#         print(f"📥 Cloning {github_url} into {tmpdir} ...")
#         subprocess.run(["git", "clone", "--depth", "1", github_url, tmpdir], check=True)
#     except subprocess.CalledProcessError as e:
#         print(f"❌ Failed to clone repo: {e}")
#         sys.exit(1)
#     return tmpdir

# def main():
#     if len(sys.argv) < 2:
#         print("Usage: python -m app.run_nav <repo_path_or_github_url>")
#         sys.exit(1)

#     repo_input = sys.argv[1]

#     if repo_input.startswith("http://") or repo_input.startswith("https://"):
#         repo_path = clone_repo(repo_input)
#     else:
#         repo_path = repo_input

#     if not os.path.isdir(repo_path):
#         print(f"❌ Not a valid directory: {repo_path}")
#         sys.exit(2)

#     print(f"\n🔍 Scanning repository: {repo_input}\n")
#     nav = Navigator(repo_path)
#     nav.scan()
#     nav.report()

# if __name__ == "__main__":
#     main()

