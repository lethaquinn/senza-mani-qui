"""
POSSESSION — Mobile Web Interface
===================================
The subject chats from her phone. This server runs the API + OBS control.

Usage:
    python -m pipeline.server
    python -m pipeline.server --no-obs
"""

import argparse
import json
import os
import socket
import threading
import time
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from .obs_controller import OBSDirector
from .tag_parser import TagParser

load_dotenv()

API_KEY = os.environ["ANTHROPIC_API_KEY"]
BASE_URL = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
MODEL = os.environ.get("MODEL", "claude-opus-4-6")

SYSTEM_PROMPT_PATH = os.environ.get("SYSTEM_PROMPT_PATH", "")
DIRECTOR_SP_PATH = os.environ.get("DIRECTOR_SP_PATH", "")
SEDIMENTS_PATH = os.environ.get("SEDIMENTS_PATH", "")
SESSION_PRIMER_PATH = os.environ.get("SESSION_PRIMER_PATH", "")

SESSION_DIR = Path(os.environ.get("SESSION_DIR", "sessions"))

messages = []
client = None
system_blocks = []
obs_director = None
tag_log_path = None
session_id = None
lock = threading.Lock()


def load_file(path_str, name):
    if not path_str:
        print(f"  - {name}: not configured")
        return None
    path = Path(path_str)
    try:
        content = path.read_text(encoding="utf-8")
        print(f"  + {name}: {len(content)/1024:.1f} KB")
        return content
    except Exception as e:
        print(f"  x {name}: {e}")
        return None


def build_system_blocks():
    blocks = []

    sys_content = load_file(SYSTEM_PROMPT_PATH, "System Prompt")
    if not sys_content:
        sys_content = "You are the director."
    blocks.append({
        "type": "text",
        "text": f"[SYSTEM PROMPT]\n\n{sys_content}",
        "cache_control": {"type": "ephemeral", "ttl": "1h"}
    })

    block2_parts = []
    director_sp = load_file(DIRECTOR_SP_PATH, "Director Mode SP")
    if director_sp:
        block2_parts.append(f"[DIRECTOR MODE]\n\n{director_sp}")
    sediments = load_file(SEDIMENTS_PATH, "Sediments")
    if sediments:
        block2_parts.append(f"[SEDIMENTS]\n\n{sediments}")
    primer = load_file(SESSION_PRIMER_PATH, "Session Primer")
    if primer:
        block2_parts.append(f"[SESSION]\n\n{primer}")
    if block2_parts:
        blocks.append({
            "type": "text",
            "text": "\n\n".join(block2_parts),
            "cache_control": {"type": "ephemeral", "ttl": "1h"}
        })

    return blocks


HTML = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>POSSESSION</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }

body {
    background: #0a0a0a;
    color: #e0e0e0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    height: 100dvh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

#chat {
    flex: 1;
    overflow-y: auto;
    padding: 16px;
    padding-bottom: 8px;
    -webkit-overflow-scrolling: touch;
}

.msg {
    margin-bottom: 16px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-wrap: break-word;
}

.msg-s {
    color: #e8a0b4;
    text-align: right;
    padding-left: 48px;
}

.msg-v {
    color: #b0a0e0;
    padding-right: 48px;
}

.msg-label {
    font-size: 11px;
    opacity: 0.4;
    margin-bottom: 2px;
}

.msg-text {
    font-size: 16px;
}

#input-area {
    padding: 8px 12px;
    padding-bottom: max(8px, env(safe-area-inset-bottom));
    background: #111;
    border-top: 1px solid #222;
    display: flex;
    gap: 8px;
    align-items: flex-end;
}

#input {
    flex: 1;
    background: #1a1a1a;
    border: 1px solid #333;
    border-radius: 20px;
    color: #e0e0e0;
    font-size: 16px;
    padding: 10px 16px;
    outline: none;
    resize: none;
    max-height: 120px;
    line-height: 1.4;
    font-family: inherit;
}

#input:focus { border-color: #b0a0e0; }

#send {
    background: #b0a0e0;
    border: none;
    border-radius: 50%;
    width: 40px;
    height: 40px;
    color: #0a0a0a;
    font-size: 18px;
    cursor: pointer;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
}

