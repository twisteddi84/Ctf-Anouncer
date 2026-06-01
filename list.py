from elevenlabs.client import ElevenLabs
from dotenv import load_dotenv
import os



# Replace with your actual API key
API_KEY = os.getenv("ELEVENLABS_API_KEY")

client = ElevenLabs(api_key=API_KEY)

# Fetch and print all voices
voices = client.voices.get_all()

for voice in voices.voices:
    print(f"Name: {voice.name}")
    print(f"Voice ID: {voice.voice_id}")
    print("-" * 40)