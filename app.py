
import os
import re
import time
from collections import defaultdict, deque

from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-secret"
)

socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins=[]
)

# Connected users
users = {}

# Room members
room_members = defaultdict(set)

# Message rate limit
message_times = defaultdict(deque)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
 content="width=device-width, initial-scale=1">
<title>Private relationship Server</title>

<style>
*{box-sizing:border-box}
body{
 margin:0;background:#090d18;color:white;
 font-family:Arial,sans-serif
}
header{
 padding:18px;text-align:center;
 background:#121a2b;color:#55d6ff;
 font-size:22px;font-weight:bold
}
.container{max-width:700px;margin:20px auto;padding:12px}
input,button{
 padding:13px;border:0;border-radius:8px;
 font-size:15px
}
input{
 background:#1b263b;color:white;
 width:100%;margin-bottom:8px
}
button{
 background:#00a8e8;color:white;
 font-weight:bold;cursor:pointer
}
#join{
 background:#111a2b;padding:15px;
 border-radius:12px;margin-bottom:15px
}
#status{color:#9eacc5;margin:12px 0}
#messages{
 height:50vh;overflow-y:auto;
 background:#111a2b;border:1px solid #26334b;
 border-radius:12px;padding:12px
}
.msg{
 background:#1b2940;padding:10px;
 margin:8px 0;border-radius:9px;
 overflow-wrap:anywhere
}
.name{color:#5bdcff;font-weight:bold}
.time{color:#8b9bb5;font-size:11px;float:right}
#send{display:flex;gap:8px;margin-top:12px}
#send input{flex:1;margin:0;min-width:0}
small{color:#8b9bb5}
</style>
</head>

<body>
<header>★ PRIVATE RELATIONSHIP SERVER ★</header>

<div class="container">

<div id="join">
 <input id="nickname" maxlength="20"
  placeholder="Your nickname">

 <input id="roomcode" maxlength="24"
  placeholder="Private Room Code">

 <button onclick="connectChat()">JOIN PRIVATE ROOM</button>
</div>

<div id="status">Not connected</div>

<div id="messages"></div>

<form id="send">
 <input id="message" maxlength="500"
  placeholder="Type a private message..."
  autocomplete="off">
 <button>SEND</button>
</form>

<p><small>
Same room code = same private chat.
Maximum 2 people per room.
</small></p>

</div>

<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>

<script>
let socket = null;
let joined = false;

function connectChat(){
 const name = document.getElementById("nickname").value.trim();
 const code = document.getElementById("roomcode").value.trim();

 if(!name || !code){
  alert("Enter nickname and room code");
  return;
 }

 if(socket) socket.disconnect();

 document.getElementById("messages").innerHTML = "";
 joined = false;

 socket = io();

 socket.on("connect",()=>{
  socket.emit("join_private",{
   name:name,
   room:code
  });
 });

 socket.on("joined",data=>{
  joined = true;
  document.getElementById("status").textContent =
   "Private Room: " + data.room +
   " | Users: " + data.users + "/2";
 });

 socket.on("chat_message",data=>{
  const box = document.getElementById("messages");
  const item = document.createElement("div");
  item.className = "msg";

  const name = document.createElement("span");
  name.className = "name";
  name.textContent = data.name + ": ";

  const message = document.createElement("span");
  message.textContent = data.message;

  const time = document.createElement("span");
  time.className = "time";
  time.textContent = data.time;

  item.append(name,message,time);
  box.appendChild(item);
  box.scrollTop = box.scrollHeight;
 });

 socket.on("error_message",data=>{
  alert(data.message);
 });

 socket.on("room_update",data=>{
  document.getElementById("status").textContent =
   "Private Room: " + data.room +
   " | Users: " + data.users + "/2";
 });

 socket.on("disconnect",()=>{
  joined = false;
  document.getElementById("status").textContent =
   "Disconnected";
 });
}

document.getElementById("send").addEventListener("submit",e=>{
 e.preventDefault();

 const input = document.getElementById("message");
 const message = input.value.trim();

 if(socket && joined && message){
  socket.emit("send_private_message",{
   message:message
  });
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


@socketio.on("join_private")
def join_private(data):
    sid = request.sid

    name = str(data.get("name", "Guest")).strip()[:20]
    room = str(data.get("room", "")).strip().upper()

    # Allow safe room codes only
    if not re.fullmatch(r"[A-Z0-9_-]{3,24}", room):
        emit("error_message", {
            "message": "Room code must be 3-24 letters or numbers"
        })
        return

    if not name:
        name = "Guest"

    members = room_members[room]

    # Only two users per private room
    if sid not in members and len(members) >= 2:
        emit("error_message", {
            "message": "This private room is full"
        })
        return

    users[sid] = {
        "name": name,
        "room": room
    }

    members.add(sid)
    join_room(room)

    emit("joined", {
        "name": name,
        "room": room,
        "users": len(members)
    })

    socketio.emit("chat_message", {
        "name": "SERVER",
        "message": name + " joined the private room",
        "time": time.strftime("%H:%M")
    }, to=room)

    socketio.emit("room_update", {
        "room": room,
        "users": len(members)
    }, to=room)


@socketio.on("send_private_message")
def send_private_message(data):
    sid = request.sid

    if sid not in users:
        emit("error_message", {
            "message": "Join a private room first"
        })
        return

    info = users[sid]
    room = info["room"]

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

    # Send ONLY to this private room
    socketio.emit("chat_message", {
        "name": info["name"],
        "message": message,
        "time": time.strftime("%H:%M")
    }, to=room)


@socketio.on("disconnect")
def disconnect():
    sid = request.sid

    info = users.pop(sid, None)
    message_times.pop(sid, None)

    if not info:
        return

    room = info["room"]
    name = info["name"]

    members = room_members.get(room)

    if members:
        members.discard(sid)

        leave_room(room)

        socketio.emit("chat_message", {
            "name": "SERVER",
            "message": name + " left the private room",
            "time": time.strftime("%H:%M")
        }, to=room)

        socketio.emit("room_update", {
            "room": room,
            "users": len(members)
        }, to=room)

        if not members:
            room_members.pop(room, None)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))

    socketio.run(
        app,
        host="0.0.0.0",
        port=port,
        allow_unsafe_werkzeug=True
    )
