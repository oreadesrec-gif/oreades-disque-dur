"""Catalogue de disques durs — lance un petit serveur local et ouvre l'interface
dans le navigateur. Aucune donnée ne quitte l'ordinateur."""

import json
import os
import secrets
import sys
import tempfile
import threading
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import core
from qrlib import QRCODE_JS
from ui import PAGE

PORT = 8765
TOKEN = secrets.token_urlsafe(24)
scanner = core.Scanner()


def build_state():
    conn = core.connect()
    try:
        volumes = core.list_volumes()
        disks = [dict(r) for r in conn.execute("SELECT * FROM disks ORDER BY name COLLATE NOCASE")]
        by_id = {d["id"]: d for d in disks}
        for d in disks:
            d["connected_path"] = None
            if d["kind"] == "folder" and d["path"] and os.path.isdir(d["path"]):
                d["connected_path"] = d["path"]
        new = []
        for v in volumes:
            row = core.match_disk(conn, v)
            if row is not None:
                by_id[row["id"]]["connected_path"] = v["path"]
            else:
                new.append({k: v.get(k) for k in ("path", "label", "total", "free")})
        return {"disks": disks, "new_volumes": new, "scan": scanner.snapshot()}
    finally:
        conn.close()


def start_scan(path):
    for v in core.list_volumes():
        if os.path.normcase(v["path"]) == os.path.normcase(path):
            return scanner.start(v)
    if not os.path.isdir(path):
        raise ValueError("Emplacement introuvable : %s" % path)
    return scanner.start(core.folder_volume(path))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _allowed(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _authorized(self):
        return secrets.compare_digest(self.headers.get("X-Token") or "", TOKEN)

    def do_GET(self):
        if not self._allowed():
            return self._send(403, {"error": "refusé"})
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == "/":
            return self._send(200, PAGE.replace("__TOKEN__", TOKEN).encode("utf-8"),
                              "text/html; charset=utf-8")
        if url.path == "/qrcode.js":
            return self._send(200, QRCODE_JS.encode("utf-8"), "text/javascript; charset=utf-8")
        if url.path == "/api/ping":
            return self._send(200, {"app": "catalogue-disques"})
        if not self._authorized():
            return self._send(403, {"error": "refusé"})
        try:
            if url.path == "/api/state":
                return self._send(200, build_state())
            conn = core.connect()
            try:
                if url.path == "/api/browse":
                    return self._send(200, core.browse(conn, int(q["disk"][0]),
                                                       int(q.get("parent", ["0"])[0])))
                if url.path == "/api/search":
                    text = q.get("q", [""])[0].strip()
                    if not text:
                        return self._send(200, {"results": [], "truncated": False})
                    return self._send(200, core.search(conn, text, q.get("dirs", ["0"])[0] == "1"))
            finally:
                conn.close()
        except Exception as exc:
            return self._send(500, {"error": str(exc)})
        self._send(404, {"error": "introuvable"})

    def do_POST(self):
        if not self._allowed() or not self._authorized():
            return self._send(403, {"error": "refusé"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
            path = urlparse(self.path).path
            if path == "/api/scan":
                if not start_scan(data["path"]):
                    return self._send(409, {"error": "Une analyse est déjà en cours."})
                return self._send(200, {"ok": True})
            if path == "/api/scan/cancel":
                scanner.cancel()
                return self._send(200, {"ok": True})
            if path == "/api/quit":
                self._send(200, {"ok": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            conn = core.connect()
            try:
                if path == "/api/rename":
                    name = str(data["name"]).strip()
                    if not name:
                        return self._send(400, {"error": "Nom vide."})
                    conn.execute("UPDATE disks SET name = ? WHERE id = ?", (name, int(data["disk"])))
                    conn.commit()
                    return self._send(200, {"ok": True})
                if path == "/api/delete":
                    if scanner.snapshot().get("running"):
                        return self._send(409, {"error": "Une analyse est en cours."})
                    conn.execute("DELETE FROM entries WHERE disk_id = ?", (int(data["disk"]),))
                    conn.execute("DELETE FROM disks WHERE id = ?", (int(data["disk"]),))
                    conn.commit()
                    return self._send(200, {"ok": True})
            finally:
                conn.close()
        except ValueError as exc:
            return self._send(400, {"error": str(exc)})
        except Exception as exc:
            return self._send(500, {"error": str(exc)})
        self._send(404, {"error": "introuvable"})


def already_running():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/ping" % PORT, timeout=2) as r:
            return json.loads(r.read()).get("app") == "catalogue-disques"
    except Exception:
        return False


def selftest():
    """Vérification rapide utilisée par l'intégration continue."""
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CATALOGUE_DATA_DIR"] = os.path.join(tmp, "data")
        src = os.path.join(tmp, "disque")
        os.makedirs(os.path.join(src, "Projets", "Album"))
        with open(os.path.join(src, "Projets", "Album", "piste.wav"), "wb") as f:
            f.write(b"x" * 1000)
        with open(os.path.join(src, "notes.txt"), "wb") as f:
            f.write(b"y" * 24)
        core.init_db()
        print("volumes:", [(v["path"], v["label"], v["os_id"]) for v in core.list_volumes()])
        assert scanner.start(core.folder_volume(src))
        while scanner.snapshot().get("running"):
            threading.Event().wait(0.05)
        snap = scanner.snapshot()
        assert snap.get("done"), snap
        conn = core.connect()
        disk = conn.execute("SELECT * FROM disks").fetchone()
        assert disk["used"] == 1024 and disk["nfiles"] == 2, dict(disk)
        top = core.browse(conn, disk["id"], 0)["entries"]
        assert [(e["name"], e["size"]) for e in top] == [("Projets", 1000), ("notes.txt", 24)], top
        found = core.search(conn, "piste")["results"]
        assert found and found[0]["folder"] == "Projets / Album", found
        conn.close()
    print("selftest OK")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    core.init_db()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        if already_running():
            webbrowser.open("http://127.0.0.1:%d/" % PORT)
            return
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    if sys.stdout:
        print("Catalogue de disques ouvert sur", url)
        print("Laissez cette fenêtre ouverte pendant l'utilisation.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
