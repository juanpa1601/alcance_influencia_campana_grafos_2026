from __future__ import annotations

import collections
from typing import Any

import networkx as nx


class GraphAnalyzer:
    """
    Responsabilidad: ejecutar todos los algoritmos de análisis sobre el grafo.
    No sabe nada de visualización ni de la interfaz de usuario.
    """

    def __init__(self, graph: nx.DiGraph) -> None:
        self._graph: nx.DiGraph = graph

    # ------------------------------------------------------------------
    # Caminos mínimos
    # ------------------------------------------------------------------

    def find_shortest_path(
        self,
        source: str,
        target: str,
        cost_attr: str,
    ) -> tuple[list[str] | None, float | None]:
        """Devuelve (path, costo_total) usando Dijkstra, o (None, None) si no hay camino."""
        try:
            path: list[str] = nx.dijkstra_path(
                self._graph, source, target, weight=cost_attr
            )
            length: float = nx.dijkstra_path_length(
                self._graph, source, target, weight=cost_attr
            )
            return path, round(length, 4)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None, None

    def get_path_detail(self, path: list[str]) -> list[dict[str, Any]]:
        """Detalle paso a paso de las aristas que conforman un camino."""
        rows: list[dict[str, Any]] = []
        for i in range(len(path) - 1):
            u: str = path[i]
            v: str = path[i + 1]
            data: dict[str, Any] = self._graph[u][v]
            rows.append(
                {
                    "Origen": f"{u} — {self._graph.nodes[u]['nombre']}",
                    "Destino": f"{v} — {self._graph.nodes[v]['nombre']}",
                    "Tipo arista": data["tipo_arista"],
                    "Peso (%)": data["peso"],
                    "Costo (raw)": data["cost_raw"],
                    "Costo (log)": data["cost_log"],
                }
            )
        return rows

    # ------------------------------------------------------------------
    # Centralidad
    # ------------------------------------------------------------------

    def compute_centrality(self, cost_attr: str) -> dict[str, float]:
        """
        Centralidad de intermediación ponderada.
        Mide con qué frecuencia un nodo aparece en los caminos óptimos de la red.
        """
        return nx.betweenness_centrality(
            self._graph, weight=cost_attr, normalized=True
        )

    # ------------------------------------------------------------------
    # Análisis de la red
    # ------------------------------------------------------------------

    def most_frequent_intermediary(
        self, cost_attr: str
    ) -> tuple[str | None, int]:
        """
        Entre todos los caminos MED→DEP, devuelve el candidato (CAN) que
        aparece más veces como intermediario. Solo cuenta caminos que
        atraviesan al menos un nodo CAN.
        """
        meds: list[str] = self._nodes_by_prefix("MED_")
        deps: list[str] = self._nodes_by_prefix("DEP_")
        counter: collections.Counter[str] = collections.Counter()

        for med in meds:
            for dep in deps:
                path, _ = self.find_shortest_path(med, dep, cost_attr)
                if path is None:
                    continue
                for node in path[1:-1]:
                    if node.startswith("CAN_"):
                        counter[node] += 1

        if not counter:
            return None, 0
        top_node, top_count = counter.most_common(1)[0]
        return top_node, top_count

    def hardest_department_to_reach(
        self, cost_attr: str
    ) -> tuple[str, float, dict[str, float]]:
        """
        Departamento más difícil de alcanzar desde los medios nacionales.
        Se toma el mínimo costo de llegada desde cualquier MED y luego
        se elige el DEP con ese mínimo más alto.
        """
        meds: list[str] = self._nodes_by_prefix("MED_")
        deps: list[str] = self._nodes_by_prefix("DEP_")
        dep_min_cost: dict[str, float] = {}

        for dep in deps:
            costs: list[float] = []
            for med in meds:
                _, cost = self.find_shortest_path(med, dep, cost_attr)
                if cost is not None:
                    costs.append(cost)
            dep_min_cost[dep] = min(costs) if costs else float("inf")

        hardest: str = max(dep_min_cost, key=dep_min_cost.get)  # type: ignore[arg-type]
        return hardest, dep_min_cost[hardest], dep_min_cost

    def resilience_analysis(
        self, cost_attr: str, steps: int = 6
    ) -> list[dict[str, Any]]:
        """
        Elimina progresivamente el nodo con mayor centralidad de intermediación.
        Retorna una lista de dicts con métricas registradas antes de cada eliminación.
        """
        G_sim: nx.DiGraph = self._graph.copy()
        results: list[dict[str, Any]] = []

        for step in range(steps):
            if G_sim.number_of_nodes() == 0:
                break

            centrality: dict[str, float] = nx.betweenness_centrality(
                G_sim, weight=cost_attr, normalized=True
            )
            if not centrality:
                break

            # Solo candidatos y medios son elegibles para eliminación.
            # Departamentos y franjas son receptores, no intermediarios estratégicos.
            eligible: dict[str, float] = {
                node: score
                for node, score in centrality.items()
                if node.startswith("CAN_") or node.startswith("MED_")
            }
            if not eligible:
                break
            most_central: str = max(eligible, key=eligible.get)  # type: ignore[arg-type]

            total_len: float = 0.0
            pair_count: int = 0
            for source_node in G_sim.nodes():
                reachable = nx.single_source_dijkstra_path_length(
                    G_sim, source_node, weight=cost_attr
                )
                for target_node, length in reachable.items():
                    if source_node != target_node:
                        total_len += length
                        pair_count += 1
            avg_len: float = total_len / pair_count if pair_count > 0 else float("inf")

            results.append(
                {
                    "paso": step + 1,
                    "nodo_eliminado": most_central,
                    "nombre": G_sim.nodes[most_central]["nombre"],
                    "tipo": G_sim.nodes[most_central]["tipo"],
                    "centralidad": round(centrality[most_central], 4),
                    "long_promedio_antes": round(avg_len, 4),
                    "nodos_restantes": G_sim.number_of_nodes() - 1,
                }
            )

            G_sim.remove_node(most_central)

        return results

    def reach_tree(
        self, source: str, cost_attr: str
    ) -> tuple[dict[str, float], dict[str, list[str]]]:
        """Caminos mínimos desde un nodo origen hacia todos los nodos alcanzables."""
        try:
            distances, paths = nx.single_source_dijkstra(
                self._graph, source, weight=cost_attr
            )
            return distances, paths
        except nx.NodeNotFound:
            return {}, {}

    # ------------------------------------------------------------------
    # Helper privado
    # ------------------------------------------------------------------

    def _nodes_by_prefix(self, prefix: str) -> list[str]:
        """Devuelve todos los nodos del grafo cuyo ID empieza con el prefijo dado."""
        return [n for n in self._graph.nodes if n.startswith(prefix)]
