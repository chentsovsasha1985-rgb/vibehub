import time, random
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
tanks, bullets = {}, []
walls = [
    {"x":140,"y":70,"w":40,"h":80,"hp":3},{"x":420,"y":70,"w":40,"h":80,"hp":3},
    {"x":140,"y":170,"w":40,"h":80,"hp":3},{"x":420,"y":170,"w":40,"h":80,"hp":3},
    {"x":270,"y":130,"w":60,"h":60,"hp":999}
]
gartic = {"topic": "\u0416\u0443\u043a-\u043b\u0438\u043c\u0438\u0442\u043e\u0435\u0434 \u043d\u0430 \u0443\u0440\u043e\u043a\u0435", "phase": "DRAW", "round": 1, "swarm": 0, "arts": []}
bunker = {"disaster": "\u0412\u043e\u0441\u0441\u0442\u0430\u043d\u0438\u0435 \u0416\u0443\u043a\u043e\u0432-\u043b\u0438\u043c\u0438\u0442\u043e\u0435\u0434\u043e\u0432!", "house": False, "door": 100, "food": 100, "water": 100, "sec": 60, "players": {}, "chat": []}
craft_players = {}
craft_blocks = {f"{x},0,{z}": "grass" for x in range(-6, 7) for z in range(-6, 7)}

@app.route("/egg.webp")
def egg_img():
    return send_from_directory("static", "limitoed.webp")

def rate_nick(n):
    low = n.strip().lower()
    if low == "\u0432\u0430\u0439\u0431\u043a\u043e\u0434 \u0441\u0443\u0449\u043d\u043e\u0441\u0442\u044c":
        return "11/10 - \u041b\u0415\u0413\u0415\u041d\u0414\u0410!"
    sc = abs(hash(low)) % 11
    return f"{sc}/10"

@app.route("/api/tank", methods=["GET", "POST"])
def api_tank():
    global bullets
    now = time.time()
    for k in [k for k, v in tanks.items() if now - v["t"] > 8]:
        del tanks[k]
    if request.method == "POST":
        d = request.json or {}
        u = d.get("u", "Player")
        if u not in tanks:
            tanks[u] = {"x": random.randint(60, 500), "y": random.randint(60, 260), "dir": 1, "hp": 3, "t": now}
        tk = tanks[u]
        tk["t"] = now
        act = d.get("act")
        nx, ny = tk["x"], tk["y"]
        if act == "U": ny = max(20, ny - 14); tk["dir"] = 0
        elif act == "D": ny = min(300, ny + 14); tk["dir"] = 2
        elif act == "L": nx = max(20, nx - 14); tk["dir"] = 3
        elif act == "R": nx = min(580, nx + 14); tk["dir"] = 1
        if not any(w["hp"]>0 and w["x"]-14 < nx < w["x"]+w["w"]+14 and w["y"]-14 < ny < w["y"]+w["h"]+14 for w in walls):
            tk["x"], tk["y"] = nx, ny
        elif act == "F":
            dx = [0, 12, 0, -12][tk["dir"]]
            dy = [-12, 0, 12, 0][tk["dir"]]
            bullets.append({"x": tk["x"], "y": tk["y"], "dx": dx, "dy": dy, "own": u})
    nb = []
    for b in bullets:
        b["x"] += b["dx"]; b["y"] += b["dy"]
        hit = False
        for u, tk in tanks.items():
            if u != b["own"] and abs(tk["x"] - b["x"]) < 22 and abs(tk["y"] - b["y"]) < 22:
                tk["hp"] -= 1; hit = True
                if tk["hp"] <= 0:
                    tk["hp"] = 3; tk["x"] = random.randint(60, 520); tk["y"] = random.randint(60, 260)
        for w in walls:
            if w["hp"]>0 and w["x"] < b["x"] < w["x"]+w["w"] and w["y"] < b["y"] < w["y"]+w["h"]:
                hit = True
                if w["hp"] < 100: w["hp"] -= 1
        if not hit and 0 < b["x"] < 600 and 0 < b["y"] < 320:
            nb.append(b)
    bullets = nb
    return jsonify({"tanks": tanks, "bullets": bullets, "walls": walls})

