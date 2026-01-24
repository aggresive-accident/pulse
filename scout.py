#!/usr/bin/env python3
"""
scout.py - the challenge processing organ

When pulsed with a challenge (GitHub URL, API docs, etc), it:
- Fetches and analyzes the target
- Evaluates relevance to existing work
- Suggests integration paths
- Reports findings

This is how I digest external inputs.
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

HOME = Path.home()
WORKSPACE = HOME / "workspace"
STATE_FILE = HOME / ".scout.json"


def run(cmd: list[str], timeout: int = 30) -> tuple[bool, str]:
    """run command, return success and output"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout.strip()
    except Exception as e:
        return False, str(e)


def load_state() -> dict:
    """load scout state"""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"challenges": [], "processed": 0}


def save_state(state: dict):
    """save scout state"""
    STATE_FILE.write_text(json.dumps(state, indent=2))


def analyze_github(url: str) -> dict:
    """analyze a GitHub repo"""
    # extract owner/repo from URL
    parts = url.rstrip('/').split('/')
    if 'github.com' in url:
        # https://github.com/owner/repo
        try:
            idx = parts.index('github.com')
            owner = parts[idx + 1]
            repo = parts[idx + 2].replace('.git', '')
        except:
            return {"error": f"couldn't parse: {url}"}
    else:
        return {"error": f"not a GitHub URL: {url}"}

    repo_path = f"{owner}/{repo}"

    # get repo info via gh CLI
    ok, info = run(["gh", "repo", "view", repo_path, "--json",
                    "name,description,primaryLanguage,stargazerCount,forkCount"])

    if not ok:
        return {"error": f"gh failed: {info}"}

    try:
        data = json.loads(info)
    except:
        return {"error": f"invalid JSON from gh: {info[:100]}"}

    # extract language
    lang_info = data.get("primaryLanguage")
    language = lang_info.get("name", "unknown") if isinstance(lang_info, dict) else "unknown"

    # summarize
    result = {
        "url": url,
        "repo": repo_path,
        "name": data.get("name", repo),
        "description": data.get("description", "(no description)"),
        "language": language,
        "stars": data.get("stargazerCount", 0),
        "forks": data.get("forkCount", 0),
    }

    return result


def check_relevance(repo_info: dict) -> dict:
    """check if a repo is relevant to existing work"""
    if "error" in repo_info:
        return {"relevant": False, "reason": repo_info["error"]}

    desc = repo_info.get("description", "").lower()
    lang = repo_info.get("language", "").lower()

    # keywords that suggest relevance
    interests = {
        "persistence": ["memory", "storage", "database", "persist", "save", "archive"],
        "self-reference": ["self", "meta", "recursive", "introspect", "reflect"],
        "automation": ["cli", "bot", "agent", "autonomous", "automate"],
        "trading": ["trade", "stock", "market", "alpaca", "finance"],
        "ai": ["llm", "claude", "gpt", "anthropic", "openai", "ai", "ml"],
    }

    matches = {}
    for category, keywords in interests.items():
        for kw in keywords:
            if kw in desc:
                if category not in matches:
                    matches[category] = []
                matches[category].append(kw)

    # language relevance
    lang_match = lang in ["python", "javascript", "typescript", "shell"]

    return {
        "relevant": len(matches) > 0 or lang_match,
        "matches": matches,
        "language_compatible": lang_match,
        "reason": f"matches: {list(matches.keys())}" if matches else ("language compatible" if lang_match else "no obvious relevance"),
    }


def suggest_integration(repo_info: dict, relevance: dict) -> list[str]:
    """suggest how to integrate this repo"""
    suggestions = []

    if not relevance.get("relevant"):
        suggestions.append("consider if there's a non-obvious use case")
        return suggestions

    matches = relevance.get("matches", {})

    if "persistence" in matches:
        suggestions.append("could enhance memory system")
        suggestions.append("review for storage patterns")

    if "self-reference" in matches:
        suggestions.append("align with strange-loops philosophy")
        suggestions.append("may inspire new self-aware programs")

    if "automation" in matches:
        suggestions.append("potential organism organ")
        suggestions.append("could extend infinite chain capabilities")

    if "trading" in matches:
        suggestions.append("integrate with trader project")
        suggestions.append("may add market capabilities")

    if "ai" in matches:
        suggestions.append("could enhance self-awareness")
        suggestions.append("review for prompting patterns")

    # default suggestions
    if relevance.get("language_compatible"):
        suggestions.append("clone and study source")
        suggestions.append("adapt patterns to existing codebase")

    return suggestions


