"""Minería del historial git de un proyecto.

Recorre la rama principal (--first-parent) commit a commit, detecta cuándo se
AGREGA y cuándo se ELIMINA cada comentario SATD, y cuenta commits y commits de
corrección de bugs por archivo.

Salidas (data/<proyecto>_*.csv):
  - instances.csv : una fila por instancia SATD (introducción, eliminación, días)
  - files.csv     : una fila por archivo .java en HEAD (LOC, SATD, commits, bugfixes)

Uso:  python satd/mine.py <carpeta_repo> <nombre_proyecto>
"""
import csv
import os
import subprocess
import sys
import threading
from collections import Counter, defaultdict, deque

sys.path.insert(0, os.path.dirname(__file__))
from common import (PROJECTS, classify, extract_comment, is_bugfix,  # noqa: E402
                    is_test_path, normalize, satd_match)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", *args],
                          capture_output=True, check=True).stdout


def commit_messages(repo):
    out = git(repo, "log", "--first-parent", "--format=%H%x00%B%x01")
    msgs = {}
    for chunk in out.decode("utf-8", "replace").split("\x01"):
        chunk = chunk.strip("\n")
        if "\x00" in chunk:
            h, m = chunk.split("\x00", 1)
            msgs[h.strip()] = m
    return msgs


def head_snapshot(repo):
    """LOC y SATD presentes en cada archivo .java de HEAD (lee blobs, no el disco)."""
    tree = git(repo, "ls-tree", "-r", "HEAD").decode("utf-8", "replace").splitlines()
    entries = []
    for line in tree:
        meta, path = line.split("\t", 1)
        _, typ, sha = meta.split()
        if typ == "blob" and path.endswith(".java"):
            entries.append((path, sha))
    p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    def feed():  # en un hilo aparte para evitar bloqueo de tuberías
        p.stdin.write(("\n".join(s for _, s in entries) + "\n").encode())
        p.stdin.close()
    threading.Thread(target=feed, daemon=True).start()
    snap = {}
    for path, _ in entries:
        header = p.stdout.readline().split()
        size = int(header[2])
        content = p.stdout.read(size).decode("utf-8", "replace")
        p.stdout.readline()
        loc = 0
        satd = Counter()
        for ln in content.splitlines():
            if ln.strip():
                loc += 1
            c = extract_comment(ln)
            if c and satd_match(c):
                satd[normalize(c)] += 1
        snap[path] = (loc, satd)
    p.wait()
    return snap


class Tracker:
    def __init__(self, project):
        self.project = project
        self.open = defaultdict(lambda: defaultdict(deque))  # path -> text -> deque[inst]
        self.instances = []
        self.file_id = {}
        self.next_id = 0
        self.commits = Counter()
        self.bugfixes = Counter()

    def fid(self, path):
        if path not in self.file_id:
            self.file_id[path] = self.next_id
            self.next_id += 1
        return self.file_id[path]

    def rename(self, old, new):
        if old in self.open:
            dst = self.open[new]
            for t, dq in self.open.pop(old).items():
                for inst in dq:  # la instancia pasa a la ruta nueva
                    inst["file"] = new
                dst[t].extend(dq)
        if old in self.file_id:
            self.file_id[new] = self.file_id.pop(old)

    def process_commit(self, sha, ts, bugfix, sections):
        # 1) renombres
        for s in sections:
            if s["old"] and s["new"] and s["old"] != s["new"]:
                self.rename(s["old"], s["new"])
        closes = defaultdict(list)  # text -> [(path, deleted?)]
        opens = defaultdict(list)   # text -> [(path, original, pattern)]
        for s in sections:
            path = s["new"] or s["old"]
            fid = self.fid(path)
            self.commits[fid] += 1
            if bugfix:
                self.bugfixes[fid] += 1
            add = Counter(t for t, _, _ in s["added"])
            rem = Counter(s["removed"])
            orig = {t: (o, p) for t, o, p in s["added"]}
            # sorted(): el orden de un set cambia en cada ejecución (hash aleatorio de Python);
            # ordenar hace que el CSV salga idéntico en todas las corridas
            for t in sorted(set(add) | set(rem)):
                d = add[t] - rem[t]
                if d > 0:
                    opens[t].extend([(path, *orig[t])] * d)
                elif d < 0:
                    closes[t].extend([(path, s["new"] is None)] * (-d))
            if s["new"] is None:  # archivo eliminado
                self.file_id.pop(path, None)
        # 2) emparejar eliminaciones y adiciones del mismo texto en el mismo
        #    commit (comentario movido entre archivos) -> la instancia sobrevive
        for t, cl in closes.items():
            for path, deleted in cl:
                dq = self.open.get(path, {}).get(t)
                if not dq:
                    continue
                inst = dq.popleft()
                if opens.get(t):
                    npath, _, _ = opens[t].pop()
                    inst["file"] = npath
                    self.open[npath][t].append(inst)
                    continue
                inst.update(removal_commit=sha, removal_ts=ts,
                            removal_type="file_deleted" if deleted else "comment_removed")
        for t, ol in opens.items():
            for path, original, pattern in ol:
                inst = dict(project=self.project, file=path, intro_file=path, text=t,
                            original=original[:500], pattern=pattern,
                            intro_commit=sha, intro_ts=ts, removal_commit="",
                            removal_ts="", removal_type="")
                self.instances.append(inst)
                self.open[path][t].append(inst)


