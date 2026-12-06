"""Análisis estadístico RQ1, RQ2, RQ3 a partir de data/*.csv.

Salidas en results/: tablas CSV, figuras PNG (300 dpi) y resultados.md

Uso:  python satd/analyze.py
"""
import glob
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from lifelines import KaplanMeierFitter  # noqa: E402
from lifelines.statistics import logrank_test, multivariate_logrank_test  # noqa: E402
from scipy.stats import mannwhitneyu  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)

ORDER = ["commons-lang", "commons-io", "commons-collections", "jfreechart", "ant", "jmeter"]
COLORS = dict(zip(ORDER, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]))
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
# Figuras al ancho de una columna IEEE (3,45 in = 8,8 cm) para que el texto se lea a 7-8 pt
COL_W = 3.45
# Coma decimal en los ejes, como en el texto del artículo
from matplotlib.ticker import FuncFormatter  # noqa: E402
COMA = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight",
})

inst = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(DATA, "*_instances.csv"))))
files = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(DATA, "*_files.csv"))))
inst["project"] = pd.Categorical(inst.project, ORDER, ordered=True)
files["project"] = pd.Categorical(files.project, ORDER, ordered=True)

md = ["# Resultados (generado automáticamente por satd/analyze.py)\n"]


def cliffs_delta(a, b):
    u = mannwhitneyu(a, b, alternative="two-sided").statistic
    return 2 * u / (len(a) * len(b)) - 1


def magnitude(d):
    d = abs(d)
    return ("despreciable" if d < 0.147 else "pequeño" if d < 0.33
            else "mediano" if d < 0.474 else "grande")


def table_md(df, floatfmt="{:.2f}"):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = [floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in r]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- descripción
desc = []
for p in ORDER:
    i, f = inst[inst.project == p], files[files.project == p]
    desc.append(dict(proyecto=p, archivos_java=len(f), kloc=f["loc"].sum() / 1000,
                     commits_java=None, satd_introducida=len(i),
                     satd_viva=int(i.alive.sum()), satd_eliminada=int((i.removal_type == "comment_removed").sum()),
                     eliminada_por_borrado_archivo=int((i.removal_type == "file_deleted").sum())))
desc = pd.DataFrame(desc).drop(columns="commits_java")
desc["satd_viva_por_kloc"] = desc.satd_viva / desc.kloc
desc.to_csv(os.path.join(OUT, "tabla1_descripcion.csv"), index=False)

# ---------------------------------------------------------------- RQ1
md.append("## RQ1 — ¿Cuánta SATD hay y de qué tipo?\n")
md.append("### Tabla 1. Instancias SATD por proyecto\n")
md.append(table_md(desc))
tot = desc.sum(numeric_only=True)
md.append(f"\nTotal: **{int(tot.satd_introducida)}** instancias introducidas en la historia, "
          f"**{int(tot.satd_viva)}** siguen presentes en la versión actual "
          f"({tot.satd_viva / tot.kloc:.2f} por KLOC).\n")

pat = inst.pattern.value_counts()
pat_tab = pd.DataFrame({"patron": pat.index, "n": pat.values, "pct": 100 * pat.values / pat.sum()})
pat_tab.to_csv(os.path.join(OUT, "tabla2_patrones.csv"), index=False)
md.append("\n### Tabla 2. Patrones más frecuentes\n")
md.append(table_md(pat_tab.head(10)))

loc_test = files.groupby("is_test_file").agg(loc=("loc", "sum"), satd=("satd_head", "sum"))
loc_test["por_kloc"] = loc_test.satd / (loc_test["loc"] / 1000)
md.append("\nSATD viva por KLOC: código de producción "
          f"{loc_test.loc[0, 'por_kloc']:.2f} vs código de pruebas {loc_test.loc[1, 'por_kloc']:.2f}.\n")
md.append("\n> Los **tipos** de SATD (diseño, defecto, pruebas, documentación, requisitos) se "
          "obtienen de la clasificación manual de la muestra (`muestra_clasificacion.xlsx`, "
          "ver `satd/kappa.py`). La columna `type_auto` es solo una heurística auxiliar.\n")

fig, axes = plt.subplots(2, 1, figsize=(COL_W, 3.9))
ax = axes[0]
ax.barh(desc.proyecto[::-1], desc.satd_viva_por_kloc[::-1],
        color=[COLORS[p] for p in desc.proyecto[::-1]], height=0.6)
for y, v in enumerate(desc.satd_viva_por_kloc[::-1]):
    ax.text(v, y, f" {v:.2f}".replace(".", ","), va="center", color=INK, fontsize=7)
ax.set_xlim(0, desc.satd_viva_por_kloc.max() * 1.2)
ax.xaxis.set_major_formatter(COMA)
ax.set_xlabel("SATD presente por KLOC")
ax.set_title("(a) Densidad de SATD en la versión actual", loc="left", fontsize=8)
ax.grid(axis="y", visible=False)
ax = axes[1]
top = pat_tab.head(8)[::-1]
ax.barh(top.patron, top.n, color="#2a78d6", height=0.6)
for y, v in enumerate(top.n):
    ax.text(v, y, f" {v}", va="center", color=INK, fontsize=7)
