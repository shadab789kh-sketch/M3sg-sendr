
import os
import time
from collections import defaultdict, deque

from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-secret"
)

socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins=[]
)

users = {}
message_times = defaultdict(deque)

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relationship Server</title>
<style>
*{box-sizing:border-box}
body{
  margin:0;background:#090d18;color:white;
  font-family:Arial,sans-serif;
}
header{
  padding:18px;text-align:center;
  background:#121a2b;border-bottom:1px solid #29334b;
  font-size:22px;font-weight:bold;color:#55d6ff;
}
.container{max-width:700px;margin:20px auto;padding:12px}
#login{
  display:flex;gap:8px;margin-bottom:15px;
}
input,button{
  padding:13px;border:0;border-radius:8px;font-size:15px;
}
input{background:#1b263b;color:white;flex:1;min-width:0}
button{
  background:#00a8e8;color:white;font-weight:bold;
  cursor:pointer;
}
#status{color:#9eacc5;margin:10px 0}
#messages{
  height:55vh;overflow-y:auto;
  background:#111a2b;border:1px solid #26334b;
  border-radius:12px;padding:12px;
}
.msg{
  background:#1b2940;padding:10px;margin:8px 0;
  border-radius:9px;overflow-wrap:anywhere;
}
.name{color:#5bdcff;font-weight:bold}
.time{color:#8b9bb5;font-size:11px;float:right}
#send{display:flex;gap:8px;margin-top:12px}
#send input{flex:1}
small{color:#8b9bb5}
</style>
</head>
<body>
<header>★ RELATIONSHIP SERVER ★</header>
<div class="container">
  <div id="login">
    <input id="nickname" maxlength="20"
      placeholder="Enter your nickname">
    <button onclick="connectChat()">JOIN</button>
  </div>
  <div id="status">Not connected</div>
  <div id="messages"></div>
  <form id="send">
    <input id="message" maxlength="500"
      placeholder="Type a message..." autocomplete="off">
    <button>SEND</button>
  </form>
  <p><small>Live chat server</small></p>
</div>

<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<script>
let socket = null;
let joined = false;

function connectChat(){
  const name = document.getElementById("nickname").value.trim();
  if(!name){
    alert("Enter your nickname");
    return;
  }

  if(socket) socket.disconnect();

  socket = io();
  socket.on("connect", () => {
    socket.emit("join", {name:name});
  });

  socket.on("joined", data => {
    joined = true;
    document.getElementById("status").textContent =
      "Connected as " + data.name;
  });

  socket.on("chat_message", data => {
    const box = document.getElementById("messages");
    const item = document.createElement("div");
    item.className = "msg";

    const name = document.createElement("span");
    name.className = "name";
    name.textContent = data.name + ": ";

    const text = document.createElement("span");
    text.textContent = data.message;

    const time = document.createElement("span");
    time.className = "time";
    time.textContent = data.time;

    item.append(name, text, time);
    box.appendChild(item);
    box.scrollTop = box.scrollHeight;
  });

  socket.on("disconnect", () => {
    joined = false;
    document.getElementById("status").textContent =
      "Disconnected";
  });

  socket.on("error_message", data => alert(data.message));
}

document.getElementById("send").addEventListener("submit", e => {
  e.preventDefault();

  const input = document.getElementById("message");
  const message = input.value.trim();

  if(socket && joined && message){
    socket.emit("send_message", {message:message});
    input.value = "";
  }
});
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@socketio.on("join")
def join(data):
    name = str(data.get("name", "Guest")).strip()
    name = name[:20]

    if not name:
        name = "Guest"

    users[request_sid()] = name

    emit("joined", {"name": name})

    socketio.emit("chat_message", {
        "name": "SERVER",
        "message": name + " joined the chat",
        "time": time.strftime("%H:%M")
    })

def request_sid():
    from flask import request
    return request.sid

@socketio.on("send_message")
def send_message(data):
    sid = request_sid()

    if sid not in users:
        emit("error_message", {"message": "Join first"})
        return

    now = time.time()
    times = message_times[sid]

    while times and now - times[0] > 10:
        times.popleft()

    if len(times) >= 8:
        emit("error_message", {
            "message": "Please wait before sending more messages"
        })
        return

    message = str(data.get("message", "")).strip()[:500]

    if not message:
        return

    times.append(now)

    socketio.emit("chat_message", {
        "name": users[sid],
        "message": message,
        "time": time.strftime("%H:%M")
    })

@socketio.on("disconnect")
def disconnect():
    sid = request_sid()
    name = users.pop(sid, None)
    message_times.pop(sid, None)

    if name:
        socketio.emit("chat_message", {
            "name": "SERVER",
            "message": name + " left the chat",
            "time": time.strftime("%H:%M")
        })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    socketio.run(
        app,
        host="0.0.0.0",
        port=port,
        allow_unsafe_werkzeug=True
    )
