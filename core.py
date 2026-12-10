"""Catalogue de disques durs : détection des volumes, base de données, analyse."""

import os
import sqlite3
import subprocess
import sys
import threading
import time
import uuid

MARKER_NAME = ".catalogue-disque-id"

# Dossiers et fichiers système ignorés pendant l'analyse.
SKIP_NAMES = {
    "$recycle.bin", "system volume information", "recycler",
    ".spotlight-v100", ".fseventsd", ".trashes", ".temporaryitems",
    ".documentrevisions-v100", ".ds_store", "thumbs.db", "desktop.ini",
    MARKER_NAME,
}

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


# ---------------------------------------------------------------- données

def data_dir():
    override = os.environ.get("CATALOGUE_DATA_DIR")
    if override:
        path = override
    elif IS_WINDOWS:
        path = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "CatalogueDisques")
    elif IS_MAC:
        path = os.path.expanduser("~/Library/Application Support/CatalogueDisques")
    else:
        path = os.path.expanduser("~/.local/share/catalogue-disques")
    os.makedirs(path, exist_ok=True)
    return path


def connect():
    conn = sqlite3.connect(os.path.join(data_dir(), "catalogue.db"), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def init_db():
    conn = connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS disks (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            label TEXT,
            marker TEXT,
            os_id TEXT,
            kind TEXT NOT NULL DEFAULT 'volume',
            path TEXT,
            fs TEXT,
            total INTEGER,
            free INTEGER,
            used INTEGER,
            nfiles INTEGER,
            errors INTEGER,
            last_scan REAL
        );
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY,
            disk_id INTEGER NOT NULL,
            parent_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            is_dir INTEGER NOT NULL,
            size INTEGER NOT NULL,
            mtime REAL,
            nfiles INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS entries_parent ON entries (disk_id, parent_id);
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- volumes

_id_cache = {}  # chemin -> (st_dev, marker, os_id)


def _read_marker(root):
    try:
        with open(os.path.join(root, MARKER_NAME), "r", encoding="utf-8") as f:
            value = f.read(100).strip()
        return value or None
    except OSError:
        return None


def write_marker(root):
    """Dépose un petit fichier caché à la racine du disque pour le reconnaître
    sur n'importe quel ordinateur. Renvoie l'identifiant, ou None si le disque
    est en lecture seule."""
    path = os.path.join(root, MARKER_NAME)
    value = uuid.uuid4().hex
    try:
        with open(path, "x", encoding="utf-8") as f:
            f.write(value + "\n")
    except FileExistsError:
        return _read_marker(root)
    except OSError:
        return None
    if IS_WINDOWS:
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(path, 0x2)  # caché
        except Exception:
            pass
    _id_cache.pop(root, None)
    return value


def _mac_volume_uuid(path):
    try:
        import plistlib
        out = subprocess.run(["diskutil", "info", "-plist", path],
                             capture_output=True, timeout=10).stdout
        return plistlib.loads(out).get("VolumeUUID")
    except Exception:
        return None


def _windows_volumes():
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.SetErrorMode(1)  # pas de boîte de dialogue pour un lecteur vide
    out = []
    mask = k.GetLogicalDrives()
    for i in range(26):
        if not (mask >> i) & 1:
            continue
        root = "%s:\\" % chr(65 + i)
        if k.GetDriveTypeW(ctypes.c_wchar_p(root)) not in (2, 3):  # amovible, fixe
            continue
        name = ctypes.create_unicode_buffer(261)
        fs = ctypes.create_unicode_buffer(261)
        serial = wintypes.DWORD(0)
        ok = k.GetVolumeInformationW(ctypes.c_wchar_p(root), name, 261,
                                     ctypes.byref(serial), None, None, fs, 261)
        if not ok:
            continue
        out.append({
            "path": root,
            "label": name.value or "Disque %s:" % chr(65 + i),
            "fs": fs.value,
            "os_id": "win:%08X" % serial.value,
        })
    return out


def _unix_volumes():
    roots = []
    if IS_MAC:
        bases = ["/Volumes"]
    else:
        bases = ["/mnt", "/media"]
        user_media = os.path.join("/media", os.environ.get("USER", ""))
        if os.path.isdir(user_media):
            bases.append(user_media)
        user_media = os.path.join("/run/media", os.environ.get("USER", ""))
        if os.path.isdir(user_media):
            bases.append(user_media)
    for base in bases:
        try:
            names = sorted(os.listdir(base))
        except OSError:
            continue
        for n in names:
            p = os.path.join(base, n)
            if n.startswith(".") or os.path.islink(p) or not os.path.ismount(p):
                continue
            roots.append(p)
    return [{"path": p, "label": os.path.basename(p), "fs": "", "os_id": None} for p in roots]


def list_volumes():
    """Disques actuellement branchés."""
    try:
        vols = _windows_volumes() if IS_WINDOWS else _unix_volumes()
    except Exception:
        vols = []
    seen = set()
    for v in vols:
        root = v["path"]
        seen.add(root)
        try:
            dev = os.stat(root).st_dev
        except OSError:
            dev = None
        cached = _id_cache.get(root)
        if cached and cached[0] == dev:
            _, v["marker"], os_id = cached
            v["os_id"] = v["os_id"] or os_id
        else:
            v["marker"] = _read_marker(root)
            if IS_MAC:
                mac_id = _mac_volume_uuid(root)
                v["os_id"] = "mac:" + mac_id if mac_id else None
            _id_cache[root] = (dev, v["marker"], v["os_id"])
        _usage(v)
    for root in list(_id_cache):
        if root not in seen:
            del _id_cache[root]
    return vols


def _usage(v):
    try:
        import shutil
        u = shutil.disk_usage(v["path"])
        v["total"], v["free"] = u.total, u.free
    except OSError:
        v["total"] = v["free"] = None


def match_disk(conn, vol):
    """Retrouve dans le catalogue le disque correspondant à un volume branché."""
    if vol.get("marker"):
        row = conn.execute("SELECT * FROM disks WHERE marker = ?", (vol["marker"],)).fetchone()
        if row:
            return row
    if vol.get("os_id"):
        row = conn.execute("SELECT * FROM disks WHERE os_id = ?", (vol["os_id"],)).fetchone()
        if row:
            return row
    return None


def folder_volume(path):
    """Un simple dossier (ou lecteur réseau) traité comme un emplacement à cataloguer."""
    path = os.path.abspath(path)
    v = {"path": path, "label": os.path.basename(path.rstrip("\\/")) or path,
         "fs": "", "os_id": "dossier:" + os.path.normcase(path), "marker": None,
         "kind": "folder"}
    _usage(v)
    return v


# ---------------------------------------------------------------- analyse

class Scanner:
    """Une seule analyse à la fois, dans un fil d'exécution séparé."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {"running": False}
        self._cancel = threading.Event()

    def snapshot(self):
        with self.lock:
            return dict(self.state)

    def cancel(self):
        self._cancel.set()

    def start(self, vol):
        with self.lock:
            if self.state.get("running"):
                return False
            self._cancel.clear()
            self.state = {"running": True, "name": vol["label"], "files": 0,
                          "current": "", "disk_id": None}
        threading.Thread(target=self._run, args=(vol,), daemon=True).start()
        return True

    def _set(self, **kw):
        with self.lock:
            self.state.update(kw)

    def _run(self, vol):
        conn = connect()
        try:
            disk = match_disk(conn, vol)
            marker = vol.get("marker")
            if not marker and vol.get("kind") != "folder":
                marker = write_marker(vol["path"])
            if disk is None:
                cur = conn.execute(
                    "INSERT INTO disks (name, label, marker, os_id, kind, path) VALUES (?,?,?,?,?,?)",
                    (vol["label"], vol["label"], marker, vol.get("os_id"),
                     vol.get("kind", "volume"), vol["path"]))
                disk_id = cur.lastrowid
                conn.commit()
            else:
                disk_id = disk["id"]
            self._set(disk_id=disk_id,
                      name=disk["name"] if disk is not None else vol["label"])

            result = scan_tree(conn, disk_id, vol["path"], self._progress, self._cancel)
            if result is None:
                conn.rollback()
                self._set(running=False, cancelled=True)
                return
            used, nfiles, errors = result
            _usage(vol)
            conn.execute(
                "UPDATE disks SET label=?, marker=COALESCE(?, marker), os_id=COALESCE(?, os_id),"
                " path=?, fs=?, total=?, free=?, used=?, nfiles=?, errors=?, last_scan=? WHERE id=?",
                (vol["label"], marker, vol.get("os_id"), vol["path"], vol.get("fs"),
                 vol.get("total"), vol.get("free"), used, nfiles, errors, time.time(), disk_id))
            conn.commit()
            self._set(running=False, done=True, files=nfiles, errors=errors)
        except Exception as exc:  # disque débranché en cours d'analyse, etc.
            conn.rollback()
            self._set(running=False, error=str(exc))
        finally:
            conn.close()

    def _progress(self, files, current):
        self._set(files=files, current=current)


def _is_reparse(entry):
    """Jonctions et liens Windows : à ne pas suivre (risque de boucle)."""
    if entry.is_symlink():
        return True
    if IS_WINDOWS:
        try:
            return bool(entry.stat(follow_symlinks=False).st_file_attributes & 0x400)
        except OSError:
            return True
    return False


def scan_tree(conn, disk_id, root, progress, cancel):
    """Remplace le contenu catalogué du disque par son contenu actuel.
    Tout se fait dans une seule transaction : en cas d'annulation ou d'erreur,
    l'ancien catalogue est conservé. Renvoie (taille, fichiers, erreurs)."""
    if not os.path.isdir(root):
        raise OSError("Emplacement introuvable : %s" % root)
    next_id = (conn.execute("SELECT MAX(id) FROM entries").fetchone()[0] or 0) + 1
    conn.execute("DELETE FROM entries WHERE disk_id = ?", (disk_id,))

    dirs = []    # (id, parent_id, nom, date propre)
    stats = {}   # id du dossier -> [taille, date la plus récente, nb fichiers]
    batch = []
    files = 0
    errors = 0
    last_report = 0.0
    insert = "INSERT INTO entries (id, disk_id, parent_id, name, is_dir, size, mtime, nfiles) VALUES (?,?,?,?,?,?,?,?)"
    stack = [(root, 0)]

    while stack:
        if cancel.is_set():
            return None
        path, pid = stack.pop()
        try:
            it = os.scandir(path)
        except OSError:
            if pid == 0:
                raise
            errors += 1
            continue
        acc = stats.setdefault(pid, [0, 0.0, 0])
        with it:
            while True:
                try:
                    e = next(it)
                except StopIteration:
                    break
                except OSError:
                    errors += 1
                    break
                if e.name.lower() in SKIP_NAMES or e.name.startswith("._"):
                    continue
                try:
                    if _is_reparse(e):
                        continue
                    st = e.stat(follow_symlinks=False)
                    if e.is_dir(follow_symlinks=False):
                        dirs.append((next_id, pid, e.name, st.st_mtime))
                        stack.append((e.path, next_id))
                    else:
                        batch.append((next_id, disk_id, pid, e.name, 0, st.st_size, st.st_mtime, 0))
                        acc[0] += st.st_size
                        acc[2] += 1
                        if st.st_mtime > acc[1]:
                            acc[1] = st.st_mtime
                        files += 1
                    next_id += 1
                except OSError:
                    errors += 1
        if len(batch) >= 5000:
            conn.executemany(insert, batch)
            batch.clear()
        now = time.time()
        if now - last_report > 0.3:
            last_report = now
            progress(files, path)

    conn.executemany(insert, batch)

    # Remonte tailles et dates des sous-dossiers vers leurs parents.
    rows = []
    for did, pid, name, own_mtime in reversed(dirs):
        size, mtime, n = stats.get(did, (0, 0.0, 0))
        mtime = mtime or own_mtime
        parent = stats.setdefault(pid, [0, 0.0, 0])
        parent[0] += size
        parent[2] += n
        if mtime > parent[1]:
            parent[1] = mtime
        rows.append((did, disk_id, pid, name, 1, size, mtime, n))
        if len(rows) >= 5000:
            conn.executemany(insert, rows)
            rows.clear()
    conn.executemany(insert, rows)
    total = stats.get(0, [0, 0.0, 0])
    return total[0], total[2], errors


# ---------------------------------------------------------------- lecture

def entry_path(conn, entry_id):
    """Chaîne des dossiers parents, de la racine jusqu'à l'élément."""
    parts = []
    while entry_id:
        row = conn.execute("SELECT id, parent_id, name FROM entries WHERE id = ?",
                           (entry_id,)).fetchone()
        if row is None:
            break
        parts.append({"id": row["id"], "name": row["name"]})
        entry_id = row["parent_id"]
    parts.reverse()
    return parts


def browse(conn, disk_id, parent_id, limit=5000):
    rows = conn.execute(
        "SELECT id, name, is_dir, size, mtime, nfiles FROM entries"
        " WHERE disk_id = ? AND parent_id = ? ORDER BY is_dir DESC, name COLLATE NOCASE LIMIT ?",
        (disk_id, parent_id, limit + 1)).fetchall()
    return {"entries": [dict(r) for r in rows[:limit]], "truncated": len(rows) > limit,
            "path": entry_path(conn, parent_id)}


def search(conn, query, dirs_only=False, limit=300):
    like = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    sql = ("SELECT e.id, e.disk_id, e.parent_id, e.name, e.is_dir, e.size, e.mtime, d.name AS disk"
           " FROM entries e JOIN disks d ON d.id = e.disk_id WHERE e.name LIKE ? ESCAPE '\\'")
    if dirs_only:
        sql += " AND e.is_dir = 1"
    sql += " ORDER BY e.is_dir DESC, e.name COLLATE NOCASE LIMIT ?"
    rows = conn.execute(sql, (like, limit + 1)).fetchall()
    out = []
    for r in rows[:limit]:
        item = dict(r)
        item["folder"] = " / ".join(p["name"] for p in entry_path(conn, r["parent_id"]))
        out.append(item)
    return {"results": out, "truncated": len(rows) > limit}
