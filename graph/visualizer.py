from __future__ import annotations

import io
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx

from graph.constants import NODE_COLORS, NODE_LABELS


class GraphVisualizer:
    """
    Responsabilidad: generar todas las imágenes matplotlib del grafo.
    Devuelve siempre un BytesIO listo para ser consumido por Streamlit (st.image).
    No sabe nada de análisis ni de la interfaz de usuario.
    """

    def __init__(
        self,
        graph: nx.DiGraph,
        pos: dict[str, tuple[float, float]],
    ) -> None:
        self._graph: nx.DiGraph = graph
        self._pos: dict[str, tuple[float, float]] = pos

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    @staticmethod
    def compute_layout(
        graph: nx.DiGraph,
    ) -> dict[str, tuple[float, float]]:
        """Calcula y devuelve un layout de spring reproducible."""
        return nx.spring_layout(graph, seed=42, k=2.5)

    # ------------------------------------------------------------------
    # Visualizaciones públicas
    # ------------------------------------------------------------------

    def draw_graph_with_path(
        self,
        path: list[str] | None,
        title: str = "Red de influencia electoral",
    ) -> io.BytesIO:
        """
        Dibuja el grafo completo en gris y resalta el camino indicado en rojo.
        Si path es None o vacío, solo muestra el grafo base.
        """
        fig, ax = plt.subplots(figsize=(14, 9))

        node_color_list: list[str] = [
            NODE_COLORS.get(self._graph.nodes[n]["tipo"], "#95a5a6")
            for n in self._graph.nodes
        ]

        nx.draw_networkx_edges(
            self._graph, self._pos, ax=ax,
            alpha=0.08, edge_color="#7f8c8d",
            arrows=True, arrowsize=6, width=0.5,
        )
        nx.draw_networkx_nodes(
            self._graph, self._pos, ax=ax,
            node_color=node_color_list, node_size=120, alpha=0.5,
        )

        if path and len(path) > 1:
            path_edges: list[tuple[str, str]] = list(zip(path[:-1], path[1:]))
            path_node_colors: list[str] = [
                NODE_COLORS.get(self._graph.nodes[n]["tipo"], "#95a5a6")
                for n in path
            ]
            nx.draw_networkx_nodes(
                self._graph, self._pos, nodelist=path, ax=ax,
                node_color=path_node_colors, node_size=400,
                edgecolors="black", linewidths=1.5,
            )
            nx.draw_networkx_edges(
                self._graph, self._pos, edgelist=path_edges, ax=ax,
                edge_color="#e74c3c", width=3, arrows=True,
                arrowsize=20, alpha=0.9,
            )
            labels: dict[str, str] = {n: self._graph.nodes[n]["nombre"] for n in path}
            nx.draw_networkx_labels(
                self._graph, self._pos, labels=labels, ax=ax,
                font_size=7, font_weight="bold",
            )

        self._add_legend(ax)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.axis("off")
        return self._fig_to_bytes(fig)

    def draw_reach_tree(
        self,
        source: str,
        paths: dict[str, list[str]],
        distances: dict[str, float],
    ) -> io.BytesIO:
        """
        Dibuja el árbol de caminos mínimos desde un nodo origen
        hacia todos los departamentos alcanzables.
        """
        fig, ax = plt.subplots(figsize=(14, 9))

        tree_edges: set[tuple[str, str]] = set()
        for tgt, path in paths.items():
            if tgt.startswith("DEP_") and len(path) > 1:
                for u, v in zip(path[:-1], path[1:]):
                    tree_edges.add((u, v))

        node_color_list: list[str] = [
            NODE_COLORS.get(self._graph.nodes[n]["tipo"], "#95a5a6")
            for n in self._graph.nodes
        ]

        nx.draw_networkx_edges(
            self._graph, self._pos, ax=ax,
            alpha=0.06, edge_color="#7f8c8d",
            arrows=True, arrowsize=6, width=0.5,
        )
        nx.draw_networkx_nodes(
            self._graph, self._pos, ax=ax,
            node_color=node_color_list, node_size=80, alpha=0.45,
        )

        if tree_edges:
            nx.draw_networkx_edges(
                self._graph, self._pos, edgelist=list(tree_edges), ax=ax,
                edge_color="#2980b9", width=2.5, arrows=True,
                arrowsize=16, alpha=0.85,
            )

        dep_nodes: list[str] = [n for n in paths if n.startswith("DEP_")]
        if dep_nodes:
            nx.draw_networkx_nodes(
                self._graph, self._pos, nodelist=dep_nodes, ax=ax,
                node_color="#2ecc71", node_size=250,
                edgecolors="black", linewidths=1.2,
            )
            dep_labels: dict[str, str] = {
                n: self._graph.nodes[n]["nombre"] for n in dep_nodes
            }
            nx.draw_networkx_labels(
                self._graph, self._pos, labels=dep_labels, ax=ax,
                font_size=6, font_weight="bold",
            )

        nx.draw_networkx_nodes(
            self._graph, self._pos, nodelist=[source], ax=ax,
            node_color="#3498db", node_size=500,
            edgecolors="black", linewidths=2,
        )
        nx.draw_networkx_labels(
            self._graph, self._pos,
            labels={source: self._graph.nodes[source]["nombre"]},
            ax=ax, font_size=8, font_weight="bold",
        )

        self._add_legend(ax)
        nombre_origen: str = self._graph.nodes[source]["nombre"]
        ax.set_title(
            f"Árbol de alcance desde {nombre_origen}",
            fontsize=11, fontweight="bold",
        )
        ax.axis("off")
        return self._fig_to_bytes(fig)

    def draw_resilience_chart(
        self, results: list[dict[str, Any]]
    ) -> io.BytesIO | None:
        """
        Gráfico de línea: longitud promedio de camino vs. paso de eliminación.
        Devuelve None si la lista de resultados está vacía.
        """
        if not results:
            return None

        fig, ax = plt.subplots(figsize=(10, 5))
        steps: list[int] = [r["paso"] for r in results]
        avg_lens: list[float] = [r["long_promedio_antes"] for r in results]
        labels: list[str] = [r["nombre"] for r in results]

        ax.plot(steps, avg_lens, marker="o", color="#e74c3c", linewidth=2, markersize=8)
        for x, y, label in zip(steps, avg_lens, labels):
            ax.annotate(
                label, (x, y),
                textcoords="offset points", xytext=(0, 10),
                ha="center", fontsize=8,
            )

        ax.set_xlabel("Paso (nodo eliminado)", fontsize=10)
        ax.set_ylabel("Longitud promedio de camino (antes de eliminar)", fontsize=10)
        ax.set_title(
            "Resiliencia de la red: eliminación progresiva por intermediación",
            fontsize=11, fontweight="bold",
        )
        ax.set_xticks(steps)
        ax.set_xticklabels(
            [f"Paso {s}" for s in steps], rotation=30, ha="right", fontsize=8
        )
        ax.grid(True, alpha=0.3)
        return self._fig_to_bytes(fig)

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------

    def _add_legend(self, ax: plt.Axes) -> None:
        patches: list[mpatches.Patch] = [
            mpatches.Patch(color=color, label=NODE_LABELS.get(tipo, tipo))
            for tipo, color in NODE_COLORS.items()
        ]
        ax.legend(handles=patches, loc="upper left", fontsize=8)

    @staticmethod
    def _fig_to_bytes(fig: plt.Figure) -> io.BytesIO:
        buf: io.BytesIO = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", dpi=120)
        buf.seek(0)
        plt.close(fig)
        return buf