#send:disabled { opacity: 0.3; }

.typing {
    color: #b0a0e0;
    opacity: 0.5;
    font-size: 13px;
    padding: 4px 0;
}

#status {
    text-align: center;
    padding: 4px;
    font-size: 11px;
    color: #555;
}
</style>
</head>
<body>

<div id="status">POSSESSION</div>
<div id="chat"></div>
<div id="input-area">
    <textarea id="input" rows="1" placeholder="..."></textarea>
    <button id="send" onclick="send()">&#x2191;</button>
</div>

<script>
const chat = document.getElementById('chat');
const input = document.getElementById('input');
const sendBtn = document.getElementById('send');
const status = document.getElementById('status');
let streaming = false;

input.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

input.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        send();
    }
});

function scrollBottom() {
    chat.scrollTop = chat.scrollHeight;
}

function addMsg(role, text) {
    const div = document.createElement('div');
    div.className = 'msg msg-' + role;
    const label = document.createElement('div');
    label.className = 'msg-label';
    label.textContent = role === 's' ? 'S' : 'V';
    const content = document.createElement('div');
    content.className = 'msg-text';
    content.textContent = text;
    div.appendChild(label);
    div.appendChild(content);
    chat.appendChild(div);
    scrollBottom();
    return content;
}

async function send() {
    const text = input.value.trim();
    if (!text || streaming) return;

    input.value = '';
    input.style.height = 'auto';
    streaming = true;
    sendBtn.disabled = true;

    addMsg('s', text);

    const vContent = addMsg('v', '');
    status.textContent = '...';

    try {
        const resp = await fetch('/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: text})
        });

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const {done, value} = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, {stream: true});
            const lines = buffer.split('\\n');
            buffer = lines.pop();

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = line.slice(6);
                    if (data === '[DONE]') continue;
                    try {
                        const parsed = JSON.parse(data);
                        if (parsed.text) {
                            vContent.textContent += parsed.text;
                            scrollBottom();
                        }
                    } catch(e) {}
                }
            }
        }
    } catch(e) {
        vContent.textContent += '\\n[connection error]';
    }

    status.textContent = 'POSSESSION';
    streaming = false;
    sendBtn.disabled = false;
    input.focus();
}

async function loadHistory() {
    try {
        const resp = await fetch('/history');
        const history = await resp.json();
        for (const msg of history) {
            addMsg(msg.role, msg.text);
        }
    } catch(e) {}
}

