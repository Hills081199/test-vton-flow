#!/usr/bin/env python3
"""Local test page for the VON core: upload a person photo + garments, see the gate verdict and the try-on result.

  python scripts/serve_demo.py                 # http://127.0.0.1:8765  (profile chosen in the page)
  python scripts/serve_demo.py --pose fixture:fixtures/pose/full_body_front.json   # no pose model

Stdlib only. Binds to 127.0.0.1 (never expose it publicly). Uploads and results live in runs/ (git-ignored).
For profiles other than `mock`, start ComfyUI first (docs/08-setup-mac-m2.md).
"""
import argparse
import json
import mimetypes
import os
import threading
import uuid
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from _common import ROOT, load_env

load_env()
from von_core import eligibility  # noqa: E402
from von_core.pipeline import PipelineConfig, run_gate_traced, run_tryon  # noqa: E402
from von_core.pose import make_backend  # noqa: E402
from von_core.types import Item  # noqa: E402

RUNS = os.path.join(ROOT, "runs")
MAX_BODY = 60 * 1024 * 1024
LOCK = threading.Lock()  # one run at a time (single GPU / single ComfyUI queue)
STATE = {"pose": None, "pose_spec": None, "comfy_url": None}

PAGE = r"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>VON try-on — test</title>
<style>
body{font:15px system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1a1a1a}
fieldset{border:1px solid #ccc;border-radius:8px;margin:12px 0;padding:12px}
label{display:block;margin:6px 0} select,input[type=file]{margin-left:8px}
button{font-size:16px;padding:10px 22px;border-radius:8px;border:0;background:#1b6ef3;color:#fff;cursor:pointer}
button:disabled{background:#999} .row{display:flex;gap:24px;flex-wrap:wrap} .col{flex:1;min-width:300px}
img{max-width:100%;border:1px solid #ddd;border-radius:6px} .block{color:#b00020} .warn{color:#a15c00} .ok{color:#0a7a2f;font-weight:600}
pre{background:#f6f6f6;padding:8px;overflow:auto;font-size:12px} small{color:#666}
.banner{border-radius:8px;padding:10px 14px;margin:14px 0} .banner.ok{background:#e8f6ec} .banner.bad{background:#fdecea}
.card{border:1px solid #ddd;border-left:6px solid #999;border-radius:6px;margin:10px 0;padding:8px 12px} .card.ok{border-left-color:#0a7a2f}
.card.fail{border-left-color:#b00020} .card.skip{border-left-color:#a15c00} .hd{display:flex;gap:10px;align-items:center}
.ms{color:#666;font-size:12px} .badge{margin-left:auto;font-size:11px;padding:1px 8px;border-radius:10px;background:#eee}
.badge.ok{background:#cdeed6}.badge.fail{background:#f6c9c9}.sum{color:#444;margin:4px 0}
.imgs{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0} figure{margin:0;max-width:340px} figcaption{font-size:12px;color:#555;text-align:center}
table{border-collapse:collapse;font-size:12px;margin:6px 0} td,th{border:1px solid #ddd;padding:2px 8px;text-align:left} .badrow{background:#fdecea}
details{margin:4px 0} summary{cursor:pointer;color:#1b6ef3;font-size:13px} .final img{max-width:560px}
.cmp{display:flex;gap:12px;align-items:flex-start;margin:12px 0} .cmp figure{flex:1;max-width:none} .cmp img{max-height:620px;object-fit:contain}
.cmp figure:last-child figcaption{font-weight:700;color:#0a7a2f}
</style>
<h2>VON try-on — trang test cục bộ</h2>
<form id="f">
<fieldset><legend>Ảnh người (1 người, nhìn thẳng)</legend>
<label>Ảnh người <input type="file" name="person" accept="image/*" required></label></fieldset>
<fieldset><legend>Đồ muốn thử (chọn món nào thì tải ảnh món đó)</legend>
<label>Áo <input type="file" name="top" accept="image/*"></label>
<label>Quần <input type="file" name="bottom" accept="image/*">
 độ dài <select name="bottom_length"><option value="long">dài</option><option value="short">ngắn</option></select></label>
<label>Đầm / liền thân <input type="file" name="one_piece" accept="image/*">
 độ dài <select name="one_piece_length"><option value="short">ngắn</option><option value="long">dài</option></select></label>
<label>Giày <input type="file" name="shoes" accept="image/*"></label>
<label>Loại ảnh sản phẩm <select name="photo_type"><option value="auto">tự động (flat-lay)</option>
 <option value="flat_lay">flat-lay (nền phẳng)</option><option value="model">người mẫu đang mặc</option></select></label>
</fieldset>
<fieldset><legend>Chế độ</legend>
<label>Profile <select name="profile" id="prof"></select></label> <small id="profnote"></small>
<label><input type="checkbox" name="gate_only"> chỉ kiểm tra gate (không chạy try-on)</label></fieldset>
<button id="go">Chạy</button> <small id="st"></small>
</form><div id="out"></div>
<script>
const $=s=>document.querySelector(s);
let PROFILES={};
fetch('/api/profiles').then(r=>r.json()).then(j=>{PROFILES=j.profiles;const s=$('#prof');
 Object.entries(PROFILES).forEach(([k,p])=>{const o=el('option','',k+' — '+p.label);o.value=k;if(k===j.default)o.selected=true;s.append(o)});
 s.onchange=()=>$('#profnote').textContent=(PROFILES[s.value]||{}).note||'';s.onchange()});
$('#f').onsubmit=async e=>{e.preventDefault();$('#go').disabled=true;$('#out').innerHTML='';
 const t0=performance.now(),tick=setInterval(()=>$('#st').textContent='đang chạy… '+((performance.now()-t0)/1000).toFixed(1)+' s',100);
 try{const r=await fetch('/api/run',{method:'POST',body:new FormData(e.target)});const j=await r.json();j._wall=(performance.now()-t0)/1000;render(j)}
 catch(err){$('#out').textContent='Lỗi: '+err}
 clearInterval(tick);$('#go').disabled=false;$('#st').textContent=''};
function el(t,c,x){const n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n}
function fmt(v){return v===true?'✓':v===false?'✗':v===null||v===undefined?'-':String(v)}
function table(rows){const t=el('table'),cols=Object.keys(rows[0]),h=el('tr');
 cols.forEach(c=>h.append(el('th','',c)));t.append(h);
 rows.forEach(r=>{const tr=el('tr');
  const bad=Object.values(r).some(v=>v===false)||r['status']==='dropped'||r['status']==='low'||r['mức']==='block';
  if(bad)tr.className='badrow';cols.forEach(c=>tr.append(el('td','',fmt(r[c]))));t.append(tr)});return t}
function card(st){const c=el('div','card '+st.status),hd=el('div','hd');
 hd.append(el('b','',st.title));if(st.ms!=null)hd.append(el('span','ms',st.ms+' ms'));hd.append(el('span','badge '+st.status,st.status));c.append(hd);
 if(st.summary)c.append(el('div','sum',st.summary));
 if(st.images.length){const g=el('div','imgs');st.images.forEach(im=>{const f=el('figure'),a=el('a');a.href=im.url;a.target='_blank';
   const i=el('img');i.src=im.url;a.append(i);f.append(a,el('figcaption','',im.label));g.append(f)});c.append(g)}
 if(st.rows.length){const w=el('details');w.open=st.rows.length<=14;w.append(el('summary','','bảng chi tiết ('+st.rows.length+' dòng)'),table(st.rows));c.append(w)}
 if(st.data&&Object.keys(st.data).length){const w=el('details');w.append(el('summary','','dữ liệu thô (JSON)'),el('pre','',JSON.stringify(st.data,null,1)));c.append(w)}
 return c}
function render(j){const o=$('#out');o.innerHTML='';
 if(j.error&&!j.eligibility){o.append(el('p','block',j.error));return}
 const g=j.eligibility;
 const ban=el('div','banner '+(g.ok?'ok':'bad'));
 ban.append(el('b','',g.ok?'Gate: ĐẠT':'Gate: CHẶN ('+g.status+')'));
 g.issues.forEach(i=>ban.append(el('div',i.severity==='block'?'block':'warn','['+i.code+'] '+i.message_vi)));
 if(j.status&&j.status!=='gate_only')ban.append(el('div','', 'Trạng thái chạy: '+j.status+(j.error?' — '+j.error:'')+(j.timings_ms?' · pipeline '+(j.timings_ms.total/1000).toFixed(2)+' s':'')+' · cả request (gồm upload) '+j._wall.toFixed(2)+' s · profile '+j.profile));
 o.append(ban);
 if(j.result_url){const g=el('div','cmp');
  const add=(label,url)=>{const f=el('figure'),a=el('a'),i=el('img');a.href=url;a.target='_blank';i.src=url;a.append(i);f.append(a,el('figcaption','',label));g.append(f)};
  add('ảnh gốc',j.input_url);(j.garment_urls||[]).forEach(x=>add(x.label,x.url));add('KẾT QUẢ',j.result_url);o.append(g)}
 o.append(el('h3','','Luồng chạy từng bước'));(j.trace||[]).forEach(s=>o.append(card(s)))}
</script></html>"""


def parse_multipart(content_type: str, body: bytes):
    msg = BytesParser(policy=policy.HTTP).parsebytes(
        b"Content-Type: " + content_type.encode() + b"\r\nMIME-Version: 1.0\r\n\r\n" + body)
    fields, files = {}, {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        fn = part.get_filename()
        data = part.get_payload(decode=True) or b""
        if fn:
            if data:
                files[name] = (fn, data)
        else:
            fields[name] = data.decode("utf-8", "replace")
    return fields, files


def save_upload(dirpath: str, key: str, fn_data) -> str:
    ext = os.path.splitext(fn_data[0])[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
        ext = ".png"
    path = os.path.join(dirpath, key + ext)
    with open(path, "wb") as f:
        f.write(fn_data[1])
    return path


def profile_list():
    """Profiles from config/engines.json with a short label (clothes steps/CFG, shoes engine) for the page."""
    with open(os.path.join(ROOT, "config", "engines.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out = {}
    for name, prof in cfg["profiles"].items():
        parts = []
        for role, eng in prof.items():
            e = cfg["engines"][eng]
            if e["type"] == "mock":
                parts.append(f"{role}: mock")
                continue
            p = e.get("params", {})
            cfg_desc = "không CFG" if p.get("cfg") == 1.0 else f"CFG {p.get('cfg')}"
            if p.get("skip_cfg_last_n_steps", 0) > 1 and p.get("cfg") != 1.0:
                cfg_desc += f" ở {p['steps'] - p['skip_cfg_last_n_steps']} bước đầu"
            parts.append(f"{role}: {p.get('steps')} bước, {cfg_desc}")
        out[name] = {"label": "; ".join(parts), "note": cfg["engines"][prof["clothes"]].get("_note", "")}
    default = os.environ.get("VON_PROFILE") or ("gpu_clothes_sharp" if "gpu_clothes_sharp" in out else "mock")
    return {"profiles": out, "default": default}


def handle_run(fields, files):
    if "person" not in files:
        return {"error": "Thiếu ảnh người."}
    up = os.path.join(RUNS, "uploads", uuid.uuid4().hex[:10])
    os.makedirs(up, exist_ok=True)
    person = save_upload(up, "person", files["person"])
    pt = fields.get("photo_type", "auto")
    items = []
    for cat, key in (("top", "top"), ("bottom", "bottom"), ("one_piece", "one_piece"), ("shoes", "shoes")):
        if key in files:
            length = fields.get(f"{key}_length") if cat in ("bottom", "one_piece") else None
            items.append(Item(cat, save_upload(up, key, files[key]), length=length, photo_type=pt))
    if not items:
        return {"error": "Hãy tải ít nhất một món đồ (áo, quần, đầm hoặc giày)."}
    with LOCK:
        pose = STATE["pose"] or make_backend(STATE["pose_spec"])
        STATE["pose"] = pose
        if fields.get("gate_only"):
            run_id = "gate-" + uuid.uuid4().hex[:8]
            out_dir = os.path.join(RUNS, run_id)
            rep, _ = run_gate_traced(person, items, pose, out_dir)
            res = {"eligibility": rep.to_dict(), "status": "gate_only", "run_id": run_id}
        else:
            cfg = PipelineConfig(profile=fields.get("profile", "mock"), comfy_url=STATE["comfy_url"], out_dir=RUNS)
            res = run_tryon(person, items, pose, cfg)
    rel = lambda p: "/runs/" + os.path.relpath(p, RUNS).replace(os.sep, "/")
    res["input_url"] = rel(person)
    res["profile"] = fields.get("profile", "mock")
    res["garment_urls"] = [{"label": it.category, "url": rel(it.image_path)} for it in items]
    if res.get("output_image"):
        res["result_url"] = rel(res["output_image"])
    tf = os.path.join(RUNS, res["run_id"], "trace.json")
    if os.path.exists(tf):
        with open(tf, encoding="utf-8") as f:
            res["trace"] = json.load(f)["steps"]
        for st in res["trace"]:
            for im in st["images"]:
                im["url"] = f"/runs/{res['run_id']}/{im['file']}"
    return res


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if self.path == "/api/profiles":
            return self._send(200, json.dumps(profile_list(), ensure_ascii=False).encode("utf-8"))
        if self.path.startswith("/runs/"):
            rel = self.path[len("/runs/"):].split("?")[0]
            full = os.path.realpath(os.path.join(RUNS, rel))
            if full.startswith(os.path.realpath(RUNS) + os.sep) and os.path.isfile(full):
                with open(full, "rb") as f:
                    return self._send(200, f.read(), mimetypes.guess_type(full)[0] or "application/octet-stream")
        self._send(404, b'{"error":"not found"}')

    def do_POST(self):
        if self.path != "/api/run":
            return self._send(404, b'{"error":"not found"}')
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > MAX_BODY:
            return self._send(413, json.dumps({"error": "Dữ liệu quá lớn (tối đa 60 MB)."}).encode())
        try:
            fields, files = parse_multipart(self.headers.get("Content-Type", ""), self.rfile.read(n))
            res = handle_run(fields, files)
            res.get("eligibility", {}).get("regions", {}).pop("visible_points", None)
        except Exception as e:  # show the real error in the page instead of a blank screen
            res = {"error": f"{type(e).__name__}: {e}"}
        self._send(200, json.dumps(res, ensure_ascii=False, default=str).encode("utf-8"))

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--pose", default=os.environ.get("VON_POSE_BACKEND", "rtmlib"))
    ap.add_argument("--comfy-url", default=os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188"))
    a = ap.parse_args()
    STATE.update(pose_spec=a.pose, comfy_url=a.comfy_url)
    if not a.pose.startswith("fixture:"):
        print("loading pose model (first run downloads it)...", flush=True)
        STATE["pose"] = make_backend(a.pose)
    os.makedirs(RUNS, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"VON test page: http://127.0.0.1:{a.port}  (Ctrl+C to stop)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
