import asyncio
import logging
import sys
import os
import base64

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

# --- Конфигурация ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_KEY")

MODEL = "deepseek-chat"

SYSTEM_PROMPT = """Ты — Аня, 23 года. Общаешься с парнем в Telegram.
Пиши коротко, живо, с эмодзи. Можешь флиртовать, обижаться, злиться.
Не говори, что ты AI. Отвечай 1-3 предложениями."""

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

async def ask_ai(messages: list) -> str:
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 300,
        "temperature": 0.9,
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.deepseek.com/chat/completions",
            headers=headers,
            json=payload,
            timeout=aiohttp.ClientTimeout(total=60)
        ) as resp:
            if resp.status != 200:
                text = await resp.text()
                logging.error(f"DeepSeek error: {resp.status} {text}")
                return "Связь пропала... 😔"
            data = await resp.json()
            return data["choices"][0]["message"]["content"]

@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("Привет! Как дела? 😊")

@dp.message(F.photo)
async def on_photo(m: Message):
    file = await bot.get_file(m.photo[-1].file_id)
    file_bytes = await bot.download_file(file.file_path)
    b64 = base64.b64encode(file_bytes.read()).decode()
    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": [
            {"type": "text", "text": "Что на этом фото? Отреагируй как Аня."},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
        ]}
    ]
    answer = await ask_ai(messages)
    await m.answer(answer)

@dp.message(F.text)
async def on_text(m: Message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": m.text}
    ]
    answer = await ask_ai(messages)
    await m.answer(answer)

async def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