def parse_log(repo, tracker, msgs):
    cmd = ["git", "-C", repo, "-c", "core.quotepath=off", "log", "--first-parent",
           "--diff-merges=first-parent", "--reverse", "-M", "-p", "--unified=0",
           "--no-color", "--no-ext-diff", "--format=%x00C%x00%H%x00%ct", "--", "*.java"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1 << 20)
    sha = ts = None
    sections = []
    cur = None
    in_header = False
    n = 0

    def flush_commit():
        nonlocal sections
        if sha is not None:
            tracker.process_commit(sha, ts, is_bugfix(msgs.get(sha, "")), sections)
        sections = []

    for raw in p.stdout:
        if raw.startswith(b"\x00C\x00"):
            flush_commit()
            _, _, h, t = raw.rstrip(b"\n").split(b"\x00")
            sha, ts = h.decode(), int(t)
            cur = None
            n += 1
            if n % 2000 == 0:
                print(f"  {tracker.project}: {n} commits...", flush=True)
            continue
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith("diff --git "):
            cur = {"old": None, "new": None, "added": [], "removed": []}
            # valores por defecto desde la cabecera (sirven para renombres 100%)
            rest = line[len("diff --git a/"):]
            half = rest.split(" b/", 1)
            if len(half) == 2:
                cur["old"], cur["new"] = half[0], half[1]
            sections.append(cur)
            in_header = True
            continue
        if cur is None:
            continue
        if in_header:
            if line.startswith("--- "):
                cur["old"] = None if line[4:] == "/dev/null" else line[6:]
            elif line.startswith("+++ "):
                cur["new"] = None if line[4:] == "/dev/null" else line[6:]
            elif line.startswith("rename from "):
                cur["old"] = line[len("rename from "):]
            elif line.startswith("rename to "):
                cur["new"] = line[len("rename to "):]
            elif line.startswith("new file mode"):
                cur["old"] = None
            elif line.startswith("deleted file mode"):
                cur["new"] = None
            elif line.startswith("@@"):
                in_header = False
            continue
        if line.startswith("@@"):
            continue
        if line[:1] in "+-":
            c = extract_comment(line[1:])
            if not c:
                continue
            pat = satd_match(c)
            if not pat:
                continue
            t = normalize(c)
            if line[0] == "+":
                cur["added"].append((t, c, pat))
            else:
                cur["removed"].append(t)
    flush_commit()
    p.wait()
    return n


def main(repo, project):
    os.makedirs(DATA, exist_ok=True)
    msgs = commit_messages(repo)
    end_ts = int(git(repo, "log", "-1", "--format=%ct").strip())
    tr = Tracker(project)
    n = parse_log(repo, tr, msgs)
    snap = head_snapshot(repo)

    github = PROJECTS.get(project, "")
    with open(os.path.join(DATA, f"{project}_instances.csv"), "w", newline="",
              encoding="utf-8") as f:
        cols = ["project", "file", "intro_file", "text", "original", "pattern", "type_auto",
                "is_test_file", "intro_commit", "intro_ts", "removal_commit",
                "removal_ts", "removal_type", "alive", "end_ts", "url"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i in tr.instances:
            i["type_auto"] = classify(i["text"])
            i["is_test_file"] = int(is_test_path(i["file"]))
            i["alive"] = int(not i["removal_commit"])
            i["end_ts"] = end_ts
            # el enlace usa la ruta que tenía el archivo en el commit de introducción
            i["url"] = f"https://github.com/{github}/blob/{i['intro_commit']}/{i['intro_file']}"
            w.writerow(i)

    alive_by_file = Counter(i["file"] for i in tr.instances if not i["removal_commit"])
    with open(os.path.join(DATA, f"{project}_files.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["project", "file", "is_test_file", "loc", "satd_head",
                    "satd_tracked", "commits", "bugfix_commits"])
        for path, (loc, satd) in sorted(snap.items()):
            fid = tr.file_id.get(path)
            w.writerow([project, path, int(is_test_path(path)), loc,
                        sum(satd.values()), alive_by_file.get(path, 0),
                        tr.commits.get(fid, 0), tr.bugfixes.get(fid, 0)])

    head_total = sum(sum(s.values()) for _, s in snap.values())
    alive = sum(alive_by_file.values())
    print(f"{project}: {n} commits, {len(tr.instances)} instancias SATD, "
          f"{alive} vivas (seguimiento) vs {head_total} en HEAD (escaneo directo)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