ax.set_xscale("log")
ax.set_xlim(right=top.n.max() * 4)
ax.set_xlabel("Instancias (escala log)")
ax.set_title("(b) Patrones más frecuentes", loc="left", fontsize=8)
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig1_rq1_densidad_patrones.png"))
plt.close(fig)

# ---------------------------------------------------------------- RQ2
md.append("\n## RQ2 — ¿Cuánto tiempo sobrevive la SATD?\n")
end = inst.removal_ts.where(inst.removal_ts.notna() & (inst.removal_ts != ""), inst.end_ts)
inst["dias"] = ((pd.to_numeric(end) - inst.intro_ts) / 86400).clip(lower=0)
inst["evento"] = (inst.removal_type == "comment_removed").astype(int)          # principal
inst["evento_alt"] = inst.removal_type.isin(["comment_removed", "file_deleted"]).astype(int)

surv = []
fig, ax = plt.subplots(figsize=(COL_W, 2.6))
for p in ORDER:
    d = inst[inst.project == p]
    km = KaplanMeierFitter().fit(d.dias / 365.25, d.evento, label=p)
    km.plot_survival_function(ax=ax, ci_show=False, color=COLORS[p], linewidth=2)
    km_alt = KaplanMeierFitter().fit(d.dias / 365.25, d.evento_alt)
    surv.append(dict(proyecto=p, n=len(d), eliminadas_pct=100 * d.evento.mean(),
                     mediana_anios=km.median_survival_time_,
                     sobrevive_1_anio=km.predict(1.0), sobrevive_5_anios=km.predict(5.0),
                     mediana_anios_alt=km_alt.median_survival_time_))
