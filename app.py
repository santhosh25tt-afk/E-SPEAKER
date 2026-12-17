from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, join_room, leave_room
import os, secrets, string

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

rooms = {}

HTML = r"""
<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>E-SPEAKER</title>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(circle at top,#28204c,#090914 60%);color:#f7f5ff;font-family:Arial,sans-serif;display:grid;place-items:center;padding:22px}
main{width:min(680px,100%);background:#151526;border:1px solid #343052;border-radius:24px;padding:28px;box-shadow:0 20px 70px #0008}
header{text-align:center;margin-bottom:26px}.logo{font-size:38px;font-weight:900;letter-spacing:3px;color:#a78bfa}.tag,.muted{color:#aaa7c4}
.status{display:inline-flex;gap:8px;padding:8px 13px;border-radius:20px;background:#28283d;color:#facc15;font-size:13px;margin-top:14px}
.panel{background:#1d1d32;border:1px solid #34344e;border-radius:16px;padding:18px;margin:14px 0}
label{display:block;color:#c9c5df;font-size:13px;margin:0 0 8px}
input{width:100%;padding:14px;border-radius:10px;border:1px solid #45435e;background:#101020;color:white;font-size:15px;margin-bottom:13px}
button{border:0;border-radius:10px;padding:13px 17px;font-weight:700;cursor:pointer;background:#8b5cf6;color:white}
.secondary{background:#34334e;color:#eee}.hidden{display:none!important}.actions{display:flex;gap:10px}.actions button{flex:1}
.roomline{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}.roomcode{font-size:24px;letter-spacing:4px;font-weight:800;color:#c4b5fd}
audio{width:100%;margin-top:12px}.people{color:#c4b5fd}#message{min-height:20px;color:#fbbf24;font-size:13px;margin-top:10px}
footer{text-align:center;color:#77758f;font-size:12px;margin-top:22px}
</style></head><body><main>
<header><div class="logo">E-SPEAKER</div><div class="tag">Listen together. Stay in sync.</div>
<div class="status" id="status">● <span id="statusText">Connecting...</span></div></header>
<section id="lobby"><div class="panel"><label>YOUR DISPLAY NAME</label><input id="name" maxlength="24" placeholder="Enter your name">
<button id="createBtn">Create room</button></div>
<div class="panel"><label>HAVE A ROOM CODE?</label><input id="joinCode" maxlength="6" placeholder="Enter 6-character code">
<button id="joinBtn" class="secondary">Join room</button></div></section>
<section id="room" class="hidden"><div class="panel">
<div class="roomline"><div><div class="muted">ROOM CODE</div><div class="roomcode" id="roomCode">------</div></div><button id="copyBtn" class="secondary">Copy code</button></div>
<p class="people" id="people">0 people connected</p><button id="leaveBtn" class="secondary">Leave room</button></div>
<div class="panel"><label>DIRECT AUDIO FILE URL (MP3, WAV, OGG)</label><input id="audioUrl" type="url" placeholder="https://example.com/song.mp3">
<button id="loadBtn">Share audio</button><p class="muted">Direct audio-file links only. YouTube/Spotify page links are not supported.</p><audio id="player" controls></audio></div></section>
<div id="message"></div><footer>E-SPEAKER · Temporary rooms</footer></main>
<script>
const socket=io({transports:["websocket","polling"]});
const $=id=>document.getElementById(id);let room=null,suppress=false,lastSeek=0;
function say(t){$("message").textContent=t||""}
function status(ok,t){$("status").style.color=ok?"#4ade80":"#facc15";$("statusText").textContent=t}
socket.on("connect",()=>status(true,"Connected"));
socket.on("disconnect",()=>status(false,"Disconnected — reconnecting"));
socket.on("connect_error",e=>{status(false,"Connection error");say(e.message)});
socket.on("room_joined",d=>{room=d.code;$("roomCode").textContent=room;$("lobby").classList.add("hidden");$("room").classList.remove("hidden");$("people").textContent=d.count+" people connected";if(d.audio_url){$("audioUrl").value=d.audio_url;load(d.audio_url,false)}say("Room ready. Share the code.");});
socket.on("room_update",d=>$("people").textContent=d.count+" people connected");
socket.on("audio_shared",d=>{ $("audioUrl").value=d.url;load(d.url,false);say("Audio shared by a room member.");});
socket.on("playback",d=>{let p=$("player");suppress=true;if(d.action==="play"){if(Math.abs(p.currentTime-d.time)>1.2)p.currentTime=d.time;p.play().catch(()=>say("Tap Play to allow audio."));}else if(d.action==="pause"){p.pause();p.currentTime=d.time;}else if(d.action==="seek")p.currentTime=d.time;setTimeout(()=>suppress=false,400)});
socket.on("error_message",d=>say(d.message));
function load(url,notify){$("player").src=url;$("player").load();if(notify&&room)socket.emit("share_audio",{code:room,url})}
$("createBtn").onclick=()=>{if(!socket.connected)return say("Connecting to server...");socket.emit("create_room",{name:$("name").value.trim()})};
$("joinBtn").onclick=()=>{if(!socket.connected)return say("Connecting to server...");socket.emit("join_room",{name:$("name").value.trim(),code:$("joinCode").value.trim().toUpperCase()})};
$("loadBtn").onclick=()=>{let u=$("audioUrl").value.trim();if(!u)return say("Paste a direct audio URL.");load(u,true)};
$("copyBtn").onclick=()=>navigator.clipboard.writeText(room).then(()=>say("Room code copied.")).catch(()=>say("Room code: "+room));
$("leaveBtn").onclick=()=>{if(room)socket.emit("leave_room",{code:room});room=null;$("room").classList.add("hidden");$("lobby").classList.remove("hidden");$("player").pause();$("player").removeAttribute("src")};
$("player").addEventListener("play",()=>{if(!suppress&&room)socket.emit("playback",{code:room,action:"play",time:$("player").currentTime})});
$("player").addEventListener("pause",()=>{if(!suppress&&room)socket.emit("playback",{code:room,action:"pause",time:$("player").currentTime})});
$("player").addEventListener("seeked",()=>{if(!suppress&&room&&Date.now()-lastSeek>300){lastSeek=Date.now();socket.emit("playback",{code:room,action:"seek",time:$("player").currentTime})}});
</script></body></html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

def count(code):
    return len(rooms.get(code, {}).get("users", {}))

def update(code):
    if code in rooms:
        socketio.emit("room_update", {"count": count(code)}, room=code)

@socketio.on("create_room")
def create_room(data):
    name = (data.get("name") or "Guest").strip()[:24] or "Guest"
    alphabet = string.ascii_uppercase + string.digits
    code = "".join(secrets.choice(alphabet) for _ in range(6))
    while code in rooms:
        code = "".join(secrets.choice(alphabet) for _ in range(6))
    rooms[code] = {"users": {}, "audio_url": ""}
    join_room(code)
    rooms[code]["users"][request.sid] = name
    socketio.emit("room_joined", {"code": code, "count": 1, "audio_url": ""}, to=request.sid)

@socketio.on("join_room")
def join_existing(data):
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "Guest").strip()[:24] or "Guest"
    if code not in rooms:
        socketio.emit("error_message", {"message": "Room not found. Check the code."}, to=request.sid)
        return
    join_room(code)
    rooms[code]["users"][request.sid] = name
    socketio.emit("room_joined", {"code": code, "count": count(code), "audio_url": rooms[code]["audio_url"]}, to=request.sid)
    update(code)

@socketio.on("share_audio")
def share_audio(data):
    code, url = data.get("code"), (data.get("url") or "").strip()
    if code in rooms and request.sid in rooms[code]["users"]:
        rooms[code]["audio_url"] = url
        socketio.emit("audio_shared", {"url": url}, room=code, include_self=False)

@socketio.on("playback")
def playback(data):
    code = data.get("code")
    if code in rooms and request.sid in rooms[code]["users"]:
        socketio.emit("playback", {"action": data.get("action"), "time": float(data.get("time") or 0)}, room=code, include_self=False)

@socketio.on("leave_room")
def leave(data):
    code = data.get("code")
    if code in rooms:
        rooms[code]["users"].pop(request.sid, None)
        leave_room(code)
        update(code)
        if not rooms[code]["users"]:
            rooms.pop(code, None)

@socketio.on("disconnect")
def disconnected():
    for code in list(rooms):
        if request.sid in rooms[code]["users"]:
            rooms[code]["users"].pop(request.sid, None)
            update(code)
            if not rooms[code]["users"]:
                rooms.pop(code, None)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "7860"))
    socketio.run(app, host="0.0.0.0", port=port, allow_unsafe_werkzeug=True)
