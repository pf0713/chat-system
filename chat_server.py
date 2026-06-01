"""
手机扫码 → 网页聊天 → Claude Code
只要手机和电脑连同一个 WiFi，扫码即用，无需任何外部服务
"""

import socket
import subprocess
import threading
import sys
import os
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
const chat = document.getElementById('chat');
const inp = document.getElementById('msg');
let loadingEl = null;

function scroll() { chat.scrollTop = chat.scrollHeight; }

function addMsg(role, text) {
  if (loadingEl) { loadingEl.remove(); loadingEl = null; }
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  const now = new Date();
  div.innerHTML = text + '<div class="time">' + now.toLocaleTimeString() + '</div>';
  chat.appendChild(div);
  scroll();
}

function showLoading() {
  loadingEl = document.createElement('div');
  loadingEl.className = 'loading';
  loadingEl.textContent = '思考中...';
  chat.appendChild(loadingEl);
  scroll();
}

async function send() {
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  addMsg('user', text);
  showLoading();
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: text})
    });
    const data = await res.json();
    addMsg('claude', data.reply);
  } catch(e) {
    addMsg('claude', '错误: ' + e.message);
  }
}

inp.addEventListener('keydown', e => { if (e.key==='Enter') send(); });
scroll();
</script>
</body>
</html>"""


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.254.254.254", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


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
        reply = "(找不到 claude 命令)"
    except Exception as e:
        reply = f"(错误: {e})"
    return jsonify({"reply": reply})


if __name__ == "__main__":
    ip = get_local_ip()
    port = 5000
    url = f"http://{ip}:{port}"

    print()
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.print_ascii()
    except ImportError:
        pass

    print(f"\n  手机扫码访问: {url}")
    print(f"  (确保手机和电脑连同一个 WiFi)")
    print(f"  按 Ctrl+C 退出\n")
    app.run(host="0.0.0.0", port=port, debug=False)
