from dotenv import load_dotenv
import os
import re
from elevenlabs.client import ElevenLabs
import pygame
import io
import time
import queue
import threading

from flask import Flask, render_template_string, redirect, request, jsonify

import subprocess

def get_spotify_sink_input_and_volume():
    output = subprocess.check_output(["pactl", "list", "sink-inputs"]).decode()

    blocks = output.split("Entrada de depósito #")

    for b in blocks:
        if "application.name = \"spotify\"" in b.lower():

            match_id = re.match(r"(\d+)", b.strip())
            sink_id = match_id.group(1) if match_id else None

            vol_match = re.search(r"Volume:.*?(\d+)%", b)
            current_volume = int(vol_match.group(1)) if vol_match else 100

            return sink_id, current_volume

    return None, 100

def set_spotify_volume(volume_percent: int):
    sink_id, _ = get_spotify_sink_input_and_volume()

    if sink_id:
        subprocess.run([
            "pactl",
            "set-sink-input-volume",
            sink_id,
            f"{volume_percent}%"
        ])

def fade_spotify(target_volume, steps=30, delay=0.03):
    sink_id, current = get_spotify_sink_input_and_volume()

    if not sink_id:
        print("⚠️ Spotify não encontrado")
        return

    print(f"🎚 Fade Spotify: {current}% → {target_volume}%")

    for i in range(steps):
        value = int(current + (target_volume - current) * (i + 1) / steps)

        subprocess.run([
            "pactl",
            "set-sink-input-volume",
            sink_id,
            f"{value}%"
        ])

        time.sleep(delay)

load_dotenv()

# ---------------- ELEVENLABS ----------------
el_client = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

# ---------------- AUDIO ----------------
BACKGROUND_SOUND = "alex_kizenkov-dark-pulse-rising-logo-499338.mp3"
pygame.mixer.init()

# ---------------- FLASK ----------------
app = Flask(__name__)

fila = queue.Queue()

# ---------------- HTML ----------------
HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>CTF Announcer</title>

    <link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Bebas+Neue&display=swap" rel="stylesheet">

    <style>
        :root {
            --bg: #080b10;
            --surface: #0e1420;
            --border: #1e2d45;
            --accent: #ff0033;
            --accent2: #ff6600;
            --text: #c8d8f0;
            --dim: #4a6080;
            --glow: rgba(255, 0, 51, 0.25);
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            background: var(--bg);
            color: var(--text);
            font-family: 'Share Tech Mono', monospace;
            min-height: 100vh;
            padding: 40px 32px;
            background-image:
                repeating-linear-gradient(
                    0deg,
                    transparent,
                    transparent 39px,
                    rgba(30, 45, 69, 0.25) 39px,
                    rgba(30, 45, 69, 0.25) 40px
                );
        }

        header {
            display: flex;
            align-items: baseline;
            gap: 16px;
            margin-bottom: 40px;
            border-bottom: 1px solid var(--border);
            padding-bottom: 20px;
        }

        header h1 {
            font-family: 'Bebas Neue', sans-serif;
            font-size: 52px;
            letter-spacing: 4px;
            color: var(--accent);
            text-shadow: 0 0 30px var(--glow), 0 0 60px var(--glow);
        }

        header span {
            color: var(--dim);
            font-size: 13px;
            letter-spacing: 2px;
            text-transform: uppercase;
        }

        .section {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 4px;
            padding: 24px;
            margin-bottom: 24px;
        }

        .section-label {
            font-size: 11px;
            letter-spacing: 3px;
            text-transform: uppercase;
            color: var(--dim);
            margin-bottom: 16px;
        }

        /* --- custom text form --- */
        .text-input {
            width: 100%;
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: 4px;
            color: var(--text);
            font-family: 'Share Tech Mono', monospace;
            font-size: 15px;
            padding: 14px 16px;
            resize: vertical;
            min-height: 90px;
            outline: none;
            transition: border-color 0.2s;
        }

        .text-input:focus {
            border-color: var(--accent);
            box-shadow: 0 0 0 2px var(--glow);
        }

        .text-input::placeholder {
            color: var(--dim);
        }

        .btn-row {
            display: flex;
            gap: 12px;
            margin-top: 14px;
        }

        .btn {
            flex: 1;
            padding: 16px;
            font-family: 'Bebas Neue', sans-serif;
            font-size: 22px;
            letter-spacing: 2px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            transition: opacity 0.15s, box-shadow 0.15s;
        }

        .btn:hover { opacity: 0.88; }

        .btn-queue {
            background: var(--border);
            color: var(--text);
        }

        .btn-instant {
            background: linear-gradient(135deg, var(--accent), var(--accent2));
            color: white;
            box-shadow: 0 0 20px var(--glow);
        }

        /* --- queue --- */
        .queue-list { display: flex; flex-direction: column; gap: 10px; }

        .queue-item {
            display: flex;
            align-items: center;
            gap: 14px;
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: 4px;
            padding: 12px 16px;
            font-size: 14px;
        }

        .queue-num {
            font-family: 'Bebas Neue', sans-serif;
            font-size: 22px;
            color: var(--accent);
            min-width: 28px;
        }

        .queue-text { color: var(--text); line-height: 1.4; }

        .empty {
            color: var(--dim);
            font-size: 13px;
            letter-spacing: 1px;
        }

        /* --- play button --- */
        .btn-play {
            width: 100%;
            padding: 28px;
            font-family: 'Bebas Neue', sans-serif;
            font-size: 32px;
            letter-spacing: 4px;
            background: var(--accent);
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            box-shadow: 0 0 40px var(--glow);
            transition: opacity 0.15s, box-shadow 0.15s;
        }

        .btn-play:hover {
            opacity: 0.9;
            box-shadow: 0 0 60px var(--glow);
        }
    </style>
