import ast
import hashlib
import importlib
import re
from pathlib import Path
from typing import Any

from knowledgemesh.code_intelligence.domain.models import (
    AnalyzedFile,
    ApiMapping,
    CodeDependency,
    CodeLanguage,
    CodeSymbol,
    RegisterRepositoryRequest,
    SourceFile,
)
from knowledgemesh.core.config import Settings


class SourceCodeAnalyzer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def analyze_repository(
        self,
        request: RegisterRepositoryRequest,
        repository_path: Path,
        commit_sha: str,
        include_paths: set[str] | None = None,
    ) -> list[AnalyzedFile]:
        analyzed: list[AnalyzedFile] = []
        for path in sorted(repository_path.rglob("*")):
            if not self._should_analyze(path, repository_path, include_paths):
                continue

            content = path.read_text(encoding="utf-8", errors="replace")
            relative_path = path.relative_to(repository_path).as_posix()
            language = detect_language(path)
            source_file = SourceFile(
                tenant_id=request.tenant_id,
                repository_id=request.repository_id,
                repository_name=request.name,
                branch=request.default_branch,
                commit_sha=commit_sha,
                path=relative_path,
                language=language,
                content=content,
                content_sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                size_bytes=len(content.encode("utf-8")),
                acl_subjects=request.acl_subjects,
                metadata=request.metadata,
            )
            analyzed.append(
                AnalyzedFile(
                    source_file=source_file,
                    symbols=self.extract_symbols(content, relative_path, language),
                    dependencies=self.extract_dependencies(content, relative_path, language),
                    api_mappings=self.extract_api_mappings(content, relative_path, language),
                )
            )
        return analyzed

    def extract_symbols(
        self,
        content: str,
        path: str,
        language: CodeLanguage,
    ) -> list[CodeSymbol]:
        tree_sitter_symbols = self._extract_with_tree_sitter(content, path, language)
        if tree_sitter_symbols:
            return tree_sitter_symbols

        if language == CodeLanguage.PYTHON:
            return self._extract_python_symbols(content, path)
        if language in {CodeLanguage.TYPESCRIPT, CodeLanguage.JAVASCRIPT}:
            return self._extract_ts_js_symbols(content, path, language)
        if language == CodeLanguage.JAVA:
            return self._extract_java_symbols(content, path)
        if language == CodeLanguage.GO:
            return self._extract_go_symbols(content, path)
        return []

    def extract_dependencies(
        self,
        content: str,
        path: str,
        language: CodeLanguage,
    ) -> list[CodeDependency]:
        dependencies: list[CodeDependency] = []
        in_go_import_block = False
        for line_number, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if language == CodeLanguage.PYTHON:
                match = re.match(
                    r"^(?:from\s+([\w.]+)\s+import|import\s+([\w.,\s]+))",
                    stripped,
                )
                if match:
                    names = match.group(1) or match.group(2) or ""
                    for name in [item.strip() for item in names.split(",") if item.strip()]:
                        dependencies.append(
                            CodeDependency(
                                name=name,
                                kind="python_import",
                                path=path,
                                language=language,
                                line=line_number,
                        )
                    )
            elif language in {CodeLanguage.TYPESCRIPT, CodeLanguage.JAVASCRIPT}:
                match = re.search(
                    (
                        r"from\s+['\"]([^'\"]+)['\"]|"
                        r"require\(['\"]([^'\"]+)['\"]\)|"
                        r"^import\s+['\"]([^'\"]+)['\"]"
                    ),
                    stripped,
                )
                if match:
                    dependencies.append(
                        CodeDependency(
                            name=match.group(1) or match.group(2) or match.group(3) or "",
                            kind="module_import",
                            path=path,
                            language=language,
                            line=line_number,
                        )
                    )
            elif language == CodeLanguage.JAVA:
                match = re.match(r"^import\s+([\w.*]+);", stripped)
                if match:
                    dependencies.append(
                        CodeDependency(
                            name=match.group(1),
                            kind="java_import",
                            path=path,
                            language=language,
                            line=line_number,
                        )
                    )
            elif language == CodeLanguage.GO:
                if stripped == "import (":
                    in_go_import_block = True
                    continue
                if in_go_import_block and stripped == ")":
                    in_go_import_block = False
                    continue
                match = re.match(r"^import\s+(?:\w+\s+)?\"([^\"]+)\"", stripped)
                if in_go_import_block:
                    match = re.match(r"^(?:\w+\s+)?\"([^\"]+)\"", stripped)
                if match:
                    dependencies.append(
                        CodeDependency(
                            name=match.group(1),
                            kind="go_import",
                            path=path,
                            language=language,
                            line=line_number,
                        )
                    )
        return dependencies

    def extract_api_mappings(
        self,
        content: str,
        path: str,
        language: CodeLanguage,
    ) -> list[ApiMapping]:
        mappings: list[ApiMapping] = []
        lines = content.splitlines()
        for index, line in enumerate(lines, start=1):
            stripped = line.strip()
            if language == CodeLanguage.PYTHON:
                match = re.search(
                    r"@\w+\.(get|post|put|patch|delete|head|options)\(['\"]([^'\"]+)['\"]",
                    stripped,
                )
                if match:
                    handler = self._next_python_function_name(lines, index)
                    mappings.append(
                        ApiMapping(
                            method=match.group(1).upper(),
                            route=match.group(2),
                            handler=handler,
                            path=path,
                            language=language,
                            line=index,
                        )
                    )
                route_match = re.search(
                    r"@\w+\.route\(['\"]([^'\"]+)['\"].*methods=\[([^\]]+)\]",
                    stripped,
                )
                if route_match:
                    handler = self._next_python_function_name(lines, index)
                    for method in re.findall(r"['\"]([A-Za-z]+)['\"]", route_match.group(2)):
                        mappings.append(
                            ApiMapping(
                                method=method.upper(),
                                route=route_match.group(1),
                                handler=handler,
                                path=path,
                                language=language,
                                line=index,
                            )
                        )
            elif language in {CodeLanguage.TYPESCRIPT, CodeLanguage.JAVASCRIPT}:
                match = re.search(
                    (
                        r"\b(app|router)\."
                        r"(get|post|put|patch|delete|head|options)"
                        r"\(['\"]([^'\"]+)['\"]\s*,\s*([A-Za-z_$][\w$]*)?"
                    ),
                    stripped,
                )
                if match:
                    mappings.append(
                        ApiMapping(
                            method=match.group(2).upper(),
                            route=match.group(3),
                            handler=match.group(4),
                            path=path,
                            language=language,
                            line=index,
                        )
                    )
            elif language == CodeLanguage.JAVA:
                match = re.search(
                    (
                        r"@(Get|Post|Put|Patch|Delete)Mapping"
                        r"(?:\((?:value\s*=\s*)?['\"]([^'\"]+)['\"])?"
                    ),
                    stripped,
                )
                if match:
                    mappings.append(
                        ApiMapping(
                            method=match.group(1).upper(),
                            route=match.group(2) or "/",
                            handler=self._next_java_method_name(lines, index),
                            path=path,
                            language=language,
                            line=index,
                        )
                    )
            elif language == CodeLanguage.GO:
                match = re.search(
                    r"\b(?:http\.)?HandleFunc\(['\"]([^'\"]+)['\"]\s*,\s*([A-Za-z_]\w*)",
                    stripped,
                )
                if match:
                    mappings.append(
                        ApiMapping(
                            method="ANY",
                            route=match.group(1),
                            handler=match.group(2),
                            path=path,
                            language=language,
                            line=index,
                        )
                    )
        return mappings

    def _extract_with_tree_sitter(
        self,
        content: str,
        path: str,
        language: CodeLanguage,
    ) -> list[CodeSymbol]:
        language_object = self._tree_sitter_language(language, path)
        if language_object is None:
            return []

        try:
            from tree_sitter import Language, Parser
        except ImportError:
            return []

        try:
            if not isinstance(language_object, Language):
                language_object = Language(language_object)
            parser = Parser()
            if hasattr(parser, "set_language"):
                parser.set_language(language_object)
            else:
                parser.language = language_object
            content_bytes = content.encode("utf-8")
            tree = parser.parse(content_bytes)
        except Exception:
            return []

        symbols: list[CodeSymbol] = []
        self._walk_tree_sitter_symbols(
            node=tree.root_node,
            content_bytes=content_bytes,
            path=path,
            language=language,
            symbols=symbols,
        )
        return symbols

    def _tree_sitter_language(self, language: CodeLanguage, path: str) -> Any | None:
        candidates: dict[CodeLanguage, list[tuple[str, str]]] = {
            CodeLanguage.PYTHON: [("tree_sitter_python", "language")],
            CodeLanguage.JAVASCRIPT: [("tree_sitter_javascript", "language")],
            CodeLanguage.TYPESCRIPT: [
                (
                    "tree_sitter_typescript",
                    "language_tsx" if path.endswith(".tsx") else "language_typescript",
                )
            ],
            CodeLanguage.JAVA: [("tree_sitter_java", "language")],
            CodeLanguage.GO: [("tree_sitter_go", "language")],
        }
        for module_name, function_name in candidates.get(language, []):
            try:
                module = importlib.import_module(module_name)
                return getattr(module, function_name)()
            except Exception:
                continue
        return None

    def _walk_tree_sitter_symbols(
        self,
        *,
        node: Any,
        content_bytes: bytes,
        path: str,
        language: CodeLanguage,
        symbols: list[CodeSymbol],
    ) -> None:
        kind_by_node_type = {
            "class_definition": "class",
            "function_definition": "function",
            "class_declaration": "class",
            "function_declaration": "function",
            "method_definition": "method",
            "method_declaration": "method",
            "constructor_declaration": "constructor",
            "interface_declaration": "interface",
            "enum_declaration": "enum",
            "function_declarator": "function",
            "method_declarator": "method",
        }
        kind = kind_by_node_type.get(node.type)
        name_node = node.child_by_field_name("name")

        if node.type == "variable_declarator":
            value_node = node.child_by_field_name("value")
            if value_node is not None and value_node.type in {"arrow_function", "function"}:
                kind = "function"
                name_node = node.child_by_field_name("name")

        if kind and name_node is not None:
            name = self._node_text(name_node, content_bytes)
            if name:
                symbols.append(
                    CodeSymbol(
                        name=name,
                        kind=kind,
                        path=path,
                        language=language,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        signature=self._signature_from_node(node, content_bytes),
                    )
                )

        for child in node.named_children:
            self._walk_tree_sitter_symbols(
                node=child,
                content_bytes=content_bytes,
                path=path,
                language=language,
                symbols=symbols,
            )

    def _node_text(self, node: Any, content_bytes: bytes) -> str:
        return content_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def _signature_from_node(self, node: Any, content_bytes: bytes) -> str:
        text = self._node_text(node, content_bytes).strip().splitlines()[0]
        if "{" in text:
            text = text.split("{", 1)[0].strip()
        return text[:300]

    def _extract_python_symbols(self, content: str, path: str) -> list[CodeSymbol]:
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return []

        symbols: list[CodeSymbol] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                symbols.append(
                    CodeSymbol(
                        name=node.name,
                        kind="class",
                        path=path,
                        language=CodeLanguage.PYTHON,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        signature=f"class {node.name}",
                    )
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = [arg.arg for arg in node.args.args]
                symbols.append(
                    CodeSymbol(
                        name=node.name,
                        kind="function",
                        path=path,
                        language=CodeLanguage.PYTHON,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        signature=f"def {node.name}({', '.join(args)})",
                    )
                )
        return symbols

    def _extract_ts_js_symbols(
        self,
        content: str,
        path: str,
        language: CodeLanguage,
    ) -> list[CodeSymbol]:
        symbols: list[CodeSymbol] = []
        for line_number, line in enumerate(content.splitlines(), start=1):
            patterns = [
                (r"\bclass\s+([A-Za-z_$][\w$]*)", "class"),
                (r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(", "function"),
                (
                    r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)"
                    r"\s*=\s*(?:async\s*)?\(",
                    "function",
                ),
                (
                    r"\bexport\s+(?:async\s+)?function\s+"
                    r"([A-Za-z_$][\w$]*)\s*\(",
                    "function",
                ),
            ]
            for pattern, kind in patterns:
                match = re.search(pattern, line)
                if match:
                    symbols.append(
                        CodeSymbol(
                            name=match.group(1),
                            kind=kind,
                            path=path,
                            language=language,
                            start_line=line_number,
                            end_line=line_number,
                            signature=line.strip(),
                        )
                    )
        return symbols

    def _extract_java_symbols(self, content: str, path: str) -> list[CodeSymbol]:
        symbols: list[CodeSymbol] = []
        for line_number, line in enumerate(content.splitlines(), start=1):
            class_match = re.search(r"\b(class|interface|enum)\s+([A-Za-z_]\w*)", line)
            method_match = re.search(
                (
                    r"\b(?:public|private|protected)?\s*(?:static\s+)?"
                    r"[\w<>\[\]]+\s+([A-Za-z_]\w*)\s*\("
                ),
                line,
            )
            if class_match:
                symbols.append(
                    CodeSymbol(
                        name=class_match.group(2),
                        kind=class_match.group(1),
                        path=path,
                        language=CodeLanguage.JAVA,
                        start_line=line_number,
                        end_line=line_number,
                        signature=line.strip(),
                    )
                )
            elif method_match:
                symbols.append(
                    CodeSymbol(
                        name=method_match.group(1),
                        kind="method",
                        path=path,
                        language=CodeLanguage.JAVA,
                        start_line=line_number,
                        end_line=line_number,
                        signature=line.strip(),
                    )
                )
        return symbols

    def _extract_go_symbols(self, content: str, path: str) -> list[CodeSymbol]:
        symbols: list[CodeSymbol] = []
        for line_number, line in enumerate(content.splitlines(), start=1):
            match = re.search(r"\bfunc\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*\(", line)
            if match:
                symbols.append(
                    CodeSymbol(
                        name=match.group(1),
                        kind="function",
                        path=path,
                        language=CodeLanguage.GO,
                        start_line=line_number,
                        end_line=line_number,
                        signature=line.strip(),
                    )
                )
        return symbols

    def _next_python_function_name(self, lines: list[str], decorator_line: int) -> str | None:
        for line in lines[decorator_line:]:
            match = re.match(r"\s*(?:async\s+)?def\s+(\w+)\s*\(", line)
            if match:
                return match.group(1)
        return None

    def _next_java_method_name(self, lines: list[str], annotation_line: int) -> str | None:
        for line in lines[annotation_line:]:
            match = re.search(r"\b([A-Za-z_]\w*)\s*\(", line)
            if match:
                return match.group(1)
        return None

    def _should_analyze(
        self,
        path: Path,
        repository_path: Path,
        include_paths: set[str] | None,
    ) -> bool:
        if not path.is_file():
            return False
        relative = path.relative_to(repository_path)
        if include_paths is not None and relative.as_posix() not in include_paths:
            return False
        if any(part in self._settings.code_intelligence_exclude_dirs for part in relative.parts):
            return False
        if path.suffix.lower() not in self._settings.code_intelligence_include_extensions:
            return False
        try:
            if path.stat().st_size > self._settings.code_intelligence_max_file_bytes:
                return False
        except OSError:
            return False
        return True


def detect_language(path: Path) -> CodeLanguage:
    suffix = path.suffix.lower()
    if suffix == ".py":
        return CodeLanguage.PYTHON
    if suffix in {".ts", ".tsx"}:
        return CodeLanguage.TYPESCRIPT
    if suffix in {".js", ".jsx"}:
        return CodeLanguage.JAVASCRIPT
    if suffix == ".java":
        return CodeLanguage.JAVA
    if suffix == ".go":
        return CodeLanguage.GO
    if suffix in {".md", ".markdown"}:
        return CodeLanguage.MARKDOWN
    return CodeLanguage.UNKNOWN
