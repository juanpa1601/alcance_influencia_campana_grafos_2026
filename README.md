# Alcance e Influencia en Campaña Electoral

App en Streamlit que modela una campaña electoral como un grafo dirigido y ponderado (candidatos, departamentos, medios y franjas demográficas) y analiza caminos óptimos, centralidad y resiliencia.

## Tecnologías

- Python 3.10 o superior
- NetworkX
- pandas
- Matplotlib
- Streamlit

## Qué hace

El grafo se construye a partir de dos CSV: `electoral_nodos.csv` (60 nodos) y `electoral_aristas.csv` (404 aristas). La app tiene cinco pestañas:

1. **Camino óptimo:** ruta más corta (Dijkstra) entre dos nodos elegidos, con el detalle de cada tramo.
2. **Comparación de criterios:** el mismo análisis con tres funciones de costo (`100 - peso`, saltos uniformes y logarítmica).
3. **Árbol de alcance:** árbol de rutas más cortas desde un medio de comunicación.
4. **Resiliencia:** elimina iterativamente los nodos con mayor centralidad de intermediación y mide cuánto se reduce el alcance.
5. **Análisis de preguntas:** respuestas calculadas a las preguntas del ejercicio, como el candidato que más aparece como intermediario o el departamento más difícil de alcanzar.

## Estructura

```
app.py              Interfaz de Streamlit
graph/builder.py    Carga de CSV y construcción del DiGraph
graph/analyzer.py   Dijkstra, centralidad, árbol de alcance y resiliencia
graph/visualizer.py Gráficos con Matplotlib
graph/constants.py  Criterios de costo, colores y etiquetas
```

## Cómo ejecutarlo

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Contexto

Ejercicio académico en equipo de la materia Matemáticas para la Informática Avanzada. Los datos del grafo se armaron para el ejercicio y varios valores son estimaciones, así que no deben leerse como un análisis electoral real.
