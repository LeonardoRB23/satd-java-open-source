# Resultados (generado automáticamente por satd/analyze.py)

## RQ1 — ¿Cuánta SATD hay y de qué tipo?

### Tabla 1. Instancias SATD por proyecto

| proyecto | archivos_java | kloc | satd_introducida | satd_viva | satd_eliminada | eliminada_por_borrado_archivo | satd_viva_por_kloc |
|---|---|---|---|---|---|---|---|
| commons-lang | 638 | 193.48 | 360 | 98 | 218 | 44 | 0.51 |
| commons-io | 583 | 117.89 | 205 | 77 | 117 | 11 | 0.65 |
| commons-collections | 678 | 129.51 | 449 | 27 | 238 | 184 | 0.21 |
| jfreechart | 1027 | 257.65 | 276 | 103 | 140 | 33 | 0.40 |
| ant | 1338 | 258.88 | 1332 | 293 | 485 | 554 | 1.13 |
| jmeter | 1417 | 222.23 | 1186 | 299 | 791 | 96 | 1.35 |


Total: **3808** instancias introducidas en la historia, **897** siguen presentes en la versión actual (0.76 por KLOC).


### Tabla 2. Patrones más frecuentes

| patron | n | pct |
|---|---|---|
| todo | 2507 | 65.84 |
| xxx | 642 | 16.86 |
| fixme | 259 | 6.80 |
| hack | 145 | 3.81 |
| workaround | 64 | 1.68 |
| take care | 49 | 1.29 |
| bail out | 34 | 0.89 |
| there is a problem | 21 | 0.55 |
| ugly | 18 | 0.47 |
| hacky | 15 | 0.39 |


SATD viva por KLOC: código de producción 0.75 vs código de pruebas 0.77.


> Los **tipos** de SATD (diseño, defecto, pruebas, documentación, requisitos) se obtienen de la clasificación manual de la muestra (`muestra_clasificacion.xlsx`, ver `satd/kappa.py`). La columna `type_auto` es solo una heurística auxiliar.


## RQ2 — ¿Cuánto tiempo sobrevive la SATD?

### Tabla 3. Supervivencia por proyecto (evento = comentario SATD eliminado)

| proyecto | n | eliminadas_pct | mediana_anios | sobrevive_1_anio | sobrevive_5_anios | mediana_anios_alt |
|---|---|---|---|---|---|---|
| commons-lang | 360 | 60.56 | 2.26 | 0.60 | 0.44 | 1.61 |
| commons-io | 205 | 57.07 | 2.75 | 0.59 | 0.44 | 1.82 |
| commons-collections | 449 | 53.01 | 1.25 | 0.62 | 0.24 | 0.60 |
| jfreechart | 276 | 50.72 | 12.52 | 0.80 | 0.74 | 9.71 |
| ant | 1332 | 36.41 | 11.39 | 0.73 | 0.56 | 0.59 |
| jmeter | 1186 | 66.69 | 3.58 | 0.70 | 0.44 | 2.92 |


Global: mediana de supervivencia **4.19 años**; probabilidad de seguir presente a 1 año 0.69 y a 5 años 0.48. Log-rank entre proyectos: χ² = 159.5, p = 1.3e-32.


`mediana_anios_alt`: análisis de sensibilidad que también cuenta como eliminación el borrado del archivo completo. `inf` = la curva no baja del 50%.


Producción vs pruebas: mediana 3.83 vs 8.57 años (log-rank p = 1.2e-07).


## RQ3 — ¿Los archivos con SATD tienen más correcciones de bugs?

### Tabla 4. Archivos de producción con vs sin SATD (Mann-Whitney U, δ de Cliff)

| proyecto | n con | n sin | fixes med. con | fixes med. sin | p | δ Cliff | tasa med. con | tasa med. sin | p (tasa) | δ (tasa) |
|---|---|---|---|---|---|---|---|---|---|---|
| commons-lang | 24 | 240 | 4 | 0 | 1.23e-05 | 0.505 | 0.0374 | 0 | 0.00814 | 0.308 |
| commons-io | 20 | 257 | 2 | 1 | 0.00603 | 0.348 | 0.0523 | 0.0286 | 0.219 | 0.157 |
| commons-collections | 6 | 361 | 4 | 2 | 0.0876 | 0.401 | 0.081 | 0.0588 | 0.363 | 0.216 |
| jfreechart | 58 | 608 | 0 | 0 | 1e-06 | 0.207 | 0 | 0 | 1.82e-06 | 0.202 |
| ant | 91 | 844 | 3 | 1 | 1.03e-13 | 0.448 | 0.0625 | 0.0286 | 7.96e-07 | 0.3 |
| jmeter | 157 | 1007 | 7 | 2 | 1.03e-29 | 0.556 | 0.195 | 0.167 | 0.0028 | 0.148 |
| TODOS | 356 | 3317 | 3 | 1 | 1.7e-41 | 0.417 | 0.0825 | 0.0426 | 2.11e-16 | 0.255 |


En conjunto, los archivos con SATD tienen más commits de corrección (mediana 3 vs 1; δ = 0.42, efecto mediano), pero también son más grandes (LOC δ = 0.57, grande). Controlando por actividad (tasa = fixes / commits) el efecto es δ = 0.25 (pequeño, p = 2.1e-16).


### Tabla 5. Mismo análisis dentro de cada cuartil de tamaño (control del tamaño)

| cuartil | n_con | n_sin | fixes_med_con | fixes_med_sin | p | delta |
|---|---|---|---|---|---|---|
| Q1 (pequeños) | 11 | 928 | 0 | 0 | 0.262 | -0.17 |
| Q2 | 46 | 852 | 2 | 1 | 0.000656 | 0.286 |
| Q3 | 79 | 839 | 2 | 1 | 0.000185 | 0.246 |
| Q4 (grandes) | 220 | 698 | 6 | 2 | 4.67e-13 | 0.319 |
