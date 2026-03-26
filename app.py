from __future__ import annotations

import collections
from typing import Any

import networkx as nx
import streamlit as st

from graph import GraphAnalyzer, GraphBuilder, GraphVisualizer
from graph.constants import COST_ATTRS, DATA_DIR


# =============================================================================
# Funciones de caché de Streamlit
# Los decoradores @st.cache_* no se pueden aplicar a métodos de clase, por lo
# que se usan funciones wrapper delgadas aquí. Toda la lógica vive en las clases.
# =============================================================================

@st.cache_resource
def _get_builder() -> GraphBuilder:
    return GraphBuilder(
        nodes_path=f"{DATA_DIR}/electoral_nodos.csv",
        edges_path=f"{DATA_DIR}/electoral_aristas.csv",
    )


@st.cache_data
def _get_layout(_graph: nx.DiGraph) -> dict[str, tuple[float, float]]:
    return GraphVisualizer.compute_layout(_graph)


@st.cache_data
def _compute_centrality(_graph: nx.DiGraph, cost_attr: str) -> dict[str, float]:
    return GraphAnalyzer(_graph).compute_centrality(cost_attr)


# =============================================================================
# UI principal
# =============================================================================

def main() -> None:
    st.set_page_config(
        page_title="Alcance e Influencia en Campaña",
        page_icon="🗺️",
        layout="wide",
    )

    st.title("🗳️ Alcance e Influencia en Campaña Electoral")
    st.caption(
        "Ejercicio 2B — Equipos pares | Matemáticas para la Informática Avanzada  \n"
        "Modelado del sistema de conexiones como un grafo dirigido y ponderado."
    )

    # --- Instancias principales ---
    builder: GraphBuilder = _get_builder()
    G: nx.DiGraph = builder.graph
    analyzer: GraphAnalyzer = GraphAnalyzer(G)
    pos: dict[str, tuple[float, float]] = _get_layout(G)
    viz: GraphVisualizer = GraphVisualizer(G, pos)

    # ------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------
    st.sidebar.header("⚙️ Configuración del análisis")

    def node_label(nid: str) -> str:
        return f"{nid} — {G.nodes[nid]['nombre']}"

    all_nodes: list[str] = sorted(G.nodes)
    med_nodes: list[str] = sorted(n for n in G.nodes if n.startswith("MED_"))

    st.sidebar.subheader("Camino óptimo")
    origin: str = st.sidebar.selectbox(
        "Nodo origen",
        options=all_nodes,
        index=all_nodes.index("MED_04") if "MED_04" in all_nodes else 0,
        format_func=node_label,
    )
    destination: str = st.sidebar.selectbox(
        "Nodo destino",
        options=all_nodes,
        index=all_nodes.index("DEP_07") if "DEP_07" in all_nodes else 1,
        format_func=node_label,
    )
    criterion_label: str = st.sidebar.radio(
        "Criterio de costo de arista",
        options=list(COST_ATTRS.keys()),
    )
    cost_attr: str = COST_ATTRS[criterion_label]

    st.sidebar.markdown("---")
    st.sidebar.subheader("Reto 2 — Árbol de alcance")
    reach_source: str = st.sidebar.selectbox(
        "Medio de origen",
        options=med_nodes,
        format_func=node_label,
    )

    st.sidebar.subheader("Reto 3 — Resiliencia")
    resilience_steps: int = st.sidebar.slider("Pasos de eliminación", 3, 8, 5)

    # ------------------------------------------------------------------
    # Tabs
    # ------------------------------------------------------------------
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📍 Camino óptimo",
        "⚖️ Reto 1: Comparación de criterios",
        "🌳 Reto 2: Árbol de alcance",
        "🔥 Reto 3: Resiliencia",
        "❓ Análisis de preguntas",
    ])

    # =========================================================================
    # TAB 1 — CAMINO ÓPTIMO
    # =========================================================================
    with tab1:
        st.subheader(f"Camino óptimo: {node_label(origin)} → {node_label(destination)}")
        st.caption(f"Criterio de costo: **{criterion_label}**")

        path, total_cost = analyzer.find_shortest_path(origin, destination, cost_attr)

        if path is None:
            st.warning(
                f"No existe camino desde **{node_label(origin)}** hasta "
                f"**{node_label(destination)}**. Prueba otro par origen-destino."
            )
        else:
            col1, col2, col3 = st.columns(3)
            col1.metric("Costo total del camino", f"{total_cost:.4f}")
            col2.metric("Número de saltos", len(path) - 1)
            col3.metric("Intermediarios", len(path) - 2)

            if len(path) == 2:
                st.info("Camino directo — sin nodos intermediarios.")
            else:
                intermediaries: list[str] = path[1:-1]
                st.markdown(
                    f"**Ruta:** {' → '.join(G.nodes[n]['nombre'] for n in path)}"
                )
                centrality: dict[str, float] = _compute_centrality(G, cost_attr)
                inter_data: list[dict[str, Any]] = [
                    {
                        "Nodo": n,
                        "Nombre": G.nodes[n]["nombre"],
                        "Tipo": G.nodes[n]["tipo"],
                        "Centralidad de intermediación": round(centrality.get(n, 0), 4),
                    }
                    for n in intermediaries
                ]
                st.markdown("**Intermediarios y su relevancia en la red:**")
                st.dataframe(inter_data, use_container_width=True)

            detail: list[dict[str, Any]] = analyzer.get_path_detail(path)
            if detail:
                st.markdown("**Detalle de las aristas del camino:**")
                st.dataframe(detail, use_container_width=True)

        st.markdown("**Visualización del grafo (camino resaltado en rojo):**")
        st.image(
            viz.draw_graph_with_path(
                path=path,
                title=f"Camino: {G.nodes[origin]['nombre']} → {G.nodes[destination]['nombre']}",
            ),
            use_container_width=True,
        )

    # =========================================================================
    # TAB 2 — RETO 1: COMPARACIÓN DE CRITERIOS
    # =========================================================================
    with tab2:
        st.subheader("Reto 1: Comparación de criterios de costo")
        st.markdown(
            f"Mismo par origen-destino: **{node_label(origin)}** → **{node_label(destination)}**  \n"
            "Los tres criterios calculan el 'costo' de traversal de forma diferente. "
            "Si los caminos difieren, refleja que la definición de 'eficiencia' importa."
        )

        cols = st.columns(3)
        for col, (label, attr) in zip(cols, COST_ATTRS.items()):
            with col:
                p, c = analyzer.find_shortest_path(origin, destination, attr)
                st.markdown(f"**{label}**")
                if p is None:
                    st.warning("Sin camino")
                else:
                    st.metric("Costo total", f"{c:.4f}")
                    st.metric("Saltos", len(p) - 1)
                    st.caption(f"Ruta: {' → '.join(G.nodes[n]['nombre'] for n in p)}")
                    st.image(
                        viz.draw_graph_with_path(
                            path=p, title=label.split("(")[0].strip()
                        ),
                        use_container_width=True,
                    )

    # =========================================================================
    # TAB 3 — RETO 2: ÁRBOL DE ALCANCE
    # =========================================================================
    with tab3:
        st.subheader("Reto 2: Árbol de rutas más cortas desde un medio")
        st.markdown(
            f"Origen: **{node_label(reach_source)}** | Criterio: **{criterion_label}**  \n"
            "Árbol de caminos mínimos hacia todos los departamentos alcanzables."
        )

        distances, paths = analyzer.reach_tree(reach_source, cost_attr)
        dep_distances: dict[str, float] = {
            n: distances[n] for n in distances if n.startswith("DEP_")
        }

        if not dep_distances:
            st.warning("No se encontraron departamentos alcanzables desde este medio.")
        else:
            table_data: list[dict[str, Any]] = sorted(
                [
                    {
                        "Departamento": n,
                        "Nombre": G.nodes[n]["nombre"],
                        "Costo mínimo": round(dep_distances[n], 4),
                        "Saltos": len(paths[n]) - 1,
                        "Ruta": " → ".join(G.nodes[x]["nombre"] for x in paths[n]),
                    }
                    for n in dep_distances
                ],
                key=lambda r: r["Costo mínimo"],
            )
            st.markdown("**Departamentos ordenados de más a menos accesibles:**")
            st.dataframe(table_data, use_container_width=True)

            col1, col2 = st.columns(2)
            col1.success(
                f"✅ Más accesible: **{table_data[0]['Nombre']}** "
                f"(costo {table_data[0]['Costo mínimo']})"
            )
            col2.error(
                f"❌ Menos accesible: **{table_data[-1]['Nombre']}** "
                f"(costo {table_data[-1]['Costo mínimo']})"
            )

            can_counter: collections.Counter[str] = collections.Counter()
            for n, path_list in paths.items():
                if n.startswith("DEP_"):
                    for node in path_list[1:-1]:
                        if node.startswith("CAN_"):
                            can_counter[node] += 1
            if can_counter:
                st.markdown("**Candidatos que actúan como amplificadores en este árbol:**")
                st.dataframe(
                    [
                        {
                            "Candidato": k,
                            "Nombre": G.nodes[k]["nombre"],
                            "Rutas en las que aparece": v,
                        }
                        for k, v in can_counter.most_common()
                    ],
                    use_container_width=True,
                )

        st.image(
            viz.draw_reach_tree(reach_source, paths, distances),
            use_container_width=True,
        )

    # =========================================================================
    # TAB 4 — RETO 3: RESILIENCIA
    # =========================================================================
    with tab4:
        st.subheader("Reto 3: Análisis de resiliencia")
        st.markdown(
            "Simulación de eliminación progresiva de los nodos con mayor "
            "centralidad de intermediación."
        )

        with st.spinner("Calculando análisis de resiliencia..."):
            results: list[dict[str, Any]] = analyzer.resilience_analysis(
                cost_attr, steps=resilience_steps
            )

        if results:
            st.dataframe(
                [
                    {
                        "Paso": r["paso"],
                        "Nodo eliminado": r["nodo_eliminado"],
                        "Nombre": r["nombre"],
                        "Tipo": r["tipo"],
                        "Centralidad": r["centralidad"],
                        "Long. prom. antes": r["long_promedio_antes"],
                        "Nodos restantes": r["nodos_restantes"],
                    }
                    for r in results
                ],
                use_container_width=True,
            )
            chart = viz.draw_resilience_chart(results)
            if chart:
                st.image(chart, use_container_width=True)

            first_can = next((r for r in results if r["tipo"] == "candidato"), None)
            if first_can:
                st.info(
                    f"El candidato más crítico para la conectividad es "
                    f"**{first_can['nombre']}** (eliminado en el paso {first_can['paso']})."
                )

    # =========================================================================
    # TAB 5 — ANÁLISIS DE PREGUNTAS
    # =========================================================================
    with tab5:
        st.subheader("Respuesta a las preguntas del ejercicio")
        st.caption(f"Criterio activo: **{criterion_label}**")

        with st.expander("1. ¿Cuál es la ruta de menor resistencia desde un medio hasta un departamento?"):
            st.markdown(
                f"**Origen:** {node_label(origin)}  \n"
                f"**Destino:** {node_label(destination)}"
            )
            p1, c1 = analyzer.find_shortest_path(origin, destination, cost_attr)
            if p1:
                st.success(f"Ruta: {' → '.join(G.nodes[n]['nombre'] for n in p1)}")
                st.metric("Costo total", f"{c1:.4f}")
            else:
                st.warning("No hay camino para el par seleccionado.")

        with st.expander("2. ¿Qué candidato aparece con más frecuencia como intermediario en los caminos óptimos?"):
            with st.spinner("Calculando..."):
                top_can, count = analyzer.most_frequent_intermediary(cost_attr)
            if top_can:
                st.success(
                    f"**{G.nodes[top_can]['nombre']}** ({top_can}) aparece como "
                    f"intermediario en **{count}** caminos óptimos MED→DEP."
                )
                centrality2: dict[str, float] = _compute_centrality(G, cost_attr)
                st.metric(
                    "Centralidad de intermediación",
                    f"{centrality2.get(top_can, 0):.4f}",
                )
            else:
                st.warning("No se encontraron intermediarios CAN en los caminos MED→DEP.")

        with st.expander("3. ¿Qué departamento es el más difícil de alcanzar desde los medios nacionales?"):
            with st.spinner("Calculando..."):
                hardest, h_cost, all_costs = analyzer.hardest_department_to_reach(cost_attr)
            st.error(
                f"El departamento más difícil de alcanzar es "
                f"**{G.nodes[hardest]['nombre']}** ({hardest}) "
                f"con costo mínimo = **{h_cost:.4f}**."
            )
            sorted_deps: list[tuple[str, float]] = sorted(
                all_costs.items(), key=lambda x: -x[1]
            )[:5]
            st.markdown("**Los 5 departamentos más difíciles de alcanzar:**")
            st.dataframe(
                [
                    {"Departamento": G.nodes[d]["nombre"], "Costo mínimo": round(c, 4)}
                    for d, c in sorted_deps
                ],
                use_container_width=True,
            )

        with st.expander("4. ¿Cambia el camino óptimo si se modifica el criterio de costo?"):
            routes: list[tuple[str, str, float | str]] = [
                (
                    label,
                    " → ".join(G.nodes[n]["nombre"] for n in p) if p else "Sin camino",
                    round(c, 4) if c else "—",
                )
                for label, attr in COST_ATTRS.items()
                for p, c in [analyzer.find_shortest_path(origin, destination, attr)]
            ]
            st.dataframe(
                [{"Criterio": r[0], "Ruta": r[1], "Costo": r[2]} for r in routes],
                use_container_width=True,
            )
            unique_routes: set[str] = {r[1] for r in routes}
            if len(unique_routes) == 1:
                st.success("Los tres criterios producen el mismo camino óptimo.")
            else:
                st.warning(
                    f"Los criterios producen **{len(unique_routes)} rutas distintas**. "
                    "La definición de 'eficiencia' sí cambia el resultado."
                )

        with st.expander("5. ¿Qué tan resiliente es la red si se elimina el candidato con mayor intermediación?"):
            centrality5: dict[str, float] = _compute_centrality(G, cost_attr)
            can_centrality: dict[str, float] = {
                n: v for n, v in centrality5.items() if n.startswith("CAN_")
            }
            if can_centrality:
                top: str = max(can_centrality, key=can_centrality.get)  # type: ignore[arg-type]
                st.markdown(
                    f"Candidato con mayor centralidad: **{G.nodes[top]['nombre']}** "
                    f"({top}) — centralidad = **{can_centrality[top]:.4f}**."
                )
                G_test: nx.DiGraph = G.copy()
                G_test.remove_node(top)

                meds: list[str] = [n for n in G.nodes if n.startswith("MED_")]
                deps_nodes: list[str] = [n for n in G.nodes if n.startswith("DEP_")]
                before: int = sum(
                    1 for m in meds for d in deps_nodes if nx.has_path(G, m, d)
                )
                after: int = sum(
                    1 for m in meds for d in deps_nodes
                    if m in G_test and d in G_test and nx.has_path(G_test, m, d)
                )

                col1, col2 = st.columns(2)
                col1.metric("Pares MED→DEP conectados antes", before)
                col2.metric("Pares MED→DEP conectados después", after, delta=after - before)

                if after < before:
                    st.error(
                        f"Eliminar a **{G.nodes[top]['nombre']}** desconecta "
                        f"**{before - after}** pares medio-departamento."
                    )
                else:
                    st.success(
                        f"Eliminar a **{G.nodes[top]['nombre']}** no desconecta ningún par. "
                        "La red es robusta ante esta eliminación."
                    )

    # --- Justificación formal ---
    with st.expander("📖 Justificación formal del modelo de grafo"):
        st.markdown("""
**Nodos:** Representan actores del ecosistema electoral:
- **Medios (MED):** Fuentes de emisión de mensajes de campaña.
- **Candidatos (CAN):** Intermediarios que amplifican o filtran el mensaje.
- **Departamentos (DEP):** Territorios con franjas de votantes como destino.
- **Franjas demográficas (FRA):** Segmentos de votantes con afinidades específicas.

**Aristas:** Representan canales de influencia dirigida:
- `MED→CAN` (*cobertura_medio_candidato*): % de cobertura favorable.
- `CAN→DEP` (*voto_candidato_departamento*): % de votos en el departamento.
- `FRA→CAN` (*afinidad_franja_candidato*): % de afinidad demográfica.
- `MED→DEP` (*alcance_medio_departamento*): % de alcance directo.

**Definición de costo:**
```
cost_raw     = 100 - peso          ← menor resistencia (principal)
cost_uniform = 1                   ← conteo de saltos
cost_log     = ln(101) - ln(1+peso) ← amortiguado logarítmicamente
```
Dijkstra es aplicable porque todos los costos son **no-negativos** (peso ∈ [0, 100]).
        """)


if __name__ == "__main__":
    main()
