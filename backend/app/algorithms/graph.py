"""Small pure graph utilities shared by legacy and Day 9 curriculum code."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping, Sequence


def bfs(graph: dict[str, list[str]], start: str) -> list[str]:
    seen = {start}
    q = deque([start])
    out = []
    while q:
        n = q.popleft()
        out.append(n)
        for nxt in graph.get(n, []):
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
    return out


def top_kahn_order(
    nodes: Sequence[str],
    edges: Iterable[tuple[str, str]],
    *,
    priority: Mapping[str, int] | None = None,
) -> list[str]:
    """Return a deterministic topological order or raise ValueError on a cycle.

    ``edges`` are ``(prerequisite, dependent)`` pairs. Ties between zero-
    indegree nodes are broken by ``priority`` (lower first) and then node id.
    """
    node_list = list(nodes)
    if len(set(node_list)) != len(node_list):
        raise ValueError("Node list contains duplicates.")
    known = set(node_list)
    adjacency: dict[str, list[str]] = {node: [] for node in node_list}
    indegree: dict[str, int] = {node: 0 for node in node_list}
    for source, target in edges:
        if source not in known or target not in known:
            raise ValueError(f"Edge references unknown node: {source!r} -> {target!r}.")
        if source == target:
            raise ValueError(f"Self-edge is not allowed: {source!r} -> {target!r}.")
        adjacency[source].append(target)
        indegree[target] += 1

    def sort_key(node: str) -> tuple[int, str]:
        return (priority.get(node, 0) if priority else 0, node)

    ready = sorted((node for node in node_list if indegree[node] == 0), key=sort_key)
    ordered: list[str] = []
    while ready:
        node = ready.pop(0)
        ordered.append(node)
        for neighbour in adjacency[node]:
            indegree[neighbour] -= 1
            if indegree[neighbour] == 0:
                ready.append(neighbour)
        ready.sort(key=sort_key)

    if len(ordered) != len(node_list):
        remaining = [node for node in node_list if node not in set(ordered)]
        cycle = find_cycle(node_list, edges)
        detail = " -> ".join(cycle) if cycle else ", ".join(remaining)
        raise ValueError(f"Directed cycle detected in prerequisite graph: {detail}.")
    return ordered


def find_cycle(
    nodes: Sequence[str],
    edges: Iterable[tuple[str, str]],
) -> list[str] | None:
    """Return one directed cycle path (closing node repeated) or ``None``."""
    node_list = list(nodes)
    known = set(node_list)
    adjacency: dict[str, list[str]] = {node: [] for node in node_list}
    for source, target in edges:
        if source in known and target in known:
            adjacency[source].append(target)

    white, gray, black = 0, 1, 2
    color: dict[str, int] = {node: white for node in node_list}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        color[node] = gray
        stack.append(node)
        for neighbour in adjacency[node]:
            if color[neighbour] == gray:
                return stack[stack.index(neighbour):] + [neighbour]
            if color[neighbour] == white:
                cycle = visit(neighbour)
                if cycle is not None:
                    return cycle
        stack.pop()
        color[node] = black
        return None

    for node in node_list:
        if color[node] == white:
            cycle = visit(node)
            if cycle is not None:
                return cycle
    return None
