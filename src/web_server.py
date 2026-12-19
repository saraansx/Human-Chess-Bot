import json
import os
import re
import socket
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TUNNEL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
CLOUDFLARED_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"

PAGE_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0a0a0b">
<title>PawnBit Remote</title>
<style>
:root{--bg:#0a0a0b;--surface:#101113;--border:#1e2024;--text:#e7e9ec;--muted:#858b95;--accent:#2dd4bf;--accent-hi:#5eead4;--danger:#f87171;--good:#34d399}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;padding:14px;padding-bottom:32px}
.wrap{max-width:520px;margin:0 auto}
header{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}
h1{font-size:19px;font-weight:600;margin:0;letter-spacing:.2px}
.dot{width:11px;height:11px;border-radius:50%;background:#3a3f46;box-shadow:0 0 0 4px rgba(255,255,255,.03)}
.dot.on{background:var(--good);box-shadow:0 0 12px rgba(52,211,153,.55)}
.notice{background:#17211f;border:1px solid #24443d;color:var(--accent-hi);padding:10px 12px;border-radius:10px;margin-bottom:12px;font-size:14px}
.hidden{display:none}
.statusrow{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.pill{font-size:12px;padding:5px 10px;border-radius:999px;background:var(--surface);border:1px solid var(--border);color:var(--muted)}
.pill.good{color:var(--good);border-color:#1d3d33;background:#0f1a17}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-bottom:12px}
.btn{appearance:none;border:1px solid var(--border);background:var(--surface);color:var(--text);font:inherit;font-weight:600;padding:13px 12px;border-radius:11px;cursor:pointer;transition:transform .05s ease,background .15s ease}
.btn:active{transform:scale(.98)}
.btn:disabled{opacity:.38;cursor:default}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#06211d}
.btn.danger{color:var(--danger);border-color:#3a2323;background:#1a1212}
.btn.wide{grid-column:1/-1}
.card{background:var(--surface);border:1px solid var(--border);border-radius:13px;padding:13px;margin-bottom:12px}
.card h2{font-size:13px;text-transform:uppercase;letter-spacing:.7px;color:var(--muted);margin:0 0 10px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
.chip{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:9px 11px;display:flex;flex-direction:column;gap:2px}
.chip span{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.chip b{font-size:15px;font-weight:600}
.moves{display:flex;flex-wrap:wrap;gap:6px;min-height:24px}
.move{background:#17181b;border:1px solid var(--border);border-radius:7px;padding:4px 8px;font-size:13px}
.move i{color:var(--muted);font-style:normal;margin-right:5px;font-size:11px}
.muted{color:var(--muted);font-size:13px}
label{display:block;margin-bottom:12px;font-size:13px;color:var(--muted)}
label output{float:right;color:var(--text);font-weight:600}
input[type=range]{width:100%;accent-color:var(--accent);margin-top:7px}
input[type=number],select{width:100%;margin-top:6px;background:#17181b;border:1px solid var(--border);color:var(--text);border-radius:9px;padding:10px;font:inherit}
.check{display:flex;align-items:center;gap:10px;color:var(--text);font-size:14px}
.check input{width:19px;height:19px;accent-color:var(--accent)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:10px}
</style>
</head>
<body>
<div class="wrap">
<header><h1>PawnBit Remote</h1><div id="dot" class="dot"></div></header>
<div id="notice" class="notice hidden"></div>
<div class="statusrow">
<span id="runpill" class="pill">Stopped</span>
<span id="browserpill" class="pill">No browser</span>
<span id="clientpill" class="pill">0 devices</span>
</div>
<div class="actions">
<button id="startBtn" class="btn primary">Start</button>
<button id="stopBtn" class="btn danger">Stop</button>
<button id="browserBtn" class="btn wide">Open Browser on PC</button>
<button id="newGameBtn" class="btn primary wide">New 10+0 Rapid Game</button>
<button id="endBtn" class="btn danger wide">Close Everything on PC</button>
</div>
<div id="evalbox" class="grid"></div>
<div class="card"><h2>Moves</h2><div id="moves" class="moves"><span class="muted">No moves yet</span></div></div>
<div class="card">
<h2>Settings</h2>
<label>Skill <output id="skillOut">20</output><input type="range" id="skill" min="0" max="20" step="1"></label>
<label>Depth <output id="depthOut">15</output><input type="range" id="depth" min="1" max="20" step="1"></label>
<label>Mouse latency <output id="latencyOut">0</output><input type="range" id="latency" min="0" max="15" step="0.2"></label>
<label>Maia ELO <output id="maiaEloOut">1500</output><input type="range" id="maiaElo" min="600" max="2600" step="100"></label>
<div class="two">
<label>Memory MB<input type="number" id="memory" min="16" max="16384" step="16"></label>
<label>Threads<input type="number" id="threads" min="1" max="128" step="1"></label>
</div>
<div class="two">
<label>Slow mover<input type="number" id="slowmover" min="10" max="1000" step="10"></label>
<label>Time control<select id="maiaTc"><option value="rapid">Rapid</option><option value="blitz">Blitz</option></select></label>
</div>
<label class="check"><input type="checkbox" id="manual"> Manual mode</label>
<label class="check"><input type="checkbox" id="human"> Human mode</label>
<label class="check"><input type="checkbox" id="gpu"> Use GPU</label>
<button id="saveBtn" class="btn primary wide" style="margin-top:4px">Save Settings</button>
</div>
</div>
<script>
const $=id=>document.getElementById(id);
let dirty=false;
let wasOffline=false;
async function api(path,body){
  const opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
  try{const r=await fetch(path,opts);return await r.json();}catch(e){return null;}
}
function pill(el,text,good){el.textContent=text;el.className='pill'+(good?' good':'');}
function fmtPct(v){return v?Math.round(v*100)+'%':'';}
function render(s){
  $('dot').className='dot '+(s.running?'on':'');
  pill($('runpill'),s.running?'Running':'Stopped',s.running);
  pill($('browserpill'),s.browser_open?'Browser open':'No browser',s.browser_open);
  const c=s.clients||0;
  pill($('clientpill'),c+(c===1?' device':' devices'),c>0);
  $('startBtn').disabled=!!s.running;
  $('stopBtn').disabled=!s.running;
  $('browserBtn').disabled=!!s.browser_open;
  $('newGameBtn').disabled=!s.browser_open;
  const parts=[];
  if(s.eval)parts.push(['Eval',s.eval]);
  if(s.wdl)parts.push(['WDL',s.wdl]);
  if(s.material)parts.push(['Material',s.material]);
  if(s.bot_acc)parts.push(['Bot acc',s.bot_acc]);
  if(s.opp_acc)parts.push(['Opp acc',s.opp_acc]);
  $('evalbox').innerHTML=parts.map(p=>'<div class="chip"><span>'+p[0]+'</span><b>'+p[1]+'</b></div>').join('');
  $('moves').innerHTML=(s.moves&&s.moves.length)?s.moves.map((m,i)=>'<span class="move"><i>'+(Math.floor(i/2)+1)+(i%2?'…':'.')+'</i>'+m+'</span>').join(''):'<span class="muted">No moves yet</span>';
  if(s.notice&&Date.now()/1000-(s.notice_at||0)<6){$('notice').textContent=s.notice;$('notice').classList.remove('hidden');}
  else{$('notice').classList.add('hidden');}
  if(!dirty&&s.settings)fill(s.settings);
}
function fill(st){
  $('skill').value=st.skill_level;$('skillOut').textContent=st.skill_level;
  $('depth').value=st.depth;$('depthOut').textContent=st.depth;
  $('latency').value=st.mouse_latency;$('latencyOut').textContent=st.mouse_latency;
  $('maiaElo').value=st.maia_elo;$('maiaEloOut').textContent=st.maia_elo;
  $('memory').value=st.memory;$('threads').value=st.cpu_threads;$('slowmover').value=st.slow_mover;
  $('manual').checked=!!st.manual_mode;$('human').checked=!!st.human_mode;$('gpu').checked=!!st.maia_use_gpu;
  $('maiaTc').value=st.maia_time_control;
}
async function poll(){
  const s=await api('/api/state');
  if(s&&typeof s==='object'){wasOffline=false;render(s);}
  else if(!wasOffline){wasOffline=true;$('dot').className='dot';pill($('runpill'),'Connection lost',false);}
}
function bindDirty(){
  document.querySelectorAll('#skill,#depth,#latency,#maiaElo,#memory,#threads,#slowmover,#manual,#human,#gpu,#maiaTc').forEach(el=>{
    el.addEventListener('input',()=>{dirty=true;syncOutputs();});
    el.addEventListener('change',()=>{dirty=true;syncOutputs();});
  });
}
function syncOutputs(){
  $('skillOut').textContent=$('skill').value;
  $('depthOut').textContent=$('depth').value;
  $('latencyOut').textContent=$('latency').value;
  $('maiaEloOut').textContent=$('maiaElo').value;
}
$('startBtn').onclick=async()=>{await api('/api/start',{});setTimeout(poll,500);};
$('stopBtn').onclick=async()=>{await api('/api/stop',{});setTimeout(poll,500);};
$('browserBtn').onclick=async()=>{await api('/api/browser',{});setTimeout(poll,1200);};
$('newGameBtn').onclick=async()=>{await api('/api/newgame',{});setTimeout(poll,1200);};
$('endBtn').onclick=async()=>{
  if(!confirm('Close everything on the PC?'))return;
  $('notice').textContent='Closing everything on the PC...';
  $('notice').classList.remove('hidden');
  await api('/api/endpc',{});
  $('dot').className='dot';pill($('runpill'),'PC closed',false);
  $('startBtn').disabled=true;$('stopBtn').disabled=true;$('browserBtn').disabled=true;$('newGameBtn').disabled=true;$('endBtn').disabled=true;$('saveBtn').disabled=true;
};
$('saveBtn').onclick=async()=>{
  const body={
    skill_level:+$('skill').value,depth:+$('depth').value,mouse_latency:+$('latency').value,
    maia_elo:+$('maiaElo').value,memory:+$('memory').value,cpu_threads:+$('threads').value,
    slow_mover:+$('slowmover').value,manual_mode:$('manual').checked,human_mode:$('human').checked,
    maia_use_gpu:$('gpu').checked,maia_time_control:$('maiaTc').value
  };
  const r=await api('/api/settings',body);
  if(r)dirty=false;
  setTimeout(poll,400);
};
bindDirty();
poll();
setInterval(poll,1500);
</script>
</body>
</html>
"""


class _Server(ThreadingHTTPServer):
    daemon_threads = True


def _tunnel_dir():
    return os.path.join(os.path.expanduser("~"), ".pawnbit", "cloudflared")


def _cloudflared_path():
    return os.path.join(_tunnel_dir(), "cloudflared.exe")


def _download_cloudflared(status_cb):
    os.makedirs(_tunnel_dir(), exist_ok=True)
    target = _cloudflared_path()
    tmp = target + ".part"
    status_cb("Downloading tunnel binary...")
    req = urllib.request.Request(CLOUDFLARED_URL, headers={"User-Agent": "PawnBit"})
    last_pct = -5
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if total:
                pct = int(done * 100 / total)
                if pct - last_pct >= 5:
                    last_pct = pct
                    status_cb(f"Downloading tunnel binary... {pct}%")
    os.replace(tmp, target)
    return target


class _Tunnel:
    def __init__(self, port, on_status, on_url, on_error):
        self.port = port
        self.on_status = on_status
        self.on_url = on_url
        self.on_error = on_error
        self.process = None
        self.url = ""
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            exe = _cloudflared_path()
            if not os.path.exists(exe):
                exe = _download_cloudflared(self.on_status)
        except Exception as exc:
            self.on_status("Tunnel download failed")
            self.on_error(str(exc))
            return
        if self._stop.is_set():
            return
        self.on_status("Starting tunnel...")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        try:
            self.process = subprocess.Popen(
                [exe, "tunnel", "--url", f"http://127.0.0.1:{self.port}", "--no-autoupdate"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=flags,
            )
        except Exception as exc:
            self.on_status("Tunnel failed")
            self.on_error(str(exc))
            return
        stderr = self.process.stderr
        if stderr is None:
            self.on_status("Tunnel failed")
            self.on_error("cloudflared produced no output stream")
            return
        for line in stderr:
            if self._stop.is_set():
                break
            match = TUNNEL_RE.search(line)
            if match and not self.url:
                self.url = match.group(0)
                self.on_status("Online")
                self.on_url(self.url)
        if self._stop.is_set():
            return
        self.on_status("Tunnel closed")
        self.on_error("Tunnel closed unexpectedly. Toggle remote access off and on.")

    def stop(self):
        self._stop.set()
        proc = self.process
        self.process = None
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


class WebServer:
    def __init__(self, signals, port=8765):
        self.signals = signals
        self.port = port
        self.state = {}
        self.notice = ""
        self.notice_at = 0.0
        self.tunnel_url = ""
        self._httpd = None
        self._thread = None
        self._tunnel = None
        self._clients = {}
        self._client_count = 0
        self._lock = threading.Lock()

    def start(self):
        if self._httpd is not None:
            return
        port = self._free_port(self.port)
        try:
            self._httpd = _Server(("127.0.0.1", port), self._make_handler())
        except Exception as exc:
            self._httpd = None
            self.signals.remote_status_changed.emit("Server failed")
            self.signals.remote_error.emit(str(exc))
            return
        self.port = port
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        self._tunnel = _Tunnel(
            port,
            lambda text: self.signals.remote_status_changed.emit(text),
            self._on_tunnel_url,
            lambda text: self.signals.remote_error.emit(text),
        )
        self._tunnel.start()

    def stop(self):
        tunnel = self._tunnel
        self._tunnel = None
        if tunnel is not None:
            tunnel.stop()
        httpd = self._httpd
        self._httpd = None
        if httpd is not None:
            try:
                httpd.shutdown()
            except Exception:
                pass
            try:
                httpd.server_close()
            except Exception:
                pass
        self.tunnel_url = ""
        with self._lock:
            self._clients.clear()
        if self._client_count != 0:
            self._client_count = 0
            self.signals.remote_clients_changed.emit(0)

    def set_notice(self, text):
        self.notice = text
        self.notice_at = time.time()

    def get_state(self):
        with self._lock:
            self._prune_clients()
            clients = len(self._clients)
        data = dict(self.state)
        data["tunnel_url"] = self.tunnel_url
        data["clients"] = clients
        if self.notice and time.time() - self.notice_at < 6:
            data["notice"] = self.notice
            data["notice_at"] = self.notice_at
        else:
            data["notice"] = ""
            data["notice_at"] = 0
        return data

    def _on_tunnel_url(self, url):
        self.tunnel_url = url
        self.signals.remote_url_ready.emit(url)

    def _touch_client(self, ip):
        changed = False
        with self._lock:
            self._clients[ip] = time.time()
            self._prune_clients()
            count = len(self._clients)
            if count != self._client_count:
                self._client_count = count
                changed = True
        if changed:
            self.signals.remote_clients_changed.emit(count)

    def _prune_clients(self):
        cutoff = time.time() - 10.0
        stale = [ip for ip, seen in self._clients.items() if seen < cutoff]
        for ip in stale:
            del self._clients[ip]

    def _free_port(self, preferred):
        for candidate in (preferred, 0):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                sock.bind(("127.0.0.1", candidate))
                port = sock.getsockname()[1]
                sock.close()
                return port
            except OSError:
                sock.close()
        return preferred

    def _make_handler(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, code, body, content_type="application/json"):
                raw = body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", content_type + "; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/":
                    self._send(200, PAGE_HTML, "text/html")
                elif path == "/api/state":
                    server._touch_client(self.client_address[0])
                    self._send(200, json.dumps(server.get_state()))
                else:
                    self._send(404, json.dumps({"error": "not found"}))

            def do_POST(self):
                path = self.path.split("?")[0]
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    length = 0
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8") or "{}")
                except Exception:
                    data = {}
                if not isinstance(data, dict):
                    data = {}
                if path == "/api/start":
                    server.signals.remote_start_requested.emit()
                    self._send(200, json.dumps({"ok": True}))
                elif path == "/api/stop":
                    server.signals.remote_stop_requested.emit()
                    self._send(200, json.dumps({"ok": True}))
                elif path == "/api/browser":
                    server.signals.remote_browser_requested.emit()
                    self._send(200, json.dumps({"ok": True}))
                elif path == "/api/newgame":
                    server.signals.remote_start_game_requested.emit()
                    self._send(200, json.dumps({"ok": True}))
                elif path == "/api/endpc":
                    server.signals.remote_end_requested.emit()
                    self._send(200, json.dumps({"ok": True}))
                elif path == "/api/settings":
                    server.signals.remote_settings_requested.emit(data)
                    self._send(200, json.dumps({"ok": True}))
                else:
                    self._send(404, json.dumps({"error": "not found"}))

        return Handler
