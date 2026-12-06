"""Utilidades compartidas: patrones SATD, extracción de comentarios y clasificación.

Detección basada en los patrones textuales de Potdar & Shihab (2014) más las
etiquetas de tarea TODO / FIXME / XXX que usan estudios posteriores
(p. ej. Bavota & Russo, 2016). Verificar la lista contra la Tabla del artículo
original antes de reportarla como idéntica.
"""
import re

PROJECTS = {
    # nombre carpeta : repositorio GitHub
    "commons-lang": "apache/commons-lang",
    "commons-io": "apache/commons-io",
    "commons-collections": "apache/commons-collections",
    "jfreechart": "jfree/jfreechart",
    "ant": "apache/ant",
    "jmeter": "apache/jmeter",
}

# Etiquetas de tarea
TASK_TAGS = ["todo", "fixme", "xxx"]

# Patrones de Potdar & Shihab (2014) (reconstrucción; revisar contra el paper)
POTDAR_PATTERNS = [
    "hack", "retarded", "at a loss", "stupid", "remove this code", "ugly",
    "take care", "something's gone wrong", "nuke", "is problematic",
    "may cause problem", "hacky", "unknown why we ever experience this",
    "treat this as a soft error", "silly", "workaround for bug", "kludge",
    "this isn't quite right", "trial and error", "give up", "this is wrong",
    "hang our heads in shame", "temporary solution", "causes issue",
    "something bad is going on", "cause for issue", "this doesn't look right",
    "is this next line safe", "this indicates a more fundamental problem",
    "temporary crutch", "this can be a mess", "this isn't very solid",
    "this is temporary and will go away", "is this line really safe",
    "there is a problem", "some fatal error", "something serious is wrong",
    "don't use this", "get rid of this", "doubt that this would work",
    "this is bs", "give up and go away", "risk of this blowing up",
    "just abandon it", "prolly a bug", "probably a bug",
    "hope everything will work", "toss it", "barf", "something bad happened",
    "fix this crap", "yuck", "certainly buggy", "remove me before production",
    "you can be unhappy now", "this is uncool", "bail out",
    "it doesn't work yet", "crap", "inconsistency", "abandon all hope",
    "kaboom", "workaround",
]

ALL_PATTERNS = TASK_TAGS + POTDAR_PATTERNS


def _pat_regex(p):
    esc = re.escape(p).replace("\\ ", r"\s+").replace("'", "['’]")
    if p == "hack":
        return r"\bhack(s|ed|ish)?\b"
    return r"\b" + esc + r"\b"


PATTERN_RES = [(p, re.compile(_pat_regex(p), re.I)) for p in ALL_PATTERNS]
# Una sola expresión con todos los patrones (filtro rápido)
ANY_PATTERN_RE = re.compile("|".join(_pat_regex(p) for p in ALL_PATTERNS), re.I)

# Ruido conocido: comentarios generados por el IDE y cabeceras de licencia
NOISE_RE = re.compile(
    r"auto-?generated|generated method stub|generated catch block|"
    r"generated constructor stub|licensed to the apache software foundation|"
    r"copyright \(c\)|"
    r"!todo\s*\(",  # plantillas de documentación vacías ("!ToDo (Method description)")
    re.I,
)
# Líneas de etiquetas Javadoc (@throws, @param...) describen la API, no deuda.
# Se conserva @todo, que sí es una etiqueta de deuda.
JAVADOC_TAG_RE = re.compile(r"^\s*(/\*\*|\*)?\s*@(?!todo\b)\w+", re.I)


def extract_comment(line):
    """Devuelve el texto de comentario de una línea Java, o None.

    Heurística por línea: líneas que empiezan con //, /*, * (cuerpo de bloque)
    o que contienen // fuera de una cadena de texto.
    """
    s = line.strip()
    if not s:
        return None
    if s.startswith(("//", "/*", "*")):
        return s
    if "//" not in s and "/*" not in s:
        return None
    in_str = None
    esc = False
    for i, ch in enumerate(s):
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if in_str:
            if ch == in_str:
                in_str = None
            continue
        if ch in "\"'":
            in_str = ch
            continue
        if ch == "/" and i + 1 < len(s) and s[i + 1] in "/*":
            return s[i:]
    return None


def normalize(comment):
    c = comment.strip()
    c = re.sub(r"^(/\*+|//+|\*+/?)", "", c)
    c = re.sub(r"\*+/\s*$", "", c)
    c = re.sub(r"\s+", " ", c).strip().lower()
    return c


def satd_match(comment):
    """Si el comentario es SATD devuelve el primer patrón que coincide."""
    if not ANY_PATTERN_RE.search(comment) or NOISE_RE.search(comment):
        return None
    if JAVADOC_TAG_RE.match(comment):
        return None
    for p, rx in PATTERN_RES:
        if rx.search(comment):
            return p
    return None


# Clasificación PRELIMINAR por palabras clave en los 5 tipos de
# Maldonado & Shihab (2015). No reemplaza la clasificación manual.
TYPE_RULES = [
    ("test", r"\b(tests?|testing|junit|unit ?tests?|test ?cases?|coverage|asserts?)\b"),
    ("documentation", r"\b(document(ation|ed)?|javadocs?|docs?|comments?|explain)\b"),
    ("defect", r"\b(bugs?|broken|wrong|fails?|failing|crash(es)?|npe|incorrect|"
               r"doesn'?t work|does not work|not work(ing)?|error-?prone|leaks?|race)\b"),
    ("requirement", r"\b(implement(ed|ation)?|unimplemented|not (yet )?supported|"
                    r"support|feature|should (be able|allow)|add (an? )?(option|support)|"
                    r"not yet|missing)\b"),
    ("design", r"\b(refactor(ing)?|hack(y|s|ed)?|workaround|kludge|ugly|clean ?up|"
               r"move (this|to)|duplicat(e|ed|ion)|simplif(y|ied)|generali[sz]e|"
               r"better way|redesign|temporary|deprecat(e|ed)|performance|optimi[sz]e|"
               r"inefficient|messy|consolidate|extract|reuse|api)\b"),
]
TYPE_RES = [(t, re.compile(rx, re.I)) for t, rx in TYPE_RULES]


def classify(comment):
    for t, rx in TYPE_RES:
        if rx.search(comment):
            return t
    return "sin_clasificar"


BUGFIX_RE = re.compile(
    r"\b(fix(es|ed|ing)?|bug(s|fix(es)?)?|defects?|faults?|npe|"
    r"nullpointerexception|crash(es)?|regressions?|broken)\b",
    re.I,
)
BUGFIX_EXCLUDE_RE = re.compile(
    r"\b(typos?|javadocs?|checkstyle|whitespace|formatting|spelling|pmd|"
    r"spotbugs|findbugs|warnings?|license|indentation|comments?)\b",
    re.I,
)


def is_bugfix(message):
    first = message.strip().splitlines()[0] if message.strip() else ""
    # En merges de GitHub el título del PR está en la 3ª línea
    if first.lower().startswith("merge pull request"):
        rest = [l for l in message.strip().splitlines()[1:] if l.strip()]
        first = rest[0] if rest else first
    return bool(BUGFIX_RE.search(first)) and not BUGFIX_EXCLUDE_RE.search(first)


def is_test_path(path):
    # se antepone "/" para reconocer también rutas que empiezan con test/ (p. ej. JMeter antiguo)
    p = "/" + path.replace("\\", "/").lower()
    return "/test/" in p or "/tests/" in p or p.endswith("test.java") or "/testcases/" in p
