
import ast
import hashlib
import os
from pathlib import Path


class CodebaseScanner:
    """
    Read-only project scanner.

    Currently performs detailed Python AST analysis.
    Other supported text source files receive metadata and SHA256 hashes.
    No source files are modified.
    """

    IGNORED_DIRECTORIES = {
        ".git", ".venv", "venv", "env",
        "node_modules", "__pycache__",
        ".pytest_cache", ".mypy_cache",
        ".ruff_cache", ".idea", ".vscode",
        "dist", "build", "coverage",
        ".next", ".nuxt", "vendor"
    }

    IGNORED_FILES = {
        ".env", ".env.local", ".env.development",
        ".env.production", ".env.test",
        "secrets.json", "credentials.json",
        "id_rsa", "id_ed25519"
    }

    IGNORED_EXTENSIONS = {
        ".pyc", ".pyo", ".exe", ".dll", ".so",
        ".db", ".sqlite", ".sqlite3",
        ".jpg", ".jpeg", ".png", ".gif", ".webp",
        ".zip", ".pdf", ".mp4", ".mp3",
        ".lock", ".woff", ".woff2", ".ttf",
        ".ico", ".class", ".jar", ".bin"
    }

    TEXT_EXTENSIONS = {
        ".py", ".js", ".jsx", ".ts", ".tsx",
        ".mjs", ".cjs", ".html", ".css", ".scss",
        ".json", ".yaml", ".yml", ".toml",
        ".md", ".txt", ".xml", ".sql",
        ".sh", ".ps1", ".bat", ".c", ".cpp",
        ".h", ".hpp", ".java", ".go", ".rs"
    }

    MAX_FILES = 5000
    MAX_DIRECTORIES = 2000
    MAX_DEPTH = 15
    MAX_FILE_SIZE = 1_000_000

    def scan(self, project_path: str) -> dict:
        root = Path(project_path).expanduser().resolve()

        if not root.exists():
            raise ValueError("Project directory does not exist.")

        if not root.is_dir():
            raise ValueError("Selected path is not a directory.")

        if root == Path(root.anchor):
            raise ValueError("Scanning a filesystem root is not allowed.")

        if root.is_symlink():
            raise ValueError("Scanning a symbolic-link root is not allowed.")

        nodes = [{
            "id": "root",
            "name": root.name,
            "type": "project",
            "path": ".",
            "parent_id": None
        }]

        imports = []
        diagnostics = []

        file_count = 0
        directory_count = 0
        python_count = 0
        total_lines = 0
        total_bytes = 0
        scan_limited = False

        def on_walk_error(error):
            diagnostics.append({
                "type": "DIRECTORY_READ_ERROR",
                "message": "A directory could not be read."
            })

        for current_dir, directories, files in os.walk(
            root,
            topdown=True,
            followlinks=False,
            onerror=on_walk_error
        ):
            current_path = Path(current_dir)
            relative_directory = current_path.relative_to(root)
            depth = len(relative_directory.parts)

            # Do not descend into excluded or linked directories.
            directories[:] = sorted(
                directory
                for directory in directories
                if directory.lower() not in self.IGNORED_DIRECTORIES
                and not (current_path / directory).is_symlink()
            )

            if depth >= self.MAX_DEPTH:
                if directories:
                    diagnostics.append({
                        "type": "DEPTH_LIMIT",
                        "path": relative_directory.as_posix(),
                        "message": "Maximum directory depth reached."
                    })
                directories[:] = []

            parent_id = (
                "root"
                if str(relative_directory) == "."
                else relative_directory.as_posix()
            )

            for directory in directories:
                if directory_count >= self.MAX_DIRECTORIES:
                    scan_limited = True
                    diagnostics.append({
                        "type": "DIRECTORY_LIMIT",
                        "message": "Maximum directory limit reached."
                    })
                    directories[:] = []
                    break

                directory_path = current_path / directory
                relative_path = directory_path.relative_to(root).as_posix()

                nodes.append({
                    "id": relative_path,
                    "name": directory,
                    "type": "directory",
                    "path": relative_path,
                    "parent_id": parent_id
                })

                directory_count += 1

            for filename in sorted(files):
                if file_count >= self.MAX_FILES:
                    scan_limited = True
                    diagnostics.append({
                        "type": "FILE_LIMIT",
                        "message": "Maximum file limit reached."
                    })
                    break

                file_path = current_path / filename

                if file_path.is_symlink():
                    continue

                lower_name = filename.lower()
                extension = file_path.suffix.lower()

                if lower_name in self.IGNORED_FILES:
                    continue

                if lower_name.startswith(".env"):
                    continue

                if extension in self.IGNORED_EXTENSIONS:
                    continue

                if extension not in self.TEXT_EXTENSIONS:
                    continue

                try:
                    file_stat = file_path.stat()
                    size = file_stat.st_size
                except OSError:
                    continue

                if size > self.MAX_FILE_SIZE:
                    diagnostics.append({
                        "type": "FILE_SIZE_LIMIT",
                        "file": file_path.relative_to(root).as_posix(),
                        "message": "File skipped because it exceeds the size limit."
                    })
                    continue

                relative_path = file_path.relative_to(root).as_posix()

                file_node = {
                    "id": relative_path,
                    "name": filename,
                    "type": "file",
                    "path": relative_path,
                    "parent_id": parent_id,
                    "extension": extension,
                    "size_bytes": size,
                    "line_count": None,
                    "sha256": None,
                    "symbols": [],
                    "imports": [],
                    "syntax_error": None
                }

                try:
                    raw_content = file_path.read_bytes()

                    # Skip binary files even if their extension looks textual.
                    if b"\x00" in raw_content:
                        continue

                    file_node["sha256"] = hashlib.sha256(
                        raw_content
                    ).hexdigest()

                    source = raw_content.decode(
                        "utf-8",
                        errors="replace"
                    )

                    lines = source.splitlines()
                    file_node["line_count"] = len(lines)

                    total_lines += len(lines)
                    total_bytes += size

                    if extension == ".py":
                        python_count += 1

                        try:
                            tree = ast.parse(
                                source,
                                filename=relative_path
                            )

                            file_node["symbols"] = self._extract_symbols(
                                tree,
                                relative_path
                            )

                            file_node["imports"] = self._extract_imports(
                                tree
                            )

                            for imported in file_node["imports"]:
                                imports.append({
                                    "source_file": relative_path,
                                    **imported
                                })

                            # Separate graph nodes make classes and functions
                            # selectable in the 3D Code Explorer.
                            for symbol in file_node["symbols"]:
                                symbol_node_id = symbol["id"]

                                nodes.append({
                                    "id": symbol_node_id,
                                    "name": symbol["name"],
                                    "type": symbol["type"],
                                    "path": relative_path,
                                    "line": symbol["line"],
                                    "end_line": symbol["end_line"],
                                    "parent_id": relative_path
                                })

                        except SyntaxError as error:
                            syntax_error = {
                                "message": error.msg,
                                "line": error.lineno,
                                "column": error.offset
                            }

                            file_node["syntax_error"] = syntax_error

                            diagnostics.append({
                                "type": "SYNTAX_ERROR",
                                "file": relative_path,
                                **syntax_error
                            })

                except OSError:
                    diagnostics.append({
                        "type": "FILE_READ_ERROR",
                        "file": relative_path,
                        "message": "File could not be read."
                    })
                    continue

                nodes.append(file_node)
                file_count += 1

            if file_count >= self.MAX_FILES:
                break

        symbol_count = sum(
            len(node.get("symbols", []))
            for node in nodes
            if node.get("type") == "file"
        )

        syntax_error_count = sum(
            1 for item in diagnostics
            if item["type"] == "SYNTAX_ERROR"
        )

        return {
            "status": "success",
            "project": {
                "name": root.name,
                "root": "."
            },
            "summary": {
                "total_files": file_count,
                "total_directories": directory_count,
                "python_files": python_count,
                "total_lines": total_lines,
                "total_bytes": total_bytes,
                "total_python_lines": sum(
                    node.get("line_count", 0) or 0
                    for node in nodes
                    if node.get("type") == "file"
                    and node.get("extension") == ".py"
                ),
                "total_symbols": symbol_count,
                "total_imports": len(imports),
                "syntax_errors": syntax_error_count,
                "scan_limited": scan_limited
            },
            "nodes": nodes,
            "imports": imports,
            "diagnostics": diagnostics
        }

    def _extract_symbols(self, tree, file_path):
        symbols = []

        def visit(body, parent_name=None):
            for item in body:
                if isinstance(item, ast.ClassDef):
                    symbol = {
                        "id": (
                            f"symbol::{file_path}::"
                            f"{item.name}::{item.lineno}"
                        ),
                        "name": item.name,
                        "type": "class",
                        "line": item.lineno,
                        "end_line": getattr(item, "end_lineno", None),
                        "parent": parent_name
                    }

                    symbols.append(symbol)
                    visit(item.body, item.name)

                elif isinstance(
                    item,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    symbol = {
                        "id": (
                            f"symbol::{file_path}::"
                            f"{item.name}::{item.lineno}"
                        ),
                        "name": item.name,
                        "type": (
                            "async_function"
                            if isinstance(item, ast.AsyncFunctionDef)
                            else "function"
                        ),
                        "line": item.lineno,
                        "end_line": getattr(item, "end_lineno", None),
                        "parent": parent_name
                    }

                    symbols.append(symbol)
                    visit(item.body, item.name)

        visit(tree.body)
        return symbols

    def _extract_imports(self, tree):
        imports = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "module": alias.name,
                        "alias": alias.asname,
                        "line": node.lineno,
                        "type": "import"
                    })

            elif isinstance(node, ast.ImportFrom):
                imports.append({
                    "module": node.module or "",
                    "level": node.level,
                    "names": [
                        {
                            "name": alias.name,
                            "alias": alias.asname
                        }
                        for alias in node.names
                    ],
                    "line": node.lineno,
                    "type": "from_import"
                })

        return imports
