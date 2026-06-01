"""
手机扫码 → 远程聊天 → Claude Code
自动启动 ngrok 公网隧道 + 聊天页面
"""

import socket
import subprocess
import threading
import time
import json
import sys
import os
import qrcode
from flask import Flask, request, jsonify

app = Flask(__name__)

HTML = r"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Claude Chat</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#1a1a2e;height:100dvh;display:flex;flex-direction:column}
header{background:#16213e;color:#e94560;padding:14px 20px;text-align:center;font-size:16px;font-weight:600;letter-spacing:1px;border-bottom:1px solid #0f3460}
#chat{flex:1;overflow-y:auto;padding:16px 12px;display:flex;flex-direction:column;gap:10px}
.msg{max-width:90%;padding:12px 16px;border-radius:18px;line-height:1.6;font-size:15px;word-break:break-word;animation:in .25s ease}
.msg.user{align-self:flex-end;background:#e94560;color:#fff;border-bottom-right-radius:6px}
.msg.claude{align-self:flex-start;background:#0f3460;color:#eee;border-bottom-left-radius:6px;white-space:pre-wrap}
.msg .time{font-size:10px;opacity:.5;margin-top:4px}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
#input-area{display:flex;padding:10px 12px 16px;gap:8px;background:#16213e;border-top:1px solid #0f3460}
#input-area input{flex:1;padding:12px 16px;border-radius:24px;border:none;font-size:15px;background:#1a1a2e;color:#eee;outline:none}
#input-area button{background:#e94560;color:#fff;border:none;border-radius:24px;padding:12px 20px;font-size:15px;font-weight:600;cursor:pointer}
#input-area button:active{opacity:.7}
.loading{align-self:flex-start;padding:12px 16px;background:#0f3460;border-radius:18px;color:#999;font-size:14px}
</style>
</head>
<body>
<header>Claude Chat</header>
<div id="chat"></div>
<div id="input-area">
  <input id="msg" placeholder="输入消息..." autofocus>
  <button onclick="send()">发送</button>
</div>
<script>
const chat=document.getElementById('chat');
const inp=document.getElementById('msg');
let loadingEl=null;
function scroll(){chat.scrollTop=chat.scrollHeight;}
function addMsg(role,text){
  if(loadingEl){loadingEl.remove();loadingEl=null;}
  const div=document.createElement('div');
  div.className='msg '+role;
  div.innerHTML=text+'<div class="time">'+new Date().toLocaleTimeString()+'</div>';
  chat.appendChild(div);scroll();
}
function showLoading(){
  loadingEl=document.createElement('div');
  loadingEl.className='loading';
  loadingEl.textContent='思考中...';
  chat.appendChild(loadingEl);scroll();
}
async function send(){
  const text=inp.value.trim();
  if(!text)return;
  inp.value='';addMsg('user',text);showLoading();
  try{
    const res=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
    addMsg('claude',(await res.json()).reply);
  }catch(e){addMsg('claude','错误: '+e.message);}
}
inp.addEventListener('keydown',e=>{if(e.key==='Enter')send();});
scroll();
</script>
</body>
</html>"""


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.254.254.254", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def find_ngrok():
    """查找 ngrok 路径"""
    for p in [
        r"C:\Users\86151\Desktop\CC实验\ngrok.exe",
        r"C:\Users\86151\ngrok.exe",
        "ngrok.exe",
    ]:
        if os.path.exists(p):
            return p
    return None


def get_ngrok_url():
    """从 ngrok API 获取公网 URL"""
    try:
        import requests
        r = requests.get("http://127.0.0.1:4040/api/tunnels", timeout=2)
        for t in r.json().get("tunnels", []):
            if t["proto"] == "https":
                return t["public_url"]
        for t in r.json().get("tunnels", []):
            return t["public_url"]
    except Exception:
        return None


@app.route("/")
def index():
    return HTML


@app.route("/chat", methods=["POST"])
def chat():
    msg = request.json.get("message", "")
    try:
        result = subprocess.run(
            ["claude", "-p", msg],
            capture_output=True, text=True, timeout=180,
            cwd=r"C:\Users\86151\Desktop\CC实验",
        )
        reply = (result.stdout or result.stderr or "").strip() or "(无输出)"
    except subprocess.TimeoutExpired:
        reply = "(超时)"
    except FileNotFoundError:
        reply = "(找不到 claude)"
    except Exception as e:
        reply = f"(错误: {e})"
    return jsonify({"reply": reply})


def wait_and_show_qr():
    """等待 ngrok 就绪，生成二维码"""
    print("等待 ngrok 隧道...")
    for _ in range(15):
        url = get_ngrok_url()
        if url:
            print(f"\n公网地址: {url}")
            # 生成二维码图片
            img = qrcode.make(url)
            img.save(r"C:\Users\86151\Desktop\CC实验\chat_qr.png")
            print("二维码已保存: chat_qr.png\n")
            # 尝试打开
            try:
                os.startfile(r"C:\Users\86151\Desktop\CC实验\chat_qr.png")
            except Exception:
                pass
            return url
        time.sleep(1)
    # 没等到 ngrok，回退到局域网
    ip = get_local_ip()
    url = f"http://{ip}:5000"
    print(f"\n未检测到 ngrok，使用局域网: {url}")
    print("(手机需连同一 WiFi)")
    img = qrcode.make(url)
    img.save(r"C:\Users\86151\Desktop\CC实验\chat_qr.png")
    try:
        os.startfile(r"C:\Users\86151\Desktop\CC实验\chat_qr.png")
    except Exception:
        pass
    return url


if __name__ == "__main__":
    os.chdir(r"C:\Users\86151\Desktop\CC实验")

    # 先检查 ngrok 是否已在运行
    url = get_ngrok_url()
    if url:
        print(f"ngrok 已运行: {url}")
    else:
        ngrok_path = find_ngrok()
        if ngrok_path:
            print(f"启动 ngrok: {ngrok_path}")
            subprocess.Popen(
                [ngrok_path, "http", "5000"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            print("未找到 ngrok.exe，请下载放到桌面 CC实验 文件夹")
            print("下载: https://ngrok.com/download")
            print("仅局域网模式运行中...")

    # 后台等 ngrok 就绪后生成二维码
    threading.Thread(target=wait_and_show_qr, daemon=True).start()

    print("\n启动服务 http://0.0.0.0:5000 ...")
    app.run(host="0.0.0.0", port=5000, debug=False)
