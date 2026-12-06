# Clasificación manual de la muestra

Muestra: 51 comentarios. Acuerdo observado: 82.4%. **Kappa de Cohen = 0.773** (acuerdo sustancial, Landis & Koch 1977).

## Matriz de confusión (filas A, columnas B)

| A             |   defecto |   diseno |   documentacion |   no_es_satd |   pruebas |   requisitos |
|:--------------|----------:|---------:|----------------:|-------------:|----------:|-------------:|
| defecto       |         6 |        0 |               0 |            1 |         1 |            0 |
| diseno        |         0 |       12 |               0 |            0 |         0 |            4 |
| documentacion |         0 |        0 |               1 |            0 |         0 |            0 |
| no_es_satd    |         0 |        1 |               0 |            7 |         0 |            0 |
| pruebas       |         0 |        1 |               0 |            0 |         4 |            0 |
| requisitos    |         0 |        0 |               0 |            0 |         1 |           12 |

## Precisión de la detección automática

82.4% de los comentarios detectados son SATD real (9 falsos positivos).

### Precisión por patrón

| pattern    |   precision_% |
|:-----------|--------------:|
| fixme      |          83.3 |
| hack       |         100   |
| todo       |          87.1 |
| ugly       |         100   |
| workaround |         100   |
| xxx        |          63.6 |

## RQ1 — Distribución de tipos de SATD

| tipo_final    |   n |    % |
|:--------------|----:|-----:|
| requisitos    |  15 | 35.7 |
| diseno        |  13 | 31   |
| pruebas       |   7 | 16.7 |
| defecto       |   6 | 14.3 |
| documentacion |   1 |  2.4 |

### Por proyecto (%)

| proyecto            |   defecto |   diseno |   documentacion |   pruebas |   requisitos |
|:--------------------|----------:|---------:|----------------:|----------:|-------------:|
| ant                 |       7.1 |     28.6 |               0 |      21.4 |         42.9 |
| commons-collections |      20   |      0   |              20 |      40   |         20   |
| commons-io          |       0   |     50   |               0 |       0   |         50   |
| commons-lang        |       0   |      0   |               0 |      33.3 |         66.7 |
| jfreechart          |      50   |     25   |               0 |       0   |         25   |
| jmeter              |      14.3 |     50   |               0 |       7.1 |         28.6 |

Heurística automática: clasificó 20% de la muestra, con 100% de acierto respecto al consenso humano.

(No se pudo calcular supervivencia por tipo: No module named 'lifelines')