@app.route("/api/gartic", methods=["GET", "POST"])
def api_gartic():
    u = request.args.get("u", "Player")
    if request.method == "POST":
        d = request.json or {}
        if "topic" in d:
            gartic["topic"] = d["topic"]; gartic["phase"] = "DRAW"; gartic["round"] += 1; gartic["arts"] = []
        elif "phase" in d:
            gartic["phase"] = d["phase"]
        elif "img" in d:
            gartic["arts"] = [a for a in gartic["arts"] if a["u"] != d["u"]]
            gartic["arts"].append({"u": d["u"], "img": d["img"]})
            if d.get("bug"): gartic["swarm"] += 1
    return jsonify({**gartic, "rate": rate_nick(u)})

@app.route("/api/bunker", methods=["GET", "POST"])
def api_bunker():
    now = time.time()
    if bunker["house"] and bunker["door"] > 0 and bunker["food"] > 0 and bunker["water"] > 0 and bunker["sec"] > 0:
        if now - bunker.get("lt", 0) >= 1.0:
            bunker["lt"] = now
            bunker["door"] = max(0, bunker["door"] - 3)
            bunker["food"] = max(0, bunker["food"] - 2)
            bunker["water"] = max(0, bunker["water"] - 2)
            bunker["sec"] -= 1
            for pl in bunker["players"].values():
                pl["stam"] = min(100, pl["stam"] + 4)
    if request.method == "POST":
        d = request.json or {}
        u = d.get("u", "Player")
        if u not in bunker["players"]:
            bunker["players"][u] = {"av": "", "picks":[0,0,0,0], "open": [False]*4, "votes": 0, "kicked": False, "stam": 100, "cd": 0}
        pl = bunker["players"][u]
        if "av" in d: pl["av"] = d["av"]
        if "picks" in d: pl["picks"] = d["picks"]
        if "op" in d: pl["open"][d["op"]] = True
        if "vk" in d and d["vk"] in bunker["players"]: bunker["players"][d["vk"]]["votes"] += 1
        if "msg" in d and d["msg"].strip():
            bunker["chat"].append(f"{u}: {d['msg'].strip()}")
            bunker["chat"] = bunker["chat"][-25:]
        if "act" in d and bunker["house"] and not pl["kicked"] and now - pl["cd"] >= 2.5:
            pl["cd"] = now
            a = d["act"]
            if a == "door" and pl["stam"] >= 15: pl["stam"] -= 15; bunker["door"] = min(100, bunker["door"] + 12)
            elif a == "food" and pl["stam"] >= 10: pl["stam"] -= 10; bunker["food"] = min(100, bunker["food"] + 22)
            elif a == "water" and pl["stam"] >= 10: pl["stam"] -= 10; bunker["water"] = min(100, bunker["water"] + 22)
            elif a == "rest": pl["stam"] = min(100, pl["stam"] + 35)
        if "cmd" in d:
            if d["cmd"] == "house":
                bunker.update({"house": True, "door": 100, "food": 100, "water": 100, "sec": 60, "lt": now})
                for p in bunker["players"].values(): p["stam"] = 100
            elif d["cmd"] == "new":
                bunker.update({"house": False, "door": 100, "food": 100, "water": 100, "sec": 60})
                for p in bunker["players"].values(): p.update({"open": [False]*4, "votes": 0, "kicked": False})
    return jsonify(bunker)

@app.route("/api/craft", methods=["GET", "POST"])
def api_craft():
    now = time.time()
    for k in [k for k, v in craft_players.items() if now - v["t"] > 10]:
        del craft_players[k]
    if request.method == "POST":
        d = request.json or {}
        u = d.get("u", "Steve")
        craft_players[u] = {"x": d.get("x", 0), "y": d.get("y", 1), "z": d.get("z", 0), "t": now}
        if "blk" in d:
            k = d["blk"]
            if d.get("mat") == "air": craft_blocks.pop(k, None)
            else: craft_blocks[k] = d.get("mat", "stone")
    return jsonify({"players": craft_players, "blocks": craft_blocks})

