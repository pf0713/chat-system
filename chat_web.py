"""
手机扫码 → 网页聊天 → Claude Code
同一 WiFi 下直接用，无需任何外部服务
"""
import socket, subprocess, json, sys, os, qrcode
from flask import Flask, request

app = Flask(__name__)

HTML = r"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Claude</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,sans-serif;background:#1a1a2e;height:100dvh;display:flex;flex-direction:column}
header{background:#16213e;color:#e94560;padding:14px;text-align:center;font-size:16px;font-weight:600;border-bottom:1px solid #0f3460}
#chat{flex:1;overflow-y:auto;padding:16px 12px;display:flex;flex-direction:column;gap:10px}
.msg{max-width:88%;padding:12px 16px;border-radius:18px;line-height:1.6;font-size:15px;word-break:break-word;animation:in .25s}
.msg.user{align-self:flex-end;background:#e94560;color:#fff;border-bottom-right-radius:6px}
.msg.claude{align-self:flex-start;background:#0f3460;color:#eee;border-bottom-left-radius:6px;white-space:pre-wrap}
.msg .time{font-size:10px;opacity:.5;margin-top:4px}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
#bar{display:flex;padding:10px 12px 16px;gap:8px;background:#16213e;border-top:1px solid #0f3460}
#bar input{flex:1;padding:12px 16px;border-radius:24px;border:none;font-size:15px;background:#1a1a2e;color:#eee;outline:none}
#bar button{background:#e94560;color:#fff;border:none;border-radius:24px;padding:12px 20px;font-size:15px;font-weight:600;cursor:pointer}
.loading{align-self:flex-start;padding:12px 16px;background:#0f3460;border-radius:18px;color:#999;font-size:14px}
</style>
</head>
<body>
<header>Claude</header>
<div id="chat"></div>
<div id="bar">
  <input id="msg" placeholder="输入..." autofocus>
  <button onclick="send()">发送</button>
</div>
<script>
const chat=document.getElementById('chat'),inp=document.getElementById('msg');
let loading=null;
function scroll(){chat.scrollTop=chat.scrollHeight}
function add(role,text){
  if(loading){loading.remove();loading=null}
  const d=document.createElement('div');
  d.className='msg '+role;
  d.innerHTML=text+'<div class="time">'+new Date().toLocaleTimeString()+'</div>';
  chat.appendChild(d);scroll();
}
function wait(){
  loading=document.createElement('div');
  loading.className='loading';loading.textContent='思考中...';
  chat.appendChild(loading);scroll();
}
async function send(){
  const t=inp.value.trim();if(!t)return;
  inp.value='';add('user',t);wait();
  try{
    const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:t})});
    add('claude',(await r.json()).reply);
  }catch(e){add('claude','错误: '+e.message)}
}
inp.addEventListener('keydown',e=>{if(e.key==='Enter')send()});
scroll();
</script>
</body>
</html>"""


@app.route("/")
def index():
    return HTML


@app.route("/chat", methods=["POST"])
def chat():
    msg = request.json.get("message", "")
    try:
        r = subprocess.run(
            ["claude", "-p", msg], capture_output=True, text=True, timeout=180,
            cwd=r"C:\Users\86151\Desktop\CC实验",
        )
        reply = (r.stdout or r.stderr or "").strip() or "(无输出)"
    except subprocess.TimeoutExpired:
        reply = "(超时)"
    except FileNotFoundError:
        reply = "(claude未安装)"
    return jsonify({"reply": reply})


if __name__ == "__main__":
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.254.254.254", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    url = f"http://{ip}:5000"
    img = qrcode.make(url)
    p = r"C:\Users\86151\Desktop\CC实验\chat_qr.png"
    img.save(p)
    os.startfile(p) if os.name == "nt" else None
    print(f"\n  {url}")
    print(f"  手机连同一WiFi扫码即可\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