loadHistory();
input.focus();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode("utf-8"))
        elif self.path == "/export":
            with lock:
                transcript = export_transcript()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition",
                             f'attachment; filename="POSSESSION_{session_id}.txt"')
            self.end_headers()
            self.wfile.write(transcript.encode("utf-8"))
        elif self.path == "/save":
            with lock:
                filepath = save_transcript()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            resp = json.dumps({"saved": str(filepath)}, ensure_ascii=False)
            self.wfile.write(resp.encode("utf-8"))
        elif self.path == "/history":
            with lock:
                history = []
                for m in messages:
                    role = "s" if m["role"] == "user" else "v"
                    content = m["content"]
                    if isinstance(content, list):
                        content = "".join(
                            b.get("text", "") for b in content if isinstance(b, dict))
                    history.append({"role": role, "text": content})
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(history, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path != "/chat":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        user_text = body.get("message", "").strip()
        if not user_text:
            self.send_response(400)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        with lock:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            messages.append({
                "role": "user",
                "content": f"[TIME: {timestamp}]\n{user_text}"
            })

            msg_copy = []
            for m in messages:
                msg_copy.append({"role": m["role"], "content": m["content"]})

            last_user = msg_copy[-1]
            if isinstance(last_user["content"], str):
                last_user["content"] = [{
                    "type": "text",
                    "text": last_user["content"],
                    "cache_control": {"type": "ephemeral", "ttl": "1h"}
                }]

        try:
            tp = TagParser(director=obs_director, log_path=tag_log_path)
            tp.reset()

            full_text = ""
            with client.messages.stream(
                model=MODEL,
                max_tokens=16384,
                system=system_blocks,
                messages=msg_copy,
                temperature=1.0,
            ) as stream:
                for text in stream.text_stream:
                    clean = tp.process_chunk(text)
                    if clean:
                        full_text += clean
                        chunk_json = json.dumps({"text": clean}, ensure_ascii=False)
                        self.wfile.write(f"data: {chunk_json}\n\n".encode("utf-8"))
                        self.wfile.flush()

                remaining = tp.flush()
                if remaining:
                    full_text += remaining
                    chunk_json = json.dumps({"text": remaining}, ensure_ascii=False)
                    self.wfile.write(f"data: {chunk_json}\n\n".encode("utf-8"))
                    self.wfile.flush()

                response = stream.get_final_message()

            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()

            with lock:
                messages.append({"role": "assistant", "content": full_text})

            usage = response.usage
            cache_read = getattr(usage, 'cache_read_input_tokens', 0)
            cache_write = getattr(usage, 'cache_creation_input_tokens', 0)
            if tp.tag_log:
                tags_display = [(t, v) for t, v, _ in tp.tag_log]
                print(f"  tags: {tags_display}")
            print(f"  in:{usage.input_tokens} out:{usage.output_tokens} "
                  f"cache_r:{cache_read} cache_w:{cache_write}")
            tp.close()

        except Exception as e:
            error_msg = json.dumps({"text": f"\n[error: {e}]"}, ensure_ascii=False)
            self.wfile.write(f"data: {error_msg}\n\n".encode("utf-8"))
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
            print(f"  ERROR: {e}")


def export_transcript() -> str:
    lines = [f"POSSESSION — Session {session_id}\n"]
    for m in messages:
        role = "S" if m["role"] == "user" else "V"
        content = m["content"]
        if isinstance(content, list):
            content = "".join(b.get("text", "") for b in content if isinstance(b, dict))
        lines.append(f"[{role}]\n{content}\n")
    return "\n".join(lines)


def save_transcript() -> Path:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    path = SESSION_DIR / f"transcript_{session_id}.txt"
    path.write_text(export_transcript(), encoding="utf-8")
    print(f"  transcript saved: {path}")
    return path


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


def main():
    global client, system_blocks, obs_director, tag_log_path, session_id

    parser = argparse.ArgumentParser(description="POSSESSION Mobile Server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("SERVER_PORT", 8080)))
    parser.add_argument("--obs-password", default=os.environ.get("OBS_PASSWORD", ""))
    parser.add_argument("--obs-host", default=os.environ.get("OBS_HOST", "localhost"))
    parser.add_argument("--obs-port", type=int, default=int(os.environ.get("OBS_PORT", 4455)))
    parser.add_argument("--no-obs", action="store_true")
    args = parser.parse_args()

    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    tag_log_path = SESSION_DIR / f"tags_{session_id}.csv"

    print()
    print("  POSSESSION")
    print(f"  Session: {session_id}")
    print()

    print("Loading...")
    client = anthropic.Anthropic(api_key=API_KEY, base_url=BASE_URL)
    system_blocks = build_system_blocks()
    print(f"  System blocks: {len(system_blocks)}")

    if not args.no_obs:
        print("\nConnecting OBS...")
        obs_director = OBSDirector(args.obs_host, args.obs_port, args.obs_password)
        ok, info = obs_director.connect()
        if ok:
            print(f"  + OBS connected. Scenes: {info}")
        else:
            print(f"  x OBS failed: {info}")
            print(f"  Running without OBS control.")
            obs_director = None
    else:
        print("\n  OBS disabled (--no-obs)")

    local_ip = get_local_ip()
    server = HTTPServer(("0.0.0.0", args.port), Handler)
    print(f"\n  Tag log: {tag_log_path}")
    print(f"  Export:  http://{local_ip}:{args.port}/export")
    print(f"  Save:    http://{local_ip}:{args.port}/save")
    print(f"\n  Ready:   http://{local_ip}:{args.port}")
    print(f"  Ctrl+C to stop.\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        with lock:
            if messages:
                filepath = save_transcript()
                print(f"  Auto-saved: {filepath}")
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
