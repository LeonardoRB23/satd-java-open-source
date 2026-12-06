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
