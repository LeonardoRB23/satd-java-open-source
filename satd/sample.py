"""Genera la muestra estratificada para la clasificación MANUAL (RQ1, tipos).

Crea dos archivos idénticos, uno por evaluador, para que clasifiquen por
separado (sin ver las respuestas del otro):
  clasificacion/muestra_evaluador_A.xlsx
  clasificacion/muestra_evaluador_B.xlsx

Uso:  python satd/sample.py [tamaño=300]
"""
import glob
import os
import sys

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "clasificacion")
os.makedirs(OUT, exist_ok=True)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
SEED = 42
TIPOS = ["diseno", "defecto", "pruebas", "documentacion", "requisitos", "no_es_satd"]

GUIA = [
    ("diseno", "Problemas de diseño o implementación: hacks, workarounds, código duplicado, "
               "necesidad de refactorizar, soluciones temporales, mala ubicación del código.",
     "// HACK: esto debería estar en otra clase"),
    ("defecto", "El comentario reconoce un bug o un comportamiento incorrecto conocido.",
     "// FIXME: falla si el valor es null"),
    ("pruebas", "Faltan pruebas o las pruebas existentes son insuficientes / deben mejorarse.",
     "// TODO: agregar tests para este caso"),
    ("documentacion", "Falta documentación o la documentación está incompleta.",
     "// TODO: documentar este método"),
    ("requisitos", "Funcionalidad incompleta o no implementada todavía.",
     "// TODO: falta implementar exportar a PDF"),
    ("no_es_satd", "Falso positivo: el comentario contiene la palabra clave pero no reconoce deuda "
                   "(p. ej. 'take care of dependencies', código de ejemplo, texto descriptivo).",
     "// take care of the source directory"),
]


def main():
    # sorted(): el id de cada comentario es su posición, así que el orden debe ser fijo
    d = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(ROOT, "data", "*_instances.csv"))))
    d = d.reset_index(drop=True)
    d["id"] = d.index
    # muestreo estratificado proporcional por proyecto
    frac = N / len(d)
    s = (d.groupby("project", group_keys=False)
           .apply(lambda g: g.sample(max(1, round(len(g) * frac)), random_state=SEED)))
    s = s.sample(frac=1, random_state=SEED)  # mezclar el orden
    out = pd.DataFrame({
        "id": s.id, "proyecto": s.project, "archivo": s.file, "comentario": s.original,
        "enlace": s.url, "tipo": "", "notas": "",
    })
    s[["id", "project", "file", "original", "pattern", "type_auto", "url"]].to_csv(
        os.path.join(OUT, "muestra_ids.csv"), index=False)

    for ev in ["A", "B"]:
        path = os.path.join(OUT, f"muestra_evaluador_{ev}.xlsx")
        with pd.ExcelWriter(path, engine="openpyxl") as w:
            out.to_excel(w, sheet_name="clasificar", index=False)
            pd.DataFrame(GUIA, columns=["tipo", "definicion", "ejemplo"]).to_excel(
                w, sheet_name="guia", index=False)
        wb = load_workbook(path)
        ws = wb["clasificar"]
        dv = DataValidation(type="list", formula1='"' + ",".join(TIPOS) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"F2:F{len(out) + 1}")
        widths = {"A": 7, "B": 18, "C": 45, "D": 80, "E": 18, "F": 16, "G": 30}
        for col, wdt in widths.items():
            ws.column_dimensions[col].width = wdt
        for c in ws[1]:
            c.font = Font(bold=True)
        fill = PatternFill("solid", fgColor="FFF4CC")
        for r in range(2, len(out) + 2):
            ws[f"D{r}"].alignment = Alignment(wrap_text=True, vertical="top")
            ws[f"F{r}"].fill = fill
            ws[f"E{r}"].hyperlink = ws[f"E{r}"].value
            ws[f"E{r}"].value = "ver en GitHub"
        ws.freeze_panes = "A2"
        g = wb["guia"]
        g.column_dimensions["A"].width = 16
        g.column_dimensions["B"].width = 90
        g.column_dimensions["C"].width = 45
        for row in g.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        wb.save(path)
    print(f"Muestra de {len(out)} comentarios -> {OUT}")
    print(out.proyecto.value_counts().to_string())


if __name__ == "__main__":
    main()
