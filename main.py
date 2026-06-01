import discord
from dotenv import load_dotenv
import os
import re
from elevenlabs.client import ElevenLabs
import pygame
import io
import time
import queue
import threading

from flask import Flask, render_template_string, redirect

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

# ---------------- DISCORD ----------------
intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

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

    <meta http-equiv="refresh" content="2">

    <style>
        body {
            background: #0f1117;
            color: white;
            font-family: Arial;
            padding: 40px;
        }

        h1 {
            font-size: 48px;
            margin-bottom: 30px;
        }

        .queue {
            background: #1a1d29;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 30px;
        }

        .item {
            padding: 15px;
            border-bottom: 1px solid #333;
            font-size: 24px;
        }

        .item:last-child {
            border-bottom: none;
        }

        button {
            width: 100%;
            padding: 30px;
            font-size: 36px;
            background: #ff0033;
            color: white;
            border: none;
            border-radius: 16px;
            cursor: pointer;
            font-weight: bold;
        }

        button:hover {
            opacity: 0.9;
        }

        .empty {
            opacity: 0.6;
            font-size: 22px;
        }
    </style>
</head>

<body>

<h1>🎤 CTF ANNOUNCER</h1>

<div class="queue">

    <h2>Pending Queue</h2>

    {% if items %}

        {% for item in items %}
            <div class="item">
                <strong>{{ loop.index }}.</strong>
                {{ item[0] }} → {{ item[1] }} (Team: {{ item[2] }})
            </div>
        {% endfor %}

    {% else %}
        <div class="empty">No pending announcements</div>
    {% endif %}

</div>

<form action="/play" method="post">
    <button type="submit">▶ PLAY NEXT ANNOUNCEMENT</button>
</form>

</body>
</html>
"""

# ---------------- FLASK ROUTES ----------------

@app.route("/")
def home():
    items = list(fila.queue)
    return render_template_string(HTML, items=items)


@app.route("/play", methods=["POST"])
def play():
    if not fila.empty():
        user, challenge, team = fila.get()

        print(f"▶️ PLAY: {user} → {challenge} (Team: {team})")

        threading.Thread(
            target=gerar_e_tocar_voz,
            args=(user, challenge, team),
            daemon=True
        ).start()

    return redirect("/")

# ---------------- AUDIO ENGINE ----------------

def gerar_e_tocar_voz(user: str, challenge: str, team: str):

    frase = f"ATTENTION EVERYONE .... TEAM {team} JUST MADE ... FIRST BLOOD ... in {challenge} challenge! DON'T LET THEM ESCAPE!!"

    # 🎧 1. baixar Spotify
    print("🔉 Baixando Spotify...")
    fade_spotify(15, steps=80, delay=0.04)

    # 2. background music tua
    if os.path.exists(BACKGROUND_SOUND):
        pygame.mixer.music.load(BACKGROUND_SOUND)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(loops=-1)

    time.sleep(3)

    # 3. TTS
    audio = el_client.text_to_speech.convert(
        voice_id="ODBd3sRlp0OT31Of4n7I",
        text=frase,
        model_id="eleven_multilingual_v2",
    )

    audio_bytes = b"".join(audio)

    pygame.mixer.music.set_volume(0.15)

    voz = pygame.mixer.Sound(io.BytesIO(audio_bytes))
    voz.set_volume(2.0)
    canal = voz.play()

    while canal.get_busy():
        pygame.time.Clock().tick(10)

    # 🔊 4. restaurar Spotify
    print("🔉 Restaurando Spotify...")
    fade_spotify(50, steps=80, delay=0.04)

    pygame.mixer.music.fadeout(3000)
    time.sleep(3)

    print("✅ Concluído")

# ---------------- DISCORD ----------------

def parse_mensagem(conteudo: str):
    match = re.search(
        r"User (.+?) on Team (.+?) scored first blood on (.+)!",
        conteudo
    )

    if match:
        return (
            match.group(1),  # user
            match.group(3),  # challenge
            match.group(2),  # team
        )

    return None, None, None


@client.event
async def on_ready():
    print(f"✅ Bot ligado como {client.user}")
    print(f"📡 A monitorizar canal ID: {CHANNEL_ID}")


@client.event
async def on_message(message):
    if message.author == client.user:
        return

    if message.channel.id == CHANNEL_ID:
        print(f"Mensagem: {message.content}")

        if "scored first blood" in message.content:
            user, challenge, team = parse_mensagem(message.content)

            if user and challenge and team:
                fila.put((user, challenge, team))
                print(f"📥 Queue: {user} → {challenge} | {fila.qsize()}")

# ---------------- START FLASK ----------------

threading.Thread(
    target=lambda: app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    ),
    daemon=True
).start()

# ---------------- START BOT ----------------

client.run(os.getenv("DISCORD_TOKEN"))