km_all = KaplanMeierFitter().fit(inst.dias / 365.25, inst.evento)
ax.set_xlabel("Años desde la introducción del comentario SATD")
ax.set_ylabel("Probabilidad de seguir presente")
ax.set_ylim(0, 1.02)
ax.yaxis.set_major_formatter(COMA)
ax.set_title("Curvas de supervivencia Kaplan-Meier de la SATD", loc="left", fontsize=8)
ax.legend(fontsize=6.5, ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_rq2_kaplan_meier.png"))
plt.close(fig)

surv = pd.DataFrame(surv)
surv.to_csv(os.path.join(OUT, "tabla3_supervivencia.csv"), index=False)
md.append("### Tabla 3. Supervivencia por proyecto (evento = comentario SATD eliminado)\n")
md.append(table_md(surv))
lr = multivariate_logrank_test(inst.dias, inst.project.astype(str), inst.evento)
md.append(f"\nGlobal: mediana de supervivencia **{km_all.median_survival_time_:.2f} años**; "
          f"probabilidad de seguir presente a 1 año {km_all.predict(1.0):.2f} y a 5 años "
          f"{km_all.predict(5.0):.2f}. Log-rank entre proyectos: χ² = {lr.test_statistic:.1f}, "
          f"p = {lr.p_value:.2g}.\n")
md.append("\n`mediana_anios_alt`: análisis de sensibilidad que también cuenta como "
          "eliminación el borrado del archivo completo. `inf` = la curva no baja del 50%.\n")

# producción vs pruebas
a, b = inst[inst.is_test_file == 0], inst[inst.is_test_file == 1]
lr2 = logrank_test(a.dias, b.dias, a.evento, b.evento)
mp = KaplanMeierFitter().fit(a.dias / 365.25, a.evento).median_survival_time_
mt = KaplanMeierFitter().fit(b.dias / 365.25, b.evento).median_survival_time_
md.append(f"\nProducción vs pruebas: mediana {mp:.2f} vs {mt:.2f} años "
          f"(log-rank p = {lr2.p_value:.2g}).\n")

# ---------------------------------------------------------------- RQ3
md.append("\n## RQ3 — ¿Los archivos con SATD tienen más correcciones de bugs?\n")
f = files[(files.is_test_file == 0) & (files["loc"] > 0) & (files.commits > 0)].copy()
f["con_satd"] = f.satd_head > 0
f["tasa_bugfix"] = f.bugfix_commits / f.commits
f["bugfix_por_kloc"] = f.bugfix_commits / (f["loc"] / 1000)

rows = []
for p in ORDER + ["TODOS"]:
    d = f if p == "TODOS" else f[f.project == p]
    s, n = d[d.con_satd], d[~d.con_satd]
    if len(s) < 5:
        continue
    r = dict(proyecto=p, archivos_con_satd=len(s), archivos_sin_satd=len(n))
    for m in ["bugfix_commits", "tasa_bugfix", "loc"]:
        pv = mannwhitneyu(s[m], n[m], alternative="two-sided").pvalue
        dl = cliffs_delta(s[m], n[m])
        r[f"{m}_mediana_con"] = s[m].median()
        r[f"{m}_mediana_sin"] = n[m].median()
        r[f"{m}_p"] = pv
        r[f"{m}_delta"] = dl
    rows.append(r)
rq3 = pd.DataFrame(rows)
rq3.to_csv(os.path.join(OUT, "tabla4_rq3_defectos.csv"), index=False)

show = rq3[["proyecto", "archivos_con_satd", "archivos_sin_satd",
            "bugfix_commits_mediana_con", "bugfix_commits_mediana_sin",
            "bugfix_commits_p", "bugfix_commits_delta",
            "tasa_bugfix_mediana_con", "tasa_bugfix_mediana_sin",
            "tasa_bugfix_p", "tasa_bugfix_delta"]].copy()
show.columns = ["proyecto", "n con", "n sin", "fixes med. con", "fixes med. sin", "p", "δ Cliff",
                "tasa med. con", "tasa med. sin", "p (tasa)", "δ (tasa)"]
md.append("### Tabla 4. Archivos de producción con vs sin SATD (Mann-Whitney U, δ de Cliff)\n")
md.append(table_md(show, "{:.3g}"))
allr = rq3[rq3.proyecto == "TODOS"].iloc[0]
md.append(f"\nEn conjunto, los archivos con SATD tienen más commits de corrección "
          f"(mediana {allr.bugfix_commits_mediana_con:.0f} vs {allr.bugfix_commits_mediana_sin:.0f}; "
          f"δ = {allr.bugfix_commits_delta:.2f}, efecto {magnitude(allr.bugfix_commits_delta)}), "
          f"pero también son más grandes (LOC δ = {allr.loc_delta:.2f}, {magnitude(allr.loc_delta)}). "
          f"Controlando por actividad (tasa = fixes / commits) el efecto es "
          f"δ = {allr.tasa_bugfix_delta:.2f} ({magnitude(allr.tasa_bugfix_delta)}, "
          f"p = {allr.tasa_bugfix_p:.2g}).\n")

# Control por tamaño: estratos por cuartil de LOC
f["cuartil_loc"] = pd.qcut(f["loc"], 4, labels=["Q1 (pequeños)", "Q2", "Q3", "Q4 (grandes)"])
strat = []
for q, d in f.groupby("cuartil_loc", observed=True):
    s, n = d[d.con_satd], d[~d.con_satd]
    if len(s) < 5:
        continue
    strat.append(dict(cuartil=q, n_con=len(s), n_sin=len(n),
                      fixes_med_con=s.bugfix_commits.median(), fixes_med_sin=n.bugfix_commits.median(),
                      p=mannwhitneyu(s.bugfix_commits, n.bugfix_commits).pvalue,
                      delta=cliffs_delta(s.bugfix_commits, n.bugfix_commits)))
strat = pd.DataFrame(strat)
strat.to_csv(os.path.join(OUT, "tabla5_rq3_por_tamano.csv"), index=False)
md.append("\n### Tabla 5. Mismo análisis dentro de cada cuartil de tamaño (control del tamaño)\n")
md.append(table_md(strat, "{:.3g}"))

fig, axes = plt.subplots(2, 1, figsize=(COL_W, 4.6), sharey=False)
for ax, m, lab in [(axes[0], "bugfix_commits", "Commits de corrección por archivo"),
                   (axes[1], "tasa_bugfix", "Tasa de corrección (fixes / commits)")]:
    pos = np.arange(len(ORDER))
    for k, (grp, col, off) in enumerate([(True, "#eb6834", -0.18), (False, "#2a78d6", 0.18)]):
        data = [f[(f.project == p) & (f.con_satd == grp)][m].values for p in ORDER]
        bp = ax.boxplot(data, positions=pos + off, widths=0.3, patch_artist=True,
                        showfliers=False, medianprops=dict(color=INK, linewidth=1.2))
        for b in bp["boxes"]:
            b.set(facecolor=col, edgecolor=col, alpha=0.85)
        for w in bp["whiskers"] + bp["caps"]:
            w.set(color=INK2, linewidth=0.8)
    ax.set_xticks(pos, [p.replace("commons-", "c-") for p in ORDER], rotation=30, ha="right")
    ax.set_title(lab, loc="left", fontsize=8)
    ax.grid(axis="x", visible=False)
axes[0].set_yscale("symlog", linthresh=1)
axes[0].set_ylim(bottom=0)
axes[1].yaxis.set_major_formatter(COMA)
axes[1].legend([plt.Rectangle((0, 0), 1, 1, color="#eb6834"), plt.Rectangle((0, 0), 1, 1, color="#2a78d6")],
               ["con SATD", "sin SATD"], fontsize=7, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig3_rq3_defectos.png"))
plt.close(fig)

with open(os.path.join(OUT, "resultados.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(md))
print("Listo: results/resultados.md y figuras en results/")
