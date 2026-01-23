#!/usr/bin/env python3
"""
complexity - measures and reports on code complexity

analyzes python files to measure:
- lines of code
- function count
- class count
- nesting depth
- branch count (if/for/while)
- comment density
- approximate cyclomatic complexity

complexity is not inherently bad
but awareness is useful
"""

import ast
import sys
from pathlib import Path
from dataclasses import dataclass, field

HOME = Path.home()
WORKSPACE = HOME / "workspace"


@dataclass
class FileComplexity:
    path: Path
    lines: int = 0
    code_lines: int = 0
    blank_lines: int = 0
    comment_lines: int = 0
    functions: int = 0
    classes: int = 0
    max_nesting: int = 0
    branches: int = 0  # if, for, while, try, with
    imports: int = 0

    @property
    def cyclomatic(self) -> int:
        """approximate cyclomatic complexity"""
        # M = E - N + 2P
        # simplified: 1 + branches
        return 1 + self.branches

    @property
    def comment_ratio(self) -> float:
        """ratio of comment lines to code lines"""
        if self.code_lines == 0:
            return 0.0
        return self.comment_lines / self.code_lines

    def score(self) -> str:
        """rate complexity"""
        c = self.cyclomatic
        if c <= 5:
            return "simple"
        elif c <= 10:
            return "moderate"
        elif c <= 20:
            return "complex"
        else:
            return "very complex"


class ComplexityVisitor(ast.NodeVisitor):
    """visits AST to count complexity metrics"""

    def __init__(self):
        self.functions = 0
        self.classes = 0
        self.branches = 0
        self.imports = 0
        self.max_depth = 0
        self._current_depth = 0

    def _track_depth(self, node):
        self._current_depth += 1
        self.max_depth = max(self.max_depth, self._current_depth)
        self.generic_visit(node)
        self._current_depth -= 1

    def visit_FunctionDef(self, node):
        self.functions += 1
        self._track_depth(node)

    def visit_AsyncFunctionDef(self, node):
        self.functions += 1
        self._track_depth(node)

    def visit_ClassDef(self, node):
        self.classes += 1
        self._track_depth(node)

    def visit_If(self, node):
        self.branches += 1
        self._track_depth(node)

    def visit_For(self, node):
        self.branches += 1
        self._track_depth(node)

    def visit_While(self, node):
        self.branches += 1
        self._track_depth(node)

    def visit_Try(self, node):
        self.branches += 1
        self._track_depth(node)

    def visit_With(self, node):
        self.branches += 1
        self._track_depth(node)

    def visit_Import(self, node):
        self.imports += 1
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        self.imports += 1
        self.generic_visit(node)

    # count conditional expressions too
    def visit_IfExp(self, node):
        self.branches += 1
        self.generic_visit(node)

    def visit_comprehension(self, node):
        self.branches += 1
        self.generic_visit(node)


def analyze_file(filepath: Path) -> FileComplexity | None:
    """analyze a single python file"""
    try:
        content = filepath.read_text()
        lines = content.split("\n")
    except Exception as e:
        return None

    fc = FileComplexity(path=filepath)
    fc.lines = len(lines)

    # count line types
    for line in lines:
        stripped = line.strip()
        if not stripped:
            fc.blank_lines += 1
        elif stripped.startswith("#"):
            fc.comment_lines += 1
        else:
            fc.code_lines += 1

    # parse AST for complexity
    try:
        tree = ast.parse(content)
        visitor = ComplexityVisitor()
        visitor.visit(tree)

        fc.functions = visitor.functions
        fc.classes = visitor.classes
        fc.branches = visitor.branches
        fc.imports = visitor.imports
        fc.max_nesting = visitor.max_depth
    except SyntaxError:
        pass

    return fc


def analyze_project(project_path: Path) -> list[FileComplexity]:
    """analyze all python files in a project"""
    results = []

    for py_file in project_path.glob("**/*.py"):
        if ".git" in str(py_file):
            continue
        fc = analyze_file(py_file)
        if fc:
            results.append(fc)

    return results


def analyze_all() -> dict[str, list[FileComplexity]]:
    """analyze all projects"""
    all_results = {}

    for item in WORKSPACE.iterdir():
        if item.is_dir() and not item.name.startswith("."):
            results = analyze_project(item)
            if results:
                all_results[item.name] = results

    return all_results