</head>

<body>

<header>
    <h1>🎤 CTF ANNOUNCER</h1>
    <span>// audio control panel</span>
</header>

<!-- CUSTOM TEXT FORM -->
<div class="section">
    <div class="section-label">// Add announcement</div>

    <form action="/add" method="post">
        <textarea
            class="text-input"
            name="texto"
            placeholder="Type what you want to be announced..."
            required
        ></textarea>

        <div class="btn-row">
            <button class="btn btn-queue" type="submit" name="action" value="queue">
                + Add to Queue
            </button>
            <button class="btn btn-instant" type="submit" name="action" value="instant">
                ⚡ Play Instantly
            </button>
        </div>
    </form>
</div>

<!-- QUEUE -->
<div class="section">
    <div class="section-label" id="queue-count">// Pending queue ({{ items|length }})</div>

    <div class="queue-list" id="queue-list">
        {% if items %}
            {% for item in items %}
                <div class="queue-item">
                    <span class="queue-num">{{ loop.index }}</span>
                    <span class="queue-text">{{ item }}</span>
                </div>
            {% endfor %}
        {% else %}
            <span class="empty">No pending announcements</span>
        {% endif %}
    </div>
</div>

<!-- PLAY NEXT -->
<form action="/play" method="post">
    <button class="btn-play" type="submit">▶ PLAY NEXT FROM QUEUE</button>
</form>

<script>
    function updateQueue() {
        fetch("/queue_json")
            .then(r => r.json())
            .then(data => {
                const list = document.getElementById("queue-list");
                const count = document.getElementById("queue-count");
                count.textContent = "// Pending queue (" + data.items.length + ")";
                if (data.items.length === 0) {
                    list.innerHTML = '<span class="empty">No pending announcements</span>';
                } else {
                    list.innerHTML = data.items.map((txt, i) =>
                        `<div class="queue-item">
                            <span class="queue-num">${i + 1}</span>
                            <span class="queue-text">${txt}</span>
                        </div>`
                    ).join("");
                }
            });
    }
    setInterval(updateQueue, 2000);
</script>

</body>
</html>
"""

# ---------------- FLASK ROUTES ----------------

@app.route("/")
def home():
    items = list(fila.queue)
    return render_template_string(HTML, items=items)


@app.route("/queue_json")
def queue_json():
    return jsonify(items=list(fila.queue))


@app.route("/add", methods=["POST"])
def add():
    texto = request.form.get("texto", "").strip()
    action = request.form.get("action", "queue")

    if not texto:
        return redirect("/")

    if action == "instant":
        print(f"⚡ INSTANT PLAY: {texto}")
        threading.Thread(
            target=gerar_e_tocar_voz,
            args=(texto,),
            daemon=True
        ).start()
    else:
        fila.put(texto)
        print(f"📥 Queue: {texto!r} | total={fila.qsize()}")

    return redirect("/")


@app.route("/play", methods=["POST"])
def play():
    if not fila.empty():
        texto = fila.get()

        print(f"▶️ PLAY: {texto!r}")

        threading.Thread(
            target=gerar_e_tocar_voz,
            args=(texto,),
            daemon=True
        ).start()

    return redirect("/")

# ---------------- AUDIO ENGINE ----------------

def gerar_e_tocar_voz(texto: str):
    # 1. baixar Spotify
    print("🔉 Baixando Spotify...")
    fade_spotify(15, steps=80, delay=0.04)

    # 2. background music
    if os.path.exists(BACKGROUND_SOUND):
        pygame.mixer.music.load(BACKGROUND_SOUND)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(loops=-1)

    time.sleep(3)

    # 3. TTS
    audio = el_client.text_to_speech.convert(
        voice_id="ODBd3sRlp0OT31Of4n7I",
        text=texto,
        model_id="eleven_multilingual_v2",
    )

    audio_bytes = b"".join(audio)

    pygame.mixer.music.set_volume(0.15)

    voz = pygame.mixer.Sound(io.BytesIO(audio_bytes))
    voz.set_volume(2.0)
    canal = voz.play()

    while canal.get_busy():
        pygame.time.Clock().tick(10)

    # 4. restaurar Spotify
    print("🔉 Restaurando Spotify...")
    fade_spotify(50, steps=80, delay=0.04)

    pygame.mixer.music.fadeout(3000)
    time.sleep(3)

    print("✅ Concluído")

# ---------------- START FLASK ----------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8080,
        debug=False,
        use_reloader=False
    )