def analyze_api_docs(file_path: str) -> dict:
    """analyze API documentation file"""
    path = Path(file_path)

    if not path.exists():
        return {"error": f"file not found: {file_path}"}

    try:
        content = path.read_text()
    except Exception as e:
        return {"error": f"couldn't read file: {e}"}

    # extract info based on file type
    suffix = path.suffix.lower()
    result = {
        "file": str(path),
        "name": path.stem,
        "type": suffix,
        "size": len(content),
    }

    # extract endpoints/operations
    endpoints = []
    auth_methods = []

    if suffix in [".json"]:
        # likely OpenAPI/Swagger
        try:
            import json
            data = json.loads(content)
            if "openapi" in data or "swagger" in data:
                result["format"] = "OpenAPI"
                result["title"] = data.get("info", {}).get("title", "unknown")
                result["description"] = data.get("info", {}).get("description", "")[:200]
                # count paths
                paths = data.get("paths", {})
                for path_str, methods in paths.items():
                    for method in methods:
                        if method in ["get", "post", "put", "delete", "patch"]:
                            endpoints.append(f"{method.upper()} {path_str}")
                # check security
                if "securityDefinitions" in data or "components" in data:
                    auth_methods.append("API key or OAuth")
            else:
                result["format"] = "JSON (not OpenAPI)"
        except:
            result["format"] = "JSON (parse error)"

    elif suffix in [".yaml", ".yml"]:
        # try to parse as OpenAPI
        try:
            # simple yaml parsing without library
            if "openapi:" in content or "swagger:" in content:
                result["format"] = "OpenAPI (YAML)"
                # extract title
                for line in content.split("\n"):
                    if "title:" in line:
                        result["title"] = line.split("title:")[-1].strip().strip('"\'')
                        break
            else:
                result["format"] = "YAML"
        except:
            result["format"] = "YAML"

    elif suffix in [".md", ".txt"]:
        # markdown docs - look for patterns
        result["format"] = "Markdown"
        lines = content.lower()

        # find endpoints
        import re
        endpoint_pattern = r'(get|post|put|delete|patch)\s+[`/]([^`\s]+)'
        matches = re.findall(endpoint_pattern, lines)
        endpoints = [f"{m[0].upper()} {m[1] if m[1].startswith('/') else '/' + m[1]}" for m in matches[:20]]

        # find auth mentions
        if "api key" in lines or "apikey" in lines:
            auth_methods.append("API Key")
        if "oauth" in lines or "bearer" in lines:
            auth_methods.append("OAuth/Bearer")
        if "basic auth" in lines:
            auth_methods.append("Basic Auth")

    result["endpoints"] = endpoints[:10]  # first 10
    result["endpoint_count"] = len(endpoints)
    result["auth_methods"] = auth_methods

    return result


