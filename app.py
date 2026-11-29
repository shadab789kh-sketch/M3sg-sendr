
import os
import time
from collections import defaultdict, deque

from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-secret-key"
)

socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins=[]
)

MAX_USERS_PER_ROOM = 5
TOTAL_ROOMS = 10

users = {}
room_members = defaultdict(set)
message_times = defaultdict(deque)

ROOM_COLORS = {
    "1": "#ff5252",
    "2": "#448aff",
    "3": "#00c853",
    "4": "#d500f9",
    "5": "#ff9100",
    "6": "#00e5ff",
    "7": "#ff4081",
    "8": "#ffd600",
    "9": "#1de9b6",
    "10": "#7c4dff"
}

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
 content="width=device-width, initial-scale=1">

<title>Private Convo Server</title>

<style>
*{
 box-sizing:border-box;
}

body{
 margin:0;
 background:#090d18;
 color:white;
 font-family:Arial,sans-serif;
 --room-color:#55d6ff;
}

header{
 padding:18px;
 text-align:center;
 background:#121a2b;
 color:var(--room-color);
 font-size:22px;
 font-weight:bold;
 border-bottom:2px solid var(--room-color);
}

.container{
 max-width:700px;
 margin:20px auto;
 padding:12px;
}

#join{
 background:#111a2b;
 padding:15px;
 border-radius:12px;
 margin-bottom:15px;
 border:1px solid #26334b;
}

input,select,button{
 padding:13px;
 border:0;
 border-radius:8px;
 font-size:15px;
}

input,select{
 width:100%;
 margin-bottom:8px;
 background:#1b263b;
 color:white;
}

button{
 background:var(--room-color);
 color:#090d18;
 font-weight:bold;
 cursor:pointer;
}

#join button{
 width:100%;
}

#status{
 color:var(--room-color);
 margin:12px 0;
 font-weight:bold;
}

#messages{
 height:50vh;
 min-height:250px;
 overflow-y:auto;
 background:#111a2b;
 border:1px solid var(--room-color);
 border-radius:12px;
 padding:12px;
}

.msg{
 background:#1b2940;
 padding:10px;
 margin:8px 0;
 border-radius:9px;
 border-left:3px solid var(--room-color);
 overflow-wrap:anywhere;
}

.name{
 color:var(--room-color);
 font-weight:bold;
}

.time{
 color:#8b9bb5;
 font-size:11px;
 float:right;
 margin-left:8px;
}

#send{
 display:flex;
 gap:8px;
 margin-top:12px;
}

#send input{
 flex:1;
 margin:0;
 min-width:0;
}

#send button{
 min-width:75px;
}

small{
 color:#8b9bb5;
}

@media(max-width:480px){
 header{font-size:19px}
 .container{margin:10px auto}
 #messages{height:55vh}
}
</style>
</head>

<body>

<header>★ PRIVATE CONVO SERVER ★</header>

<div class="container">

<div id="join">

<input id="nickname"
 maxlength="20"
 placeholder="Enter your nickname">

<select id="roomcode">
 <option value="1">🔴 Room 1</option>
 <option value="2">🔵 Room 2</option>
 <option value="3">🟢 Room 3</option>
 <option value="4">🟣 Room 4</option>
 <option value="5">🟠 Room 5</option>
 <option value="6">🩵 Room 6</option>
 <option value="7">💗 Room 7</option>
 <option value="8">🟡 Room 8</option>
 <option value="9">🟢 Room 9</option>
 <option value="10">💜 Room 10</option>
</select>

<button onclick="connectChat()">
JOIN ROOM
</button>

</div>

<div id="status">Not connected</div>

<div id="messages"></div>

<form id="send">
 <input id="message"
  maxlength="500"
  placeholder="Type a message..."
  autocomplete="off">

 <button type="submit">SEND</button>
</form>

<p>
<small>
10 rooms available | Maximum 5 users per room
</small>
</p>

</div>

<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>

<script>
let socket = null;
let joined = false;

function connectChat(){

 const name = document.getElementById("nickname")
  .value.trim();

 const room = document.getElementById("roomcode")
  .value;

 if(!name){
  alert("Please enter your nickname");
  return;
 }

 if(socket){
  socket.disconnect();
 }

 joined = false;

 document.getElementById("messages").innerHTML = "";

 document.body.className = "room-" + room;

 socket = io();

 socket.on("connect",()=>{
  socket.emit("join_private",{
   name:name,
   room:room
  });
 });

 socket.on("joined",data=>{

  joined = true;

  document.body.className = "room-" + data.room;

  document.getElementById("status").textContent =
   "Room " + data.room +
   " | Online: " + data.users + "/5";

 });

 socket.on("room_update",data=>{

  if(data.room === room){

   document.getElementById("status").textContent =
    "Room " + data.room +
    " | Online: " + data.users + "/5";

  }

 });

 socket.on("chat_message",data=>{

  const box = document.getElementById("messages");

  const item = document.createElement("div");
  item.className = "msg";

  const nameSpan = document.createElement("span");
  nameSpan.className = "name";
  nameSpan.textContent = data.name + ": ";

  const messageSpan = document.createElement("span");
  messageSpan.textContent = data.message;

  const timeSpan = document.createElement("span");
  timeSpan.className = "time";
  timeSpan.textContent = data.time;

  item.append(nameSpan,messageSpan,timeSpan);

  box.appendChild(item);
  box.scrollTop = box.scrollHeight;

 });

 socket.on("error_message",data=>{

  joined = false;

  alert(data.message);

 });

 socket.on("disconnect",()=>{

  joined = false;

  document.getElementById("status").textContent =
   "Disconnected";

 });

}

document.getElementById("send")
 .addEventListener("submit",e=>{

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
    room = str(data.get("room", "")).strip()

    valid_rooms = [str(i) for i in range(1, TOTAL_ROOMS + 1)]

    if room not in valid_rooms:
        emit("error_message", {
            "message": "Select Room 1 to Room 10"
        })
        return

    if not name:
        name = "Guest"

    # Already joined a room
    if sid in users:
        emit("error_message", {
            "message": "You are already in a room"
        })
        return

    members = room_members[room]

    # Room capacity check
    if len(members) >= MAX_USERS_PER_ROOM:
        emit("error_message", {
            "message": "Room is full. Maximum 5 users allowed."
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

    # Notify only this room
    socketio.emit("chat_message", {
        "name": "SERVER",
        "message": name + " joined Room " + room,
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
            "message": "Join a room first"
        })
        return

    info = users[sid]
    room = info["room"]

    now = time.time()
    times = message_times[sid]

    # Keep only recent message timestamps
    while times and now - times[0] > 10:
        times.popleft()

    # Maximum 8 messages per 10 seconds
    if len(times) >= 8:
        emit("error_message", {
            "message": "Please wait before sending more messages"
        })
        return

    message = str(data.get("message", "")).strip()[:500]

    if not message:
        return

    times.append(now)

    # Send message only to the selected room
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
            "message": name + " left Room " + room,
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
