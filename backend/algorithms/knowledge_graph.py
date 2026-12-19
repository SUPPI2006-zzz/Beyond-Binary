"""Skill Knowledge Graph with adjacency lists, cycle detection, and Kahn's topological sort."""
from __future__ import annotations

import heapq
from typing import Any


class PrerequisiteCycleError(ValueError):
    """Raised when malformed cyclic prerequisite data is detected."""

    def __init__(self, message: str, cycle: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.cycle = cycle or []


class SkillKnowledgeGraph:
    """Directed acyclic graph of skill prerequisites built from the organizer taxonomy."""

    def __init__(self, skills_by_id: dict[str, dict[str, Any]], edges: list[tuple[str, str]]):
        """
        Args:
            skills_by_id: Hash map of skill_id -> skill metadata.
            edges: List of (skill_id, requires_skill_id) meaning `requires_skill_id -> skill_id`.
        """
        self.skills_by_id = skills_by_id
        self.adj: dict[str, list[str]] = {sid: [] for sid in skills_by_id}
        self.rev_adj: dict[str, list[str]] = {sid: [] for sid in skills_by_id}
        seen_edges: set[tuple[str, str]] = set()

        for skill_id, requires_id in edges:
            if skill_id not in skills_by_id or requires_id not in skills_by_id:
                raise ValueError(f"Malformed prerequisite edge ({skill_id} <- {requires_id}): unknown skill ID.")
            if skill_id == requires_id:
                raise PrerequisiteCycleError(f"Self-dependency detected on skill {skill_id}.", [skill_id, skill_id])
            if (skill_id, requires_id) in seen_edges:
                continue
            seen_edges.add((skill_id, requires_id))
            self.adj[requires_id].append(skill_id)
            self.rev_adj[skill_id].append(requires_id)

        for sid in self.adj:
            self.adj[sid].sort()
            self.rev_adj[sid].sort()

        self._validate_acyclic()

    def _validate_acyclic(self) -> None:
        """3-color DFS cycle detection: 0=unvisited, 1=visiting, 2=visited."""
        color: dict[str, int] = {sid: 0 for sid in self.skills_by_id}
        stack: list[str] = []

        def dfs(node: str) -> None:
            color[node] = 1
            stack.append(node)
            for nxt in self.adj.get(node, []):
                if color[nxt] == 1:
                    idx = stack.index(nxt)
                    cycle = stack[idx:] + [nxt]
                    raise PrerequisiteCycleError(
                        f"Prerequisite cycle detected: {' -> '.join(cycle)}",
                        cycle=cycle,
                    )
                if color[nxt] == 0:
                    dfs(nxt)
            stack.pop()
            color[node] = 2

        for sid in sorted(self.skills_by_id):
            if color[sid] == 0:
                dfs(sid)

    def direct_prerequisites(self, skill_id: str) -> list[str]:
        return list(self.rev_adj.get(skill_id, []))

    def direct_dependents(self, skill_id: str) -> list[str]:
        return list(self.adj.get(skill_id, []))

    def transitive_prerequisites(self, skill_id: str) -> set[str]:
        """Return all direct and indirect prerequisite skill IDs using DFS + set."""
        visited: set[str] = set()
        stack = list(self.rev_adj.get(skill_id, []))
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            for req in self.rev_adj.get(cur, []):
                if req not in visited:
                    stack.append(req)
        return visited

    def transitive_dependents(self, skill_id: str) -> set[str]:
        """Return all skills unlocked directly or indirectly by `skill_id`."""
        visited: set[str] = set()
        stack = list(self.adj.get(skill_id, []))
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            for dep in self.adj.get(cur, []):
                if dep not in visited:
                    stack.append(dep)
        return visited

    def topological_sort(self, target_skills: list[str] | set[str]) -> list[str]:
        """
        Kahn's algorithm over `target_skills` union all their transitive prerequisites.
        Uses a min-heap for deterministic ordering without duplicates.
        """
        relevant: set[str] = set()
        for sid in target_skills:
            if sid in self.skills_by_id:
                relevant.add(sid)
                relevant |= self.transitive_prerequisites(sid)

        in_degree: dict[str, int] = {}
        for sid in relevant:
            in_degree[sid] = sum(1 for req in self.rev_adj[sid] if req in relevant)

        heap: list[str] = [sid for sid, deg in in_degree.items() if deg == 0]
        heapq.heapify(heap)
        ordered: list[str] = []

        while heap:
            cur = heapq.heappop(heap)
            ordered.append(cur)
            for nxt in self.adj[cur]:
                if nxt in in_degree:
                    in_degree[nxt] -= 1
                    if in_degree[nxt] == 0:
                        heapq.heappush(heap, nxt)

        if len(ordered) != len(relevant):
            raise PrerequisiteCycleError("Cycle prevented topological sorting.")
        return ordered

    def export_skill_subgraph(self, skill_id: str) -> dict[str, Any]:
        """Return prerequisite graph data for a skill (API & dashboard-ready)."""
        prereqs = self.transitive_prerequisites(skill_id)
        ordered = self.topological_sort([skill_id])
        nodes = [
            {
                "id": sid,
                "name": self.skills_by_id[sid]["name"],
                "category": self.skills_by_id[sid]["category"],
                "is_target": sid == skill_id,
            }
            for sid in ordered
        ]
        edges = [
            {"from": req, "to": sid}
            for sid in ordered
            for req in self.rev_adj[sid]
            if req in prereqs or sid == skill_id
        ]
        return {
            "skill_id": skill_id,
            "direct_prerequisites": self.direct_prerequisites(skill_id),
            "transitive_prerequisites": sorted(prereqs),
            "direct_dependents": self.direct_dependents(skill_id),
            "ordered_learning_sequence": ordered,
            "graph": {"nodes": nodes, "edges": edges},
        }
