"""Nexus-like MCP server: look up build artifacts, versions and policy checks.

The sample data in components.json follows the shape of the Nexus Repository REST API
search response (``GET /service/rest/v1/search``): items with id, repository, format,
group, name, version and assets. Two extra fields stand in for what Nexus Firewall or
IQ Server add: each component's dependencies, and advisories.json.

To point this at a real Nexus later, replace ``load_components()`` with a call to that
REST API; the tools and the gateway stay the same.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..protocol import MCPServer, ToolError

ALLOWED_LICENSES = {"Apache-2.0", "MIT", "BSD-3-Clause", "BSD-2-Clause", "EPL-2.0"}
FORMATS = ["", "maven2", "npm", "pypi", "nuget", "docker"]


def version_key(version: str):
    parts = []
    for piece in version.replace("-", ".").split("."):
        parts.append((0, int(piece)) if piece.isdigit() else (1, piece))
    return parts


def build(data_dir: Path, _cfg=None) -> MCPServer:
    server = MCPServer("nexus", "1.0.0", "Artifact repository (Nexus-like)",
                       instructions="Look up build artifacts. check_policy tells you whether a component "
                                    "version may be released.")

    def load_components() -> list[dict]:
        return json.loads((Path(data_dir) / "components.json").read_text(encoding="utf-8"))["items"]

    def load_advisories() -> list[dict]:
        return json.loads((Path(data_dir) / "advisories.json").read_text(encoding="utf-8"))["advisories"]

    def find(name: str, version: str) -> dict:
        for c in load_components():
            if c["name"] == name and c["version"] == version:
                return c
        versions = sorted({c["version"] for c in load_components() if c["name"] == name}, key=version_key)
        hint = f" Known versions: {', '.join(versions)}" if versions else " No component with that name."
        raise ToolError(f"{name} {version} is not in the repository.{hint}")

    @server.tool(description="List the hosted repositories and how many components each holds.")
    def list_repositories():
        repos = {}
        for c in load_components():
            r = repos.setdefault(c["repository"], {"name": c["repository"], "format": c["format"], "components": 0})
            r["components"] += 1
        return {"repositories": sorted(repos.values(), key=lambda r: r["name"])}

    @server.tool(description="Search components by name (substring), format or repository.",
                 params={"name": {"type": "string", "default": "", "maxLength": 100},
                         "format": {"type": "string", "enum": FORMATS, "default": ""},
                         "repository": {"type": "string", "default": "", "maxLength": 100}})
    def search_components(name: str = "", format: str = "", repository: str = ""):
        rows = [c for c in load_components()
                if name.lower() in c["name"].lower()
                and (not format or c["format"] == format)
                and (not repository or c["repository"] == repository)]
        rows.sort(key=lambda c: (c["name"], version_key(c["version"])))
        return {"items": [{k: c[k] for k in ("id", "repository", "format", "group", "name", "version")}
                          for c in rows[:100]], "total": len(rows)}

    @server.tool(description="Get one component version: assets, checksums, licence and dependencies.",
                 params={"name": {"type": "string", "maxLength": 100},
                         "version": {"type": "string", "maxLength": 50}},
                 required=["name", "version"])
    def get_component(name: str, version: str):
        return find(name, version)

    @server.tool(description="Get the newest released version of a component (snapshots are left out).",
                 params={"name": {"type": "string", "maxLength": 100}},
                 required=["name"])
    def latest_version(name: str):
        releases = [c for c in load_components() if c["name"] == name and "SNAPSHOT" not in c["version"]]
        if not releases:
            raise ToolError(f"no released versions of {name!r}")
        newest = max(releases, key=lambda c: version_key(c["version"]))
        return {"name": name, "version": newest["version"], "repository": newest["repository"]}

    @server.tool(description="Check a component version against the release policy: licence allow-list, "
                             "known advisories in its dependencies, and snapshot builds. Verdict pass, warn or fail.",
                 params={"name": {"type": "string", "maxLength": 100},
                         "version": {"type": "string", "maxLength": 50}},
                 required=["name", "version"])
    def check_policy(name: str, version: str):
        c = find(name, version)
        violations, warnings = [], []
        if "SNAPSHOT" in c["version"] or c["repository"].endswith("snapshots"):
            violations.append("snapshot builds cannot be released")
        if c.get("license") not in ALLOWED_LICENSES:
            violations.append(f"licence {c.get('license')!r} is not on the allow-list")
        for dep in c.get("dependencies", []):
            if dep.get("license") and dep["license"] not in ALLOWED_LICENSES:
                warnings.append(f"dependency {dep['name']} {dep['version']} has licence {dep['license']!r}")
            for adv in load_advisories():
                if adv["package"] == dep["name"] and dep["version"] in adv["affected_versions"]:
                    item = (f"{adv['id']} ({adv['severity']}) in {dep['name']} {dep['version']}: "
                            f"{adv['title']}. Fixed in {adv['fixed_in']}.")
                    (violations if adv["severity"] in ("critical", "high") else warnings).append(item)
        if violations:
            verdict = "fail"
        elif warnings:
            verdict = "warn"
        else:
            verdict = "pass"
        return {"component": f"{c['group']}:{name}:{version}", "verdict": verdict,
                "violations": violations, "warnings": warnings}

    return server
