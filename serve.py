"""Serve the local Scrabble run browser. Sync is read-only on Trajectory."""
import argparse
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from replays.cached_runs import CONTROLS, ROOT, finished_boards, viewer_runs

lock=threading.Lock()
state={"syncing":False,"error":None}
ASSETS={"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}
ASSETS.update({"/quackle-study.html":("quackle-study.html","text/html"), "/maple.webp":("maple.webp","image/webp"), "/rl-tiles.webp":("rl-tiles.webp","image/webp"), "/words.json":("words.json","application/json"),
               "/wordnet-license.txt":("wordnet-license.txt","text/plain")})

for asset in ("tiles.js","personal.js","solo-worker.js"):
    ASSETS["/"+asset]=(asset,"text/javascript")

CONTROL_FILES = {
    "/api/control" if mode == "open" else f"/api/{mode}-control": ROOT/"results"/filename
    for mode, filename, _ in CONTROLS
}

class Handler(BaseHTTPRequestHandler):
    def send(self,data,mime,status=200):
        self.send_response(status)
        self.send_header("Content-Type",mime if mime.startswith("image/") else mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") not in {f"localhost:{self.server.server_port}",f"127.0.0.1:{self.server.server_port}"}:
            self.send_error(403)
            return
        path=urlsplit(self.path).path
        if path in ASSETS:
            file,mime=ASSETS[path]
            self.send((ROOT/"viewer"/file).read_bytes(),mime)
        elif path=="/enable1.txt":
            self.send((ROOT/"runtime"/"enable1.txt").read_bytes(),"text/plain")
        elif path=="/api/boards":
            self.send(json.dumps(finished_boards()).encode(),"application/json")
        elif path=="/api/runs":
            runs=viewer_runs()
            self.send(json.dumps(dict(runs=runs,**state)).encode(),"application/json")
        elif path in CONTROL_FILES:
            ref = CONTROL_FILES[path]
            if ref.exists(): self.send(ref.read_bytes(),"application/json")
            else: self.send_error(404)
        elif re.fullmatch(r"/api/conversation/(?:traj_[a-zA-Z0-9]+|(?:repeat-)?jev-separate-decisions-game-(?:[1-9]|10))",path):
            file=ROOT/"results"/path.rsplit("/",1)[1]/"conversation.json"
            self.send(file.read_bytes() if file.exists() else b'{"calls":[],"instructions":[],"finished":false}',"application/json")
        elif re.fullmatch(r"/api/replay/(?:traj_[a-zA-Z0-9]+|(?:repeat-)?jev-separate-decisions-game-(?:[1-9]|10))",path):
            file=ROOT/"results"/path.rsplit("/",1)[1]/"moves.json"
            if file.exists(): self.send(file.read_bytes(),"application/json")
            else: self.send_error(404)
        else: self.send_error(404)

    def do_POST(self):
        hosts={f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
        if self.path!="/api/sync" or self.headers.get("Host") not in hosts or self.headers.get("Origin") not in {"http://"+h for h in hosts}:
            self.send_error(403)
            return
        if lock.acquire(False):
            state.update(syncing=True,error=None)
            def work():
                try:
                    from replays.library import sync
                    sync()
                except Exception as exc: state["error"]="Sync failed ("+type(exc).__name__+"). Cached runs remain available."
                finally:
                    state["syncing"]=False
                    lock.release()
            threading.Thread(target=work,daemon=True).start()
        self.send(b'{}',"application/json",202)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8773)
    server=ThreadingHTTPServer(("127.0.0.1",parser.parse_args().port),Handler)
    print(f"http://localhost:{server.server_port}",flush=True)
    server.serve_forever()