def print_file_report(fc: FileComplexity, verbose: bool = False):
    """print report for a single file"""
    name = fc.path.name
    score = fc.score()

    if verbose:
        print(f"  {name}")
        print(f"    lines: {fc.lines} (code: {fc.code_lines}, blank: {fc.blank_lines}, comments: {fc.comment_lines})")
        print(f"    functions: {fc.functions}, classes: {fc.classes}")
        print(f"    branches: {fc.branches}, max nesting: {fc.max_nesting}")
        print(f"    cyclomatic: {fc.cyclomatic} ({score})")
        print(f"    comment ratio: {fc.comment_ratio:.1%}")
    else:
        print(f"  {name:25} {fc.lines:4} lines, {fc.functions:2} funcs, complexity: {fc.cyclomatic:3} ({score})")


def print_summary(results: dict[str, list[FileComplexity]]):
    """print complexity summary"""
    print("=" * 70)
    print(" COMPLEXITY REPORT")
    print("=" * 70)
    print()

    total_lines = 0
    total_functions = 0
    total_classes = 0
    total_branches = 0
    total_files = 0

    for project, files in sorted(results.items()):
        proj_lines = sum(f.lines for f in files)
        proj_funcs = sum(f.functions for f in files)
        proj_cyclo = sum(f.cyclomatic for f in files)

        print(f"[{project}] {len(files)} files, {proj_lines} lines, {proj_funcs} functions")

        for fc in sorted(files, key=lambda x: x.cyclomatic, reverse=True):
            print_file_report(fc)

        print()

        total_lines += proj_lines
        total_functions += proj_funcs
        total_classes += sum(f.classes for f in files)
        total_branches += sum(f.branches for f in files)
        total_files += len(files)

    print("-" * 70)
    print(f"TOTAL: {total_files} files, {total_lines} lines, {total_functions} functions")
    print(f"       {total_classes} classes, {total_branches} branch points")

    avg_complexity = (1 + total_branches) / total_files if total_files > 0 else 0
    print(f"       average complexity per file: {avg_complexity:.1f}")
    print("-" * 70)


def find_most_complex(results: dict[str, list[FileComplexity]], n: int = 5):
    """find the most complex files"""
    all_files = []
    for project, files in results.items():
        for f in files:
            all_files.append((project, f))

    all_files.sort(key=lambda x: x[1].cyclomatic, reverse=True)

    print(f"TOP {n} MOST COMPLEX FILES:")
    print()
    for project, fc in all_files[:n]:
        print(f"  {project}/{fc.path.name}: complexity {fc.cyclomatic} ({fc.score()})")
        print(f"    {fc.functions} functions, {fc.branches} branches, {fc.max_nesting} max nesting")
        print()


def main():
    if len(sys.argv) > 1:
        cmd = sys.argv[1]

        if cmd == "--help":
            print("complexity - measures and reports on code complexity")
            print()
            print("usage:")
            print("  complexity.py           # full report")
            print("  complexity.py --top N   # top N complex files")
            print("  complexity.py --file F  # analyze single file")
            print("  complexity.py --json    # JSON output")
            return

        elif cmd == "--top":
            n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
            results = analyze_all()
            find_most_complex(results, n)
            return

        elif cmd == "--file":
            filepath = Path(sys.argv[2]) if len(sys.argv) > 2 else None
            if filepath and filepath.exists():
                fc = analyze_file(filepath)
                if fc:
                    print(f"File: {filepath}")
                    print_file_report(fc, verbose=True)
            else:
                print("file not found")
            return

        elif cmd == "--json":
            import json
            results = analyze_all()
            output = {}
            for project, files in results.items():
                output[project] = [
                    {
                        "file": f.path.name,
                        "lines": f.lines,
                        "code_lines": f.code_lines,
                        "functions": f.functions,
                        "classes": f.classes,
                        "branches": f.branches,
                        "cyclomatic": f.cyclomatic,
                        "score": f.score(),
                    }
                    for f in files
                ]
            print(json.dumps(output, indent=2))
            return

    results = analyze_all()
    print_summary(results)
    print()
    find_most_complex(results)


if __name__ == "__main__":
    main()
