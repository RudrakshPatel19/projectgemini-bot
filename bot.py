import os
from threading import Thread
import discord
from flask import Flask
from google import genai

DISCORD_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

app = Flask(__name__)

@app.route("/")
def home():
    if bot.is_ready():
        return "ProjectGemini is online!", 200
    return "Bot disconnected", 503

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

client_ai = genai.Client(api_key=GEMINI_KEY)
chats = {}

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if bot.user in message.mentions or message.content.startswith("!ai "):
        prompt = message.content.replace(f"<@{bot.user.id}>", "").replace("!ai ", "").strip()
        if not prompt:
            return

        channel_id = message.channel.id
        if prompt.lower() == "!reset":
            chats.pop(channel_id, None)
            await message.channel.send("Shared conversation memory cleared.")
            return

        if channel_id not in chats:
            chats[channel_id] = client_ai.chats.create(model="gemini-3.5-flash-lite")

        tagged_prompt = f"[{message.author.display_name}]: {prompt}"

        async with message.channel.typing():
            response = chats[channel_id].send_message(tagged_prompt)
            reply = response.text or "No response."

        for i in range(0, len(reply), 1900):
            await message.reply(reply[i:i+1900])

Thread(target=run_web, daemon=True).start()
bot.run(DISCORD_TOKEN)
