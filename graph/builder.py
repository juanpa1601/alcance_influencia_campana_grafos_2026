from __future__ import annotations

import math

import pandas as pd
import networkx as nx


class GraphBuilder:
    """
    Responsabilidad: cargar los CSVs de nodos y aristas y construir el
    grafo dirigido ponderado (nx.DiGraph) con los tres atributos de costo.

    Definición de costo:
        Un alto 'peso' (0-100) indica alta influencia/afinidad, es decir
        un camino de MENOR resistencia. Para que Dijkstra (que minimiza)
        encuentre el camino de mayor influencia acumulada, invertimos:
            cost_raw     = 100 - peso              (principal)
            cost_uniform = 1                       (conteo de saltos)
            cost_log     = ln(101) - ln(1 + peso)  (logarítmico, amortigua extremos)
    """

    def __init__(self, nodes_path: str, edges_path: str) -> None:
        self._nodes_path: str = nodes_path
        self._edges_path: str = edges_path
        self._nodes_df: pd.DataFrame = self._load_nodes()
        self._edges_df: pd.DataFrame = self._load_edges()
        self._graph: nx.DiGraph = self._build()

    # ------------------------------------------------------------------
    # Propiedades públicas (solo lectura)
    # ------------------------------------------------------------------

    @property
    def graph(self) -> nx.DiGraph:
        return self._graph

    @property
    def nodes_df(self) -> pd.DataFrame:
        return self._nodes_df

    @property
    def edges_df(self) -> pd.DataFrame:
        return self._edges_df

    # ------------------------------------------------------------------
    # Métodos privados
    # ------------------------------------------------------------------

    def _load_nodes(self) -> pd.DataFrame:
        return pd.read_csv(self._nodes_path)

    def _load_edges(self) -> pd.DataFrame:
        return pd.read_csv(self._edges_path)

    def _build(self) -> nx.DiGraph:
        G: nx.DiGraph = nx.DiGraph()

        for _, row in self._nodes_df.iterrows():
            G.add_node(
                row["node_id"],
                nombre=row["nombre"],
                tipo=row["tipo"],
                subtipo=row.get("subtipo", ""),
                region=row.get("region", ""),
            )

        for _, row in self._edges_df.iterrows():
            peso: float = float(row["peso"])
            G.add_edge(
                row["origen"],
                row["destino"],
                peso=peso,
                tipo_arista=row["tipo_arista"],
                cost_raw=round(100.0 - peso, 4),
                cost_uniform=1,
                cost_log=round(math.log(101.0) - math.log(1.0 + peso), 4),
            )

        return G
