# Deuda Técnica Autoadmitida (SATD) en proyectos Java open source

Estudio empírico sobre 6 proyectos Java para el artículo del curso de Calidad de Software.

- **RQ1:** ¿Cuánta SATD hay y de qué tipos es?
- **RQ2:** ¿Cuánto tiempo sobrevive la SATD antes de eliminarse?
- **RQ3:** ¿Los archivos con SATD tienen más correcciones de bugs?

## Estructura

| Carpeta / archivo | Contenido |
|---|---|
| `repos/` | Los 6 repositorios clonados con historial completo |
| `satd/common.py` | Patrones SATD, extracción de comentarios, filtros de ruido, detección de commits de bugfix |
| `satd/mine.py` | Recorre el historial git y registra cuándo aparece y desaparece cada comentario SATD |
| `satd/analyze.py` | Estadística y figuras de RQ1, RQ2 y RQ3 |
| `satd/sample.py` | Genera la muestra estratificada (299 comentarios) para la clasificación manual |
| `satd/kappa.py` | Kappa de Cohen, consenso y resultados por tipo |
| `data/` | CSV crudos: `<proyecto>_instances.csv` (una fila por instancia SATD) y `<proyecto>_files.csv` (una fila por archivo) |
| `results/` | `resultados.md`, tablas CSV y figuras PNG a 300 dpi |
| `clasificacion/` | Excel para los evaluadores A y B |

## Cómo reproducir

En Windows (PowerShell), desde `04_Codigo/`:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$repos = @{ "commons-lang"="apache/commons-lang"; "commons-io"="apache/commons-io";
            "commons-collections"="apache/commons-collections"; "jfreechart"="jfree/jfreechart";
            "ant"="apache/ant"; "jmeter"="apache/jmeter" }
foreach ($p in $repos.Keys) {
  git clone "https://github.com/$($repos[$p]).git" "repos/$p"
  .venv\Scripts\python satd\mine.py "repos/$p" $p
}
.venv\Scripts\python satd\analyze.py
.venv\Scripts\python satd\sample.py
```

Para reproducir exactamente las cifras del artículo, cada repositorio debe estar en el
commit analizado (el de la fecha `end_ts` de `data/<proyecto>_instances.csv`):
`git -C repos/<p> checkout <sha>`.

## Simulación de práctica (`simulacion/`)

`simulacion/` contiene una clasificación **simulada** de los evaluadores A y B, hecha
solo para ensayar el flujo (Kappa, consenso, `tipos.md`). **No es la clasificación oficial.**
Para la entrega real, vuelvan a generar los Excel en blanco con `satd/sample.py` (misma
semilla, mismos 299 comentarios) y clasifiquen ustedes.

## Lo que falta: clasificación manual (la hace el equipo)

Los tipos de SATD (RQ1) **no se pueden inventar ni dejar a un script**: los clasifican dos personas por separado.

1. La persona A abre `clasificacion/muestra_evaluador_A.xlsx` y la B abre `muestra_evaluador_B.xlsx`. **No se comparan las respuestas.**
2. Cada uno lee la hoja `guia` y completa la columna `tipo` (lista desplegable) en las 299 filas. El enlace "ver en GitHub" muestra el código alrededor del comentario.
3. Ejecutar `.venv/Scripts/python satd/kappa.py`. Calcula el Kappa y crea `clasificacion/consenso.xlsx`.
4. Resolver en equipo los desacuerdos en `consenso.xlsx` (columna `tipo_final`).
5. Volver a ejecutar `kappa.py`. Genera `results/tipos.md` con la distribución de tipos, la precisión de la detección y la supervivencia por tipo.

## Decisiones de método (para la sección Metodología)

- **Detección:** comentarios Java que contienen las etiquetas TODO/FIXME/XXX o alguno de los patrones de Potdar & Shihab (2014). La lista de `common.py` es una reconstrucción y **hay que verificarla contra la tabla del artículo original** antes de citarla como idéntica.
- **Filtros de ruido:** se excluyen los comentarios autogenerados por el IDE ("Auto-generated method stub"), las cabeceras de licencia, las plantillas `!ToDo (Method description)` y las líneas de etiquetas Javadoc (`@throws ... if there is a problem`). Este último filtro eliminó 454 falsos positivos del patrón "there is a problem".
- **Historial:** solo la rama principal (`git log --first-parent`), con detección de renombres (`-M`). Si un comentario se mueve de archivo dentro del mismo commit, se considera la misma instancia.
- **Eliminación:** el evento principal es "se borró el comentario". El borrado del archivo completo se trata como dato censurado y se reporta aparte como análisis de sensibilidad (`mediana_anios_alt`).
- **Validación interna:** el número de instancias "vivas" según el seguimiento coincide con un escaneo independiente de la versión actual en 5 de 6 proyectos, y difiere en 2 de 293 en ant.
- **Bugfix:** commits cuyo título contiene fix/bug/defect/fault/NPE/crash/regression/broken, excluyendo typo/javadoc/checkstyle/warnings/formatting.
- **Estadística:** Kaplan-Meier y log-rank (RQ2). Mann-Whitney U y δ de Cliff, con umbrales de Romano et al. (2006) (RQ3). Control del tamaño con estratos por cuartil de LOC.

## Amenazas a la validez (para el artículo)

- **Construcción:** la detección por palabras clave no encuentra la SATD escrita sin esas palabras y tiene falsos positivos. La precisión se mide con la muestra manual.
- **Construcción:** identificar bugfixes por el mensaje del commit es aproximado. Lo ideal sería enlazar con el gestor de incidencias (Jira).
- **Construcción:** si un comentario se edita (por ejemplo "TODO x" pasa a "TODO x y"), cuenta como una eliminación más una nueva introducción.
- **Interna:** la SATD que llegó con importaciones iniciales desde CVS o SVN tiene la fecha de la importación, no la real. Afecta al 6,7% de las instancias.
- **Interna:** en RQ3 la relación es correlacional, no causal. Los archivos con SATD son más grandes y más activos (por eso se incluyen la tasa y los cuartiles de tamaño).
- **Externa:** 6 proyectos Java, 5 de ellos de la Apache Software Foundation. Los resultados no se pueden generalizar a otros lenguajes ni a software privado.