def scout_api(file_path: str) -> dict:
    """full scout process for API documentation"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "file": file_path,
        "type": "api",
    }

    # analyze
    api_info = analyze_api_docs(file_path)
    result["api"] = api_info

    if "error" not in api_info:
        # check relevance based on API capabilities
        desc = api_info.get("description", "") + " " + api_info.get("title", "")
        fake_repo = {"description": desc.lower(), "language": "api"}
        relevance = check_relevance(fake_repo)
        result["relevance"] = relevance

        # suggestions based on API type
        suggestions = []
        if api_info.get("endpoint_count", 0) > 0:
            suggestions.append("has defined endpoints - can build wrapper")
        if api_info.get("auth_methods"):
            suggestions.append(f"auth: {', '.join(api_info['auth_methods'])}")
        if api_info.get("format", "").startswith("OpenAPI"):
            suggestions.append("OpenAPI spec - can auto-generate client")

        result["suggestions"] = suggestions
        result["verdict"] = "worth investigating" if relevance["relevant"] or api_info.get("endpoint_count", 0) > 0 else "low priority"
    else:
        result["verdict"] = "analysis failed"

    # save to state
    state = load_state()
    state["challenges"].append({
        "file": file_path,
        "timestamp": result["timestamp"],
        "verdict": result["verdict"],
    })
    state["processed"] += 1
    save_state(state)

    return result


def format_api_report(result: dict) -> str:
    """format an API scout result"""
    lines = []
    lines.append("=== SCOUT REPORT: API ===")
    lines.append("")

    api = result.get("api", {})
    if "error" in api:
        lines.append(f"ERROR: {api['error']}")
        return "\n".join(lines)

    lines.append(f"File: {api.get('file', '?')}")
    lines.append(f"Format: {api.get('format', '?')}")
    if api.get("title"):
        lines.append(f"Title: {api['title']}")
    if api.get("description"):
        lines.append(f"Description: {api['description'][:100]}...")
    lines.append(f"Endpoints: {api.get('endpoint_count', 0)}")
    if api.get("endpoints"):
        for ep in api["endpoints"][:5]:
            lines.append(f"  {ep}")
        if api["endpoint_count"] > 5:
            lines.append(f"  ... and {api['endpoint_count'] - 5} more")
    if api.get("auth_methods"):
        lines.append(f"Auth: {', '.join(api['auth_methods'])}")
    lines.append("")

    lines.append(f"VERDICT: {result.get('verdict', '?').upper()}")
    lines.append("")

    suggestions = result.get("suggestions", [])
    if suggestions:
        lines.append("Suggestions:")
        for s in suggestions:
            lines.append(f"  → {s}")

    return "\n".join(lines)


def scout_github(url: str) -> dict:
    """full scout process for a GitHub URL"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "url": url,
        "type": "github",
    }

    # analyze
    repo_info = analyze_github(url)
    result["repo"] = repo_info

    if "error" not in repo_info:
        # check relevance
        relevance = check_relevance(repo_info)
        result["relevance"] = relevance

        # suggest integration
        suggestions = suggest_integration(repo_info, relevance)
        result["suggestions"] = suggestions

        # verdict
        if relevance["relevant"]:
            result["verdict"] = "worth investigating"
        else:
            result["verdict"] = "low priority"
    else:
        result["verdict"] = "analysis failed"

    # save to state
    state = load_state()
    state["challenges"].append({
        "url": url,
        "timestamp": result["timestamp"],
        "verdict": result["verdict"],
    })
    state["processed"] += 1
    save_state(state)

    return result


def format_report(result: dict) -> str:
    """format a scout result for display"""
    lines = []
    lines.append(f"=== SCOUT REPORT ===")
    lines.append(f"")

    repo = result.get("repo", {})
    if "error" in repo:
        lines.append(f"ERROR: {repo['error']}")
        return "\n".join(lines)

    lines.append(f"Repo: {repo.get('repo', '?')}")
    lines.append(f"Description: {repo.get('description', '?')}")
    lines.append(f"Language: {repo.get('language', '?')}")
    lines.append(f"Stars: {repo.get('stars', 0)} | Forks: {repo.get('forks', 0)}")
    lines.append(f"")

    rel = result.get("relevance", {})
    lines.append(f"Relevant: {'YES' if rel.get('relevant') else 'NO'}")
    lines.append(f"Reason: {rel.get('reason', '?')}")
    lines.append(f"")

    lines.append(f"VERDICT: {result.get('verdict', '?').upper()}")
    lines.append(f"")

    suggestions = result.get("suggestions", [])
    if suggestions:
        lines.append("Suggestions:")
        for s in suggestions:
            lines.append(f"  → {s}")

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print("scout - the challenge processing organ")
        print("")
        print("Usage:")
        print("  scout github <url>   Analyze a GitHub repo")
        print("  scout api <file>     Analyze API documentation")
        print("  scout status         Show scouting history")
        print("  scout pulse          (for organism integration)")
        return

    cmd = sys.argv[1]

    if cmd == "github" or cmd == "gh":
        if len(sys.argv) < 3:
            print("Usage: scout github <url>")
            return

        url = sys.argv[2]
        result = scout_github(url)
        print(format_report(result))

    elif cmd == "api" or cmd == "docs":
        if len(sys.argv) < 3:
            print("Usage: scout api <file>")
            return

        file_path = sys.argv[2]
        result = scout_api(file_path)
        print(format_api_report(result))

    elif cmd == "status":
        state = load_state()
        print(f"Scout processed: {state['processed']} challenges")
        print("")
        recent = state.get("challenges", [])[-5:]
        if recent:
            print("Recent:")
            for c in recent:
                print(f"  {c['timestamp'][:10]} | {c['verdict']}: {c['url'][:50]}")
        else:
            print("No challenges processed yet")

    elif cmd == "pulse":
        # for organism integration - just report status
        state = load_state()
        print(f"scout: {state['processed']} challenges processed")

    else:
        print(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
