"""Acuerdo entre evaluadores (Kappa de Cohen) y resultados por tipo de SATD.

Paso 1 — cuando A y B terminaron de clasificar:
    python satd/kappa.py
  -> calcula Kappa, matriz de confusión y crea clasificacion/consenso.xlsx con
     los desacuerdos para resolver en equipo (columna tipo_final).

Paso 2 — cuando completaron tipo_final en consenso.xlsx:
    python satd/kappa.py
  -> genera results/tipos.md: distribución de tipos (RQ1), precisión de la
     detección (% no_es_satd), supervivencia por tipo (RQ2) y acuerdo de la
     heurística automática con la clasificación humana.
"""
import glob
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CL = os.path.join(ROOT, "clasificacion")
RES = os.path.join(ROOT, "results")
AUTO_MAP = {"design": "diseno", "defect": "defecto", "test": "pruebas",
            "documentation": "documentacion", "requirement": "requisitos"}


def cohen_kappa(a, b):
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po


def interpret(k):
    # Landis & Koch (1977): <0 pobre, 0-0,20 leve, 0,21-0,40 aceptable,
    # 0,41-0,60 moderado, 0,61-0,80 sustancial, 0,81-1 casi perfecto
    return ("pobre" if k < 0 else "leve" if k <= 0.20 else "aceptable" if k <= 0.40
            else "moderado" if k <= 0.60 else "sustancial" if k <= 0.80 else "casi perfecto")


def main():
    a = pd.read_excel(os.path.join(CL, "muestra_evaluador_A.xlsx"), sheet_name="clasificar")
    b = pd.read_excel(os.path.join(CL, "muestra_evaluador_B.xlsx"), sheet_name="clasificar")
    m = a[["id", "proyecto", "comentario", "tipo"]].merge(
        b[["id", "tipo"]], on="id", suffixes=("_A", "_B"))
    pend = m.tipo_A.isna().sum() + m.tipo_B.isna().sum()
    if pend:
        print(f"Faltan {pend} celdas 'tipo' por completar en los archivos de A y B.")
        return
    m["tipo_A"] = m.tipo_A.str.strip().str.lower()
    m["tipo_B"] = m.tipo_B.str.strip().str.lower()
    k, po = cohen_kappa(m.tipo_A, m.tipo_B)
    conf = pd.crosstab(m.tipo_A, m.tipo_B, rownames=["A"], colnames=["B"])
    os.makedirs(RES, exist_ok=True)
    lines = ["# Clasificación manual de la muestra\n",
             f"Muestra: {len(m)} comentarios. Acuerdo observado: {100 * po:.1f}%. "
             f"**Kappa de Cohen = {k:.3f}** (acuerdo {interpret(k)}, Landis & Koch 1977).\n",
             "## Matriz de confusión (filas A, columnas B)\n", conf.to_markdown(), ""]

    cons_path = os.path.join(CL, "consenso.xlsx")
    if not os.path.exists(cons_path):
        m["tipo_final"] = m.tipo_A.where(m.tipo_A == m.tipo_B, "")
        m.sort_values("tipo_final").to_excel(cons_path, index=False)
        print(f"Kappa = {k:.3f}. Desacuerdos: {(m.tipo_A != m.tipo_B).sum()}. "
              f"Resuélvanlos en {cons_path} (columna tipo_final) y vuelvan a ejecutar.")
        with open(os.path.join(RES, "tipos.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return

    c = pd.read_excel(cons_path)
    if c.tipo_final.isna().any():
        print(f"Faltan {c.tipo_final.isna().sum()} filas sin tipo_final en consenso.xlsx")
        return
    c["tipo_final"] = c.tipo_final.str.strip().str.lower()
    ids = pd.read_csv(os.path.join(CL, "muestra_ids.csv"))
    c = c.merge(ids[["id", "type_auto", "pattern", "url"]], on="id")
    # clave estable de cada comentario: proyecto + commit de introducción + texto
    c["intro_commit"] = c.url.str.extract(r"/blob/([0-9a-f]{40})/", expand=False)

    prec = 100 * (c.tipo_final != "no_es_satd").mean()
    lines.append(f"## Precisión de la detección automática\n\n{prec:.1f}% de los comentarios "
                 f"detectados son SATD real ({(c.tipo_final == 'no_es_satd').sum()} falsos positivos).\n")
    fp = c.groupby("pattern").tipo_final.apply(lambda s: 100 * (s != "no_es_satd").mean())
    lines += ["### Precisión por patrón\n", fp.rename("precision_%").round(1).to_markdown(), ""]

    satd = c[c.tipo_final != "no_es_satd"]
    dist = satd.tipo_final.value_counts()
    tab = pd.DataFrame({"n": dist, "%": (100 * dist / dist.sum()).round(1)})
    lines += ["## RQ1 — Distribución de tipos de SATD\n", tab.to_markdown(), "",
              "### Por proyecto (%)\n",
              (100 * pd.crosstab(satd.proyecto, satd.tipo_final, normalize="index")).round(1).to_markdown(), ""]

    auto = c.type_auto.map(AUTO_MAP)
    hit = (auto == c.tipo_final)[auto.notna()]
    lines.append(f"Heurística automática: clasificó {auto.notna().mean() * 100:.0f}% de la muestra, "
                 f"con {100 * hit.mean():.0f}% de acierto respecto al consenso humano.\n")

    # Supervivencia por tipo (solo muestra)
    try:
        from lifelines import KaplanMeierFitter
        # Se empareja por clave estable (proyecto, commit, texto) y no por posición de fila,
        # para que la muestra siga siendo válida si se vuelve a ejecutar mine.py
        inst = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(ROOT, "data", "*_instances.csv"))))
        key = ["project", "intro_commit", "original"]
        inst = inst.drop_duplicates(key)
        s = satd.merge(inst[key + ["intro_ts", "removal_ts", "removal_type", "end_ts"]],
                       left_on=["proyecto", "intro_commit", "comentario"], right_on=key)
        if len(s) < len(satd):
            lines.append(f"(Aviso: {len(satd) - len(s)} comentarios de la muestra no se encontraron en data/)\n")
        end = s.removal_ts.fillna(s.end_ts)
        s["anios"] = ((end - s.intro_ts) / 86400 / 365.25).clip(lower=0)
        s["evento"] = (s.removal_type == "comment_removed").astype(int)
        rows = []
        for t, g in s.groupby("tipo_final"):
            km = KaplanMeierFitter().fit(g.anios, g.evento)
            rows.append(dict(tipo=t, n=len(g), eliminadas_pct=round(100 * g.evento.mean(), 1),
                             mediana_anios=round(km.median_survival_time_, 2)))
        lines += ["## RQ2 — Supervivencia por tipo (muestra)\n", pd.DataFrame(rows).to_markdown(index=False), ""]
    except Exception as e:  # noqa: BLE001
        lines.append(f"(No se pudo calcular supervivencia por tipo: {e})")

    with open(os.path.join(RES, "tipos.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Listo: results/tipos.md")


if __name__ == "__main__":
    main()
