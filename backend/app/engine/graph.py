"""Skill-graph traversal helpers.

Purpose:
    Topological order, direct and transitive prerequisites and dependents, and
    depth per skill (length of the longest prerequisite chain below it; skills
    without prerequisites have depth 0). All lists come back in topological
    order so results are deterministic.

Errors:
    :class:`GraphError` for cycles or references to unknown skills.
"""

from collections.abc import Iterable, Mapping, Sequence

from app.content.models import SkillDef


class GraphError(ValueError):
    """Raised for graphs with cycles or references to unknown nodes."""


def topological_order(prereqs: Mapping[str, Sequence[str]]) -> list[str]:
    """Return node IDs in prerequisite-before-dependent order.

    Args:
        prereqs: Direct prerequisites per node. Insertion order breaks ties, so
            the result is deterministic for a given file order.

    Returns:
        list[str]: Every node exactly once; each node after all its prerequisites.

    Raises:
        GraphError: If a prerequisite is unknown or the graph has a cycle.
    """
    order_index = {node: index for index, node in enumerate(prereqs)}
    missing = sorted(
        {req for reqs in prereqs.values() for req in reqs if req not in order_index}
    )
    if missing:
        raise GraphError(f"Unknown prerequisite(s): {', '.join(missing)}")

    remaining = {node: set(reqs) for node, reqs in prereqs.items()}
    ordered: list[str] = []
    while remaining:
        ready = [node for node, reqs in remaining.items() if not reqs]
        if not ready:
            raise GraphError(f"Cycle among: {', '.join(sorted(remaining))}")
        ready.sort(key=order_index.__getitem__)
        node = ready[0]
        ordered.append(node)
        del remaining[node]
        for reqs in remaining.values():
            reqs.discard(node)
    return ordered


class SkillGraph:
    """Immutable prerequisite graph with precomputed traversal results.

    Args:
        prereqs: Direct prerequisites per skill, in file order.

    Raises:
        GraphError: For cycles or unknown prerequisites.
    """

    def __init__(self, prereqs: Mapping[str, Sequence[str]]) -> None:
        self.order: tuple[str, ...] = tuple(topological_order(prereqs))
        self.index: dict[str, int] = {node: i for i, node in enumerate(self.order)}
        self._prereqs = {node: self.sort(prereqs[node]) for node in self.order}
        dependents: dict[str, list[str]] = {node: [] for node in self.order}
        for node in self.order:
            for req in self._prereqs[node]:
                dependents[req].append(node)
        self._dependents = {node: tuple(deps) for node, deps in dependents.items()}
        self.depth: dict[str, int] = {}
        for node in self.order:
            self.depth[node] = max(
                (self.depth[req] + 1 for req in self._prereqs[node]), default=0
            )
        self._all_prereqs = {
            node: self._closure(node, self._prereqs) for node in self.order
        }
        self._all_dependents = {
            node: self._closure(node, self._dependents) for node in self.order
        }

    @classmethod
    def from_skills(cls, skills: Iterable[SkillDef]) -> "SkillGraph":
        """Build the graph from skill definitions (file order breaks ties)."""
        return cls({skill.id: skill.prereqs for skill in skills})

    def __contains__(self, skill_id: object) -> bool:
        """Return whether ``skill_id`` is a node of this graph."""
        return skill_id in self.index

    def sort(self, skill_ids: Iterable[str]) -> tuple[str, ...]:
        """Return ``skill_ids`` in topological order, without duplicates."""
        return tuple(sorted(set(skill_ids), key=self.index.__getitem__))

    def prerequisites(self, skill_id: str, transitive: bool = False) -> tuple[str, ...]:
        """Return direct (or all transitive) prerequisites in topological order."""
        return (self._all_prereqs if transitive else self._prereqs)[skill_id]

    def dependents(self, skill_id: str, transitive: bool = False) -> tuple[str, ...]:
        """Return direct (or all transitive) dependents in topological order."""
        return (self._all_dependents if transitive else self._dependents)[skill_id]

    def _closure(
        self, start: str, edges: Mapping[str, Sequence[str]]
    ) -> tuple[str, ...]:
        """Return every node reachable from ``start`` along ``edges``."""
        seen: set[str] = set()
        stack = list(edges[start])
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(edges[node])
        return self.sort(seen)