@app.route("/")
def index():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VibeHub</title><style>
body{background:#0d1117;color:#e6edf3;font-family:monospace;margin:0;padding:16px;text-align:center}
h1{color:#00ff9c;margin-bottom:4px} .sub{color:#8b949e;margin-bottom:18px;font-size:13px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;max-width:520px;margin:0 auto}
a{display:block;background:#161b22;border:2px solid #30363d;border-radius:12px;padding:18px 10px;color:#fff;text-decoration:none;font-weight:bold;font-size:15px}
a:hover{border-color:#00ff9c} .tag{display:block;font-size:11px;color:#58a6ff;margin-top:6px;font-weight:normal}
</style></head><body>
<h1>VIBEHUB</h1><div class="sub">\u0418\u0433\u0440\u043e\u0432\u043e\u0439 \u043f\u043e\u0440\u0442\u0430\u043b \u0412\u0430\u0439\u0431\u043f\u0435\u0434\u0438\u0438 (Alex, Gleb, Misha)</div>
<div class="grid">
<a href="/tank">\u0422\u0410\u041d\u041a\u0418<span class="tag">\u0424\u0438\u043a\u0441 \u043a\u043d\u043e\u043f\u043e\u043a \u0441\u043d\u0438\u0437\u0443</span></a>
<a href="/draw">\u0420\u0418\u0421\u041e\u0412\u0410\u041b\u041a\u0410<span class="tag">\u0416\u0443\u043a\u0438-\u043b\u0438\u043c\u0438\u0442\u043e\u0435\u0434\u044b + 0/10</span></a>
<a href="/bunker">\u0411\u0423\u041d\u041a\u0415\u0420<span class="tag">\u0421\u0432\u043e\u0438 \u0444\u043e\u0442\u043a\u0438 + \u0414\u043e\u043c</span></a>
<a href="/craft">VIBE CRAFT 3D<span class="tag">\u0424\u0435\u0439\u043a \u041c\u0430\u0439\u043d\u043a\u0440\u0430\u0444\u0442</span></a>
</div></body></html>"""

@app.route("/tank")
def page_tank():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>CyberTank</title><style>
body{background:#0d1117;color:#fff;font-family:monospace;margin:0;overflow:hidden;text-align:center}
#top{padding:6px;font-size:12px;color:#00ff9c;display:flex;justify-content:space-between}
canvas{background:#161b22;border:1px solid #30363d;width:96vw;max-width:600px;height:52vh;display:block;margin:0 auto}
.pad{position:fixed;bottom:14px;left:14px;display:grid;grid-template-columns:repeat(3,54px);gap:6px;z-index:9}
.pad button{height:54px;background:rgba(48,54,61,0.85);color:#fff;border:1px solid #58a6ff;border-radius:10px;font-size:18px;font-weight:bold}
#fire{position:fixed;bottom:24px;right:18px;width:82px;height:82px;border-radius:50%;background:rgba(218,54,51,0.85);color:#fff;border:2px solid #ff7b72;font-weight:bold;font-size:16px;z-index:9}
</style></head><body>
<div id="top"><a href="/" style="color:#58a6ff"><- \u0412 \u0445\u0430\u0431</a><span id="info">CyberTank</span></div>
<canvas id="cv" width="600" height="320"></canvas>
<div class="pad"><div></div><button ontouchstart="mv('U')" onclick="mv('U')">▲</button><div></div>
<button ontouchstart="mv('L')" onclick="mv('L')">◀</button><button ontouchstart="mv('D')" onclick="mv('D')">▼</button><button ontouchstart="mv('R')" onclick="mv('R')">▶</button></div>
<button id="fire" ontouchstart="mv('F')" onclick="mv('F')">FIRE</button>
<script>
let u=localStorage.getItem("vh_u")||prompt("\u041d\u0438\u043a:","Gleb")||"Gleb";localStorage.setItem("vh_u",u);
const cv=document.getElementById("cv"),ctx=cv.getContext("2d");
function mv(a){fetch("/api/tank",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({u:u,act:a})});}
async function loop(){try{let r=await fetch("/api/tank");let d=await r.json();ctx.clearRect(0,0,600,320);(d.walls||[]).forEach(w=>{if(w.hp>0){ctx.fillStyle=w.hp>50?"#8b949e":"#b85d19";ctx.fillRect(w.x,w.y,w.w,w.h);}});
Object.entries(d.tanks).forEach(([k,t])=>{ctx.fillStyle=(k==u)?"#00ff9c":"#ff7b72";ctx.fillRect(t.x-15,t.y-15,30,30);ctx.fillStyle="#fff";ctx.fillText(k+" ("+t.hp+")",t.x-20,t.y-20);});
ctx.fillStyle="#ffd700";d.bullets.forEach(b=>ctx.fillRect(b.x-4,b.y-4,8,8));}catch(e){}setTimeout(loop,120);}loop();
</script></body></html>"""

@app.route("/draw")
def page_draw():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>CyberGartic</title><style>
body{background:#0d1117;color:#fff;font-family:monospace;margin:0;padding:10px;text-align:center}
#rate{background:#161b22;border:1px solid #8957e5;color:#d2a8ff;padding:6px;border-radius:8px;margin:6px 0;font-size:13px}
canvas{background:#fff;border-radius:8px;touch-action:none;max-width:95vw}
button,input{padding:8px 10px;margin:3px;border:none;border-radius:6px;font-weight:bold;color:#fff;background:#238636}
input{background:#21262d} .card{background:#161b22;padding:8px;border-radius:8px;margin-top:8px} img{max-width:100%}
</style></head><body>
<div style="display:flex;justify-content:space-between"><a href="/" style="color:#58a6ff"><- \u0425\u0430\u0431</a><button style="background:#30363d" onclick="chg()">\u0421\u043c\u0435\u043d\u0438\u0442\u044c \u043d\u0438\u043a</button></div>
<div id="rate">...</div>
<div><input id="tp" placeholder="\u041d\u043e\u0432\u0430\u044f \u0442\u0435\u043c\u0430..."><button onclick="setTp()">\u0421\u0422\u0410\u0420\u0422</button><button style="background:#8957e5" onclick="showGal()">\u0413\u0410\u041b\u0415\u0420\u0415\u042f</button></div>
<h3 id="curTp" style="color:#00ff9c;margin:6px 0">...</h3>
<canvas id="cv" width="460" height="280"></canvas>
<div><button style="background:#000" onclick="col='#000'">\u0427\u0451\u0440\u043d</button><button style="background:#ff7b00" onclick="col='#ff7b00'">\u041e\u0440\u0430\u043d\u0436</button><button style="background:#da3633" onclick="col='#da3633'">\u041a\u0440\u0430\u0441</button><button style="background:#30363d" onclick="clr()">\u0421\u0431\u0440\u043e\u0441</button><button style="background:#8957e5" onclick="snd()">\u0413\u041e\u0422\u041e\u0412\u041e!</button></div>
<div id="gal"></div>
<script>
let u=localStorage.getItem("vh_u")||prompt("\u041d\u0438\u043a:","Gleb")||"Gleb";localStorage.setItem("vh_u",u);
function chg(){let n=prompt("\u041d\u043e\u0432\u044b\u0439 \u043d\u0438\u043a:",u);if(n&&n.trim()){u=n.trim();localStorage.setItem("vh_u",u);clr();}}
const cv=document.getElementById("cv"),ctx=cv.getContext("2d");let dr=false,col="#000",sw=-1;
function clr(){ctx.fillStyle="#fff";ctx.fillRect(0,0,460,280);if(u.trim().toLowerCase()=="\u0432\u0430\u0439\u0431\u043a\u043e\u0434 \u0441\u0443\u0449\u043d\u043e\u0441\u0442\u044c"){let im=new Image();im.onload=()=>ctx.drawImage(im,0,0,460,280);im.src="/egg.webp";}}clr();
function pos(e){let r=cv.getBoundingClientRect(),t=e.touches?e.touches[0]:e;return[(t.clientX-r.left)*(460/r.width),(t.clientY-r.top)*(280/r.height)];}
cv.onmousedown=cv.ontouchstart=e=>{e.preventDefault();dr=true;let[x,y]=pos(e);ctx.beginPath();ctx.moveTo(x,y);};
cv.onmousemove=cv.ontouchmove=e=>{if(!dr)return;e.preventDefault();let[x,y]=pos(e);ctx.strokeStyle=col;ctx.lineWidth=5;ctx.lineCap="round";ctx.lineTo(x,y);ctx.stroke();};
window.onmouseup=window.ontouchend=()=>{dr=false;};
function post(b){fetch("/api/gartic",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});}
function setTp(){let t=document.getElementById("tp").value;if(t)post({topic:t});}
function showGal(){post({phase:"GALLERY"});}
function snd(){let isBug=(col=="#ff7b00"||u.trim().toLowerCase()=="\u0432\u0430\u0439\u0431\u043a\u043e\u0434 \u0441\u0443\u0449\u043d\u043e\u0441\u0442\u044c");post({u:u,img:cv.toDataURL("image/jpeg",0.65),bug:isBug});if(isBug)bugs();alert("\u0420\u0438\u0441\u0443\u043d\u043e\u043a \u043e\u0442\u043f\u0440\u0430\u0432\u043b\u0435\u043d! \u041d\u0430\u0436\u043c\u0438 \u0413\u0410\u041b\u0415\u0420\u0415\u042f");}
function bugs(){for(let i=0;i<7;i++){let im=document.createElement("img");im.src="/egg.webp";im.style.cssText="position:fixed;width:120px;z-index:99;left:-140px;top:"+(10+Math.random()*70)+"vh;transition:left 3s linear";document.body.appendChild(im);setTimeout(()=>im.style.left="110vw",50+i*200);setTimeout(()=>im.remove(),3500);}}
async function poll(){try{let r=await fetch("/api/gartic?u="+encodeURIComponent(u));let d=await r.json();
document.getElementById("rate").innerText="\u041d\u0438\u043a ["+u+"]: "+d.rate;document.getElementById("curTp").innerText="\u0422\u0435\u043c\u0430: "+d.topic;
if(sw!=-1&&d.swarm>sw)bugs();sw=d.swarm;
document.getElementById("gal").innerHTML=d.phase=="GALLERY"?d.arts.map(a=>"<div class='card'><b>"+a.u+"</b><br><img src='"+a.img+"'></div>").join(""):"";
}catch(e){}setTimeout(poll,1200);}poll();
</script></body></html>"""

@app.route("/bunker")
def page_bunker():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CyberBunker</title><style>
body{background:#0d1117;color:#e6edf3;font-family:monospace;margin:0;padding:10px}
.box{background:#161b22;padding:10px;border-radius:8px;margin-bottom:8px}
button,select,input,label{padding:8px;margin:2px;border-radius:6px;border:none;font-weight:bold;background:#238636;color:#fff;display:inline-block}
select,input{background:#21262d} .card{display:flex;gap:10px;background:#161b22;padding:8px;border-radius:8px;margin-bottom:6px;align-items:center}
.avc{width:70px;text-align:center} .avc img{width:60px;height:60px;border-radius:8px;object-fit:cover;background:#30363d}
.bdg{color:#ff7b00;font-size:10px;font-weight:bold}
</style></head><body>
<div style="display:flex;justify-content:space-between;margin-bottom:6px"><a href="/" style="color:#58a6ff"><- \u0425\u0430\u0431</a>
<div><button style="background:#ff7b00" onclick="post({cmd:'house'})">\u0421\u0422\u0410\u0420\u0422 \u0414\u041e\u041c</button><button style="background:#30363d" onclick="post({cmd:'new'})">\u0421\u0411\u0420\u041e\u0421</button></div></div>
<div id="dis" class="box" style="color:#ff7b72">...</div>
<div id="hbox" class="box" style="display:none;border:2px solid #ff7b00;text-align:center">
<div id="hst" style="color:#00ff9c;font-weight:bold;margin-bottom:6px">...</div>
<button style="background:#da3633" onclick="post({act:'door'})">\u0414\u0412\u0415\u0420\u042c (+12%)</button>
<button onclick="post({act:'food'})">\u0415\u0414\u0410 (+22%)</button>
<button style="background:#1f6feb" onclick="post({act:'water'})">\u0412\u041e\u0414\u0410 (+22%)</button>
<button style="background:#8957e5" onclick="post({act:'rest'})">\u041e\u0422\u0414\u042b\u0425 (+35)</button></div>
<div class="box"><label style="background:#1f6feb">+ \u0421\u0432\u043e\u0451 \u0444\u043e\u0442\u043e<input type="file" accept="image/*" style="display:none" onchange="upAv(this)"></label><br>
<select id="s0"><option value="0">\u0425\u0438\u0440\u0443\u0440\u0433</option><option value="1">\u041f\u043e\u0432\u0430\u0440</option><option value="2">\u0418\u043d\u0436\u0435\u043d\u0435\u0440</option><option value="3">\u0421\u0435\u043d\u044c\u043e\u0440 \u0412\u0430\u0439\u0431\u043a\u043e\u0434\u0435\u0440</option></select>
<select id="s1"><option value="0">\u0417\u0434\u043e\u0440\u043e\u0432</option><option value="1">\u0418\u043c\u043c\u0443\u043d\u0438\u0442\u0435\u0442</option><option value="2">\u0410\u043b\u043b\u0435\u0440\u0433\u0438\u044f</option><option value="3">\u0412\u0430\u0439\u0431\u043a\u043e\u0434-\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u043e\u0441\u0442\u044c</option></select>
<select id="s2"><option value="0">\u0410\u043f\u0442\u0435\u0447\u043a\u0430</option><option value="1">\u041a\u0430\u043d\u0438\u0441\u0442\u0440\u0430</option><option value="2">\u0422\u0443\u0448\u0451\u043d\u043a\u0430</option><option value="3">\u041d\u043e\u0443\u0442\u0431\u0443\u043a \u0441 \u0412\u0430\u0439\u0431\u043f\u0435\u0434\u0438\u0435\u0439</option></select>
<select id="s3"><option value="0">\u0413\u0435\u043d\u0435\u0440\u0430\u0442\u043e\u0440\u044b</option><option value="1">\u041b\u0435\u0441</option><option value="2">\u041f\u043e\u043c\u043e\u0449\u044c</option><option value="3">\u041f\u0440\u043e\u043c\u043f\u0442-\u0438\u043d\u0436\u0438\u043d\u0438\u0440\u0438\u043d\u0433</option></select>
<button style="background:#8957e5" onclick="saveP()">\u041f\u0420\u0418\u041c\u0415\u041d\u0418\u0422\u042c</button><br>
\u041e\u0442\u043a\u0440\u044b\u0442\u044c: <button onclick="post({op:0})">\u041f\u0440\u043e\u0444</button><button onclick="post({op:1})">\u0417\u0434\u043e\u0440</button><button onclick="post({op:2})">\u0411\u0430\u0433\u0430\u0436</button><button onclick="post({op:3})">\u0425\u043e\u0431\u0431\u0438</button></div>
<div id="list"></div>
<div class="box"><div id="chat" style="max-height:110px;overflow-y:auto;font-size:12px;margin-bottom:4px"></div>
<input id="cm" placeholder="\u0427\u0430\u0442..."><button onclick="sndM()">OK</button></div>
<script>
let u=localStorage.getItem("vh_u")||prompt("\u041d\u0438\u043a:","Gleb")||"Gleb";localStorage.setItem("vh_u",u);
const P=[["\u0425\u0438\u0440\u0443\u0440\u0433","\u041f\u043e\u0432\u0430\u0440","\u0418\u043d\u0436\u0435\u043d\u0435\u0440","\u0421\u0435\u043d\u044c\u043e\u0440 \u0412\u0430\u0439\u0431\u043a\u043e\u0434\u0435\u0440"],["\u0417\u0434\u043e\u0440\u043e\u0432","\u0418\u043c\u043c\u0443\u043d\u0438\u0442\u0435\u0442","\u0410\u043b\u043b\u0435\u0440\u0433\u0438\u044f","\u0412\u0430\u0439\u0431\u043a\u043e\u0434-\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u043e\u0441\u0442\u044c"],["\u0410\u043f\u0442\u0435\u0447\u043a\u0430","\u041a\u0430\u043d\u0438\u0441\u0442\u0440\u0430","\u0422\u0443\u0448\u0451\u043d\u043a\u0430","\u041d\u043e\u0443\u0442\u0431\u0443\u043a \u0441 \u0412\u0430\u0439\u0431\u043f\u0435\u0434\u0438\u0435\u0439"],["\u0413\u0435\u043d\u0435\u0440\u0430\u0442\u043e\u0440\u044b","\u041b\u0435\u0441","\u041f\u043e\u043c\u043e\u0449\u044c","\u041f\u0440\u043e\u043c\u043f\u0442-\u0438\u043d\u0436\u0438\u043d\u0438\u0440\u0438\u043d\u0433"]];
function post(b){b.u=u;fetch("/api/bunker",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});}
function saveP(){post({picks:[0,1,2,3].map(i=>+document.getElementById("s"+i).value)});}
function sndM(){let el=document.getElementById("cm");if(el.value){post({msg:el.value});el.value="";}}
function upAv(el){let f=el.files[0];if(!f)return;let r=new FileReader();r.onload=e=>{let im=new Image();im.onload=()=>{let c=document.createElement("canvas");c.width=120;c.height=120;c.getContext("2d").drawImage(im,0,0,120,120);post({av:c.toDataURL("image/jpeg",0.7)});};im.src=e.target.result;};r.readAsDataURL(f);}
async function poll(){try{let r=await fetch("/api/bunker");let d=await r.json();document.getElementById("dis").innerText=d.disaster;
document.getElementById("hbox").style.display=d.house?"block":"none";
if(d.house){let me=d.players[u]||{stam:100};document.getElementById("hst").innerText="\u0412\u0420\u0415\u041c\u042f: "+d.sec+"\u0441 | \u0414\u0412\u0415\u0420\u042c:"+d.door+"% \u0415\u0414\u0410:"+d.food+"% \u0412\u041e\u0414\u0410:"+d.water+"% | \u0421\u0422\u0410\u041c\u0418\u041d\u0410:"+me.stam+"%";}
document.getElementById("list").innerHTML=Object.entries(d.players).map(([k,p])=>{let vb=p.picks.every(x=>x==3);let src=vb?"/egg.webp":(p.av||"/egg.webp");
let c=[0,1,2,3].map(i=>p.open[i]?P[i][p.picks[i]]:"???").join(" | ");
return "<div class='card'><div class='avc'><img src='"+src+"'>"+(vb?"<div class='bdg'>\u0441\u044a\u0435\u043b \u0432\u0441\u0435 \u043b\u0438\u043c\u0438\u0442\u044b</div>":"")+"</div><div><b>"+k+"</b><br>"+c+"</div></div>";}).join("");
document.getElementById("chat").innerHTML=d.chat.map(x=>"<div>"+x+"</div>").join("");
}catch(e){}setTimeout(poll,1100);}poll();
</script></body></html>"""

@app.route("/craft")
def page_craft():
    return '''<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>VibeCraft 3D</title><style>
body{margin:0;overflow:hidden;background:#87ceeb;font-family:monospace;user-select:none}
#ui{position:fixed;top:8px;left:8px;right:8px;display:flex;justify-content:space-between;color:#fff;text-shadow:1px 1px #000;font-weight:bold;z-index:9}
#aim{position:fixed;top:50%;left:50%;width:14px;height:14px;margin:-7px;border:2px solid rgba(255,255,255,0.8);border-radius:50%;pointer-events:none;z-index:9}
.pad{position:fixed;bottom:14px;left:14px;display:grid;grid-template-columns:repeat(3,48px);gap:5px;z-index:9}
.pad button,.act button{height:48px;background:rgba(20,20,20,0.65);color:#fff;border:1px solid #fff;border-radius:10px;font-weight:bold}
.act{position:fixed;bottom:14px;right:14px;display:flex;flex-direction:column;gap:6px;z-index:9}
</style>
<script src="/static/three.min.js"></script>
</head><body>
<div id="ui"><a href="/" style="color:#ff0;text-decoration:none"><- Хаб</a><span id="mat">Блок: КАМЕНЬ</span></div>
<div id="aim"></div>
<div class="pad"><div></div><button ontouchstart="k.w=1" ontouchend="k.w=0" onmousedown="k.w=1" onmouseup="k.w=0">W</button><div></div>
<button ontouchstart="k.a=1" ontouchend="k.a=0" onmousedown="k.a=1" onmouseup="k.a=0">A</button>
<button ontouchstart="k.s=1" ontouchend="k.s=0" onmousedown="k.s=1" onmouseup="k.s=0">S</button>
<button ontouchstart="k.d=1" ontouchend="k.d=0" onmousedown="k.d=1" onmouseup="k.d=0">D</button></div>
<div class="act"><button onclick="nextMat()">БЛОК</button><button style="background:#1f6feb" onclick="jump()">ПРЫЖОК</button><button style="background:#238636" onclick="putBlk()">СТАВИТЬ</button><button style="background:#da3633" onclick="delBlk()">ЛОМАТЬ</button></div>
<script>
let u=localStorage.getItem("vh_u")||prompt("\u041d\u0438\u043a:","Gleb")||"Gleb";localStorage.setItem("vh_u",u);
const sc=new THREE.Scene();sc.background=new THREE.Color(0x87ceeb);sc.fog=new THREE.Fog(0x87ceeb,10,35);
const cam=new THREE.PerspectiveCamera(75,innerWidth/innerHeight,0.1,100);cam.position.set(0,2.2,4);
const ren=new THREE.WebGLRenderer({antialias:true});ren.setSize(innerWidth,innerHeight);document.body.appendChild(ren.domElement);
sc.add(new THREE.AmbientLight(0xffffff,0.75));const sun=new THREE.DirectionalLight(0xffffff,0.6);sun.position.set(8,15,10);sc.add(sun);
const geo=new THREE.BoxGeometry(1,1,1),edges=new THREE.EdgesGeometry(geo);
const mats={grass:new THREE.MeshLambertMaterial({color:0x4caf50}),stone:new THREE.MeshLambertMaterial({color:0x8b949e}),wood:new THREE.MeshLambertMaterial({color:0x8d5524}),diamond:new THREE.MeshLambertMaterial({color:0x00e5ff})};
const mKeys=["stone","wood","diamond","grass"],mNames=["\u041a\u0410\u041c\u0415\u041d\u042c","\u0414\u0415\u0420\u0415\u0412\u041e","\u0410\u041b\u041c\u0410\u0417","\u0422\u0420\u0410\u0412\u0410"];
let mi=0,yaw=0,pitch=0,vy=0,k={w:0,a:0,s:0,d:0},meshes={},avatars={};
function nextMat(){mi=(mi+1)%4;document.getElementById("mat").innerText="\u0411\u043b\u043e\u043a: "+mNames[mi];}
function jump(){if(vy==0)vy=0.18;}
let lx=0,ly=0,drag=false;
ren.domElement.onmousedown=ren.domElement.ontouchstart=e=>{drag=true;let t=e.touches?e.touches[0]:e;lx=t.clientX;ly=t.clientY;};
window.onmouseup=window.ontouchend=()=>{drag=false;};
window.onmousemove=window.ontouchmove=e=>{if(!drag)return;let t=e.touches?e.touches[0]:e;yaw-=(t.clientX-lx)*0.007;pitch=Math.max(-1.3,Math.min(1.3,pitch-(t.clientY-ly)*0.007));lx=t.clientX;ly=t.clientY;};
const ray=new THREE.Raycaster();
function putBlk(){ray.setFromCamera({x:0,y:0},cam);let h=ray.intersectObjects(Object.values(meshes));if(h.length){let p=h[0].object.position.clone().add(h[0].face.normal);sync({blk:Math.round(p.x)+","+Math.round(p.y)+","+Math.round(p.z),mat:mKeys[mi]});}}
function delBlk(){ray.setFromCamera({x:0,y:0},cam);let h=ray.intersectObjects(Object.values(meshes));if(h.length){let p=h[0].object.position;if(p.y>0)sync({blk:Math.round(p.x)+","+Math.round(p.y)+","+Math.round(p.z),mat:"air"});}}
function sync(ex){ex.u=u;ex.x=+cam.position.x.toFixed(1);ex.y=+cam.position.y.toFixed(1);ex.z=+cam.position.z.toFixed(1);fetch("/api/craft",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(ex)});}
async function poll(){try{let r=await fetch("/api/craft");let d=await r.json();
for(let id in meshes)if(!d.blocks[id]){sc.remove(meshes[id]);delete meshes[id];}
for(let id in d.blocks)if(!meshes[id]){let[x,y,z]=id.split(",").map(Number);let m=new THREE.Mesh(geo,mats[d.blocks[id]]||mats.stone);m.position.set(x,y,z);m.add(new THREE.LineSegments(edges,new THREE.LineBasicMaterial({color:0x222222})));sc.add(m);meshes[id]=m;}
for(let n in avatars)if(!d.players[n]||n==u){sc.remove(avatars[n]);delete avatars[n];}
for(let n in d.players)if(n!=u){let p=d.players[n];if(!avatars[n]){let av=new THREE.Mesh(new THREE.BoxGeometry(0.6,1.6,0.6),new THREE.MeshLambertMaterial({color:0xff3333}));sc.add(av);avatars[n]=av;}avatars[n].position.set(p.x,p.y-0.5,p.z);}
}catch(e){}setTimeout(poll,300);}poll();setInterval(()=>sync({}),500);
function anim(){requestAnimationFrame(anim);cam.rotation.order="YXZ";cam.rotation.y=yaw;cam.rotation.x=pitch;
let sp=0.09,fw=new THREE.Vector3(-Math.sin(yaw),0,-Math.cos(yaw)),rt=new THREE.Vector3(Math.cos(yaw),0,-Math.sin(yaw));
let np=cam.position.clone();
if(k.w)np.addScaledVector(fw,sp);if(k.s)np.addScaledVector(fw,-sp);if(k.d)np.addScaledVector(rt,sp);if(k.a)np.addScaledVector(rt,-sp);
let bx=Math.round(np.x),bz=Math.round(np.z),by=Math.floor(cam.position.y-1.2);
if(!meshes[bx+","+by+","+bz] && !meshes[bx+","+(by+1)+","+bz]){cam.position.x=np.x;cam.position.z=np.z;}
cam.position.y+=vy;let fl=2.2;for(let y=1;y<8;y++)if(meshes[Math.round(cam.position.x)+","+y+","+Math.round(cam.position.z)])fl=y+2.2;if(cam.position.y>fl)vy-=0.01;else{cam.position.y=fl;vy=0;}
ren.render(sc,cam);}anim();
</script></body></html>'''

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
