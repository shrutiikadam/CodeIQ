import os
import ast
import esprima   # for JavaScript

class Navigator:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.components = []  # list of {type, fqname, file, lang}
        self.edges = []       # list of (caller, callee)

    def scan(self):
        """Walk through repo and analyze supported files."""
        for root, _, files in os.walk(self.repo_path):
            for f in files:
                filepath = os.path.join(root, f)
                if f.endswith(".py"):
                    self._analyze_python(filepath)
                elif f.endswith(".js"):
                    self._analyze_js(filepath)
                # extend here later for .java, .cpp, etc.

    # ---------------- Python Analysis ---------------- #
    def _analyze_python(self, filepath: str):
        """Parse Python file using ast."""
        with open(filepath, "r", encoding="utf-8") as f:
            try:
                tree = ast.parse(f.read(), filename=filepath)
            except SyntaxError:
                return  # skip broken files

        visitor = _PythonVisitor(filepath)
        visitor.visit(tree)

        self.components.extend(visitor.components)
        self.edges.extend(visitor.edges)

    # ---------------- JavaScript Analysis ---------------- #
    def _analyze_js(self, filepath: str):
        """Parse JavaScript file using esprima."""
        with open(filepath, "r", encoding="utf-8") as f:
            try:
                tree = esprima.parseScript(f.read(), loc=True)
            except Exception:
                return  # skip broken files

        visitor = _JSVisitor(filepath)
        visitor.visit(tree)

        self.components.extend(visitor.components)
        self.edges.extend(visitor.edges)

    def report(self):
        """Print a summary of all components and edges."""
        print("\n📂 Repository Components:")
        for comp in self.components:
            print(f" - [{comp['lang']}] {comp['type']} {comp['fqname']} (in {comp['file']})")

        print("\n🔗 Dependencies:")
        for u, v in self.edges:
            print(f" {u}  -->  {v}")


# ---------------- Python Visitor ---------------- #
class _PythonVisitor(ast.NodeVisitor):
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
            "file": self.filepath,
            "lang": "python"
        })

        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_ClassDef(self, node):
        fqname = ".".join(self.scope + [node.name])
        self.components.append({
            "type": "class",
            "fqname": fqname,
            "file": self.filepath,
            "lang": "python"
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


# ---------------- JavaScript Visitor ---------------- #
class _JSVisitor:
    def __init__(self, filepath):
        self.filepath = filepath
        self.components = []
        self.edges = []
        self.scope = []

    def visit(self, node):
        nodetype = getattr(node, "type", None)
        if not nodetype:
            return

        # Function Declarations
        if nodetype == "FunctionDeclaration":
            name = node.id.name if node.id else "<anonymous>"
            fqname = ".".join(self.scope + [name])
            self.components.append({
                "type": "function",
                "fqname": fqname,
                "file": self.filepath,
                "lang": "javascript"
            })
            self.scope.append(name)
            for child in getattr(node.body, "body", []):
                self.visit(child)
            self.scope.pop()

        # Arrow Functions assigned to vars (React style)
        elif nodetype == "VariableDeclarator" and hasattr(node, "init"):
            if getattr(node.init, "type", None) in ("ArrowFunctionExpression", "FunctionExpression"):
                name = node.id.name
                fqname = ".".join(self.scope + [name])
                self.components.append({
                    "type": "function",
                    "fqname": fqname,
                    "file": self.filepath,
                    "lang": "javascript"
                })
                self.scope.append(name)
                for child in getattr(node.init.body, "body", []):
                    self.visit(child)
                self.scope.pop()

        # Class components (React.Component)
        elif nodetype == "ClassDeclaration":
            name = node.id.name if node.id else "<anonymousClass>"
            fqname = ".".join(self.scope + [name])
            self.components.append({
                "type": "class",
                "fqname": fqname,
                "file": self.filepath,
                "lang": "javascript"
            })
            self.scope.append(name)
            for child in getattr(node.body, "body", []):
                self.visit(child)
            self.scope.pop()

        # Calls (like ReactDOM.render, hooks, etc.)
        elif nodetype == "CallExpression":
            callee = ""
            if hasattr(node.callee, "name"):
                callee = node.callee.name
            elif hasattr(node.callee, "property"):
                callee = node.callee.property.name
            if callee and self.scope:
                caller = ".".join(self.scope)
                self.edges.append((caller, callee))

            for arg in getattr(node, "arguments", []):
                self.visit(arg)

        # Recurse into body arrays
            for child in (getattr(node, "body", []) or []) if hasattr(node, "body") else []:
                self.visit(child)
