"""Skill-graph traversal helpers."""

from collections.abc import Mapping, Sequence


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
