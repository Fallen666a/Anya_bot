import asyncio
import logging
import sys
import os
import base64
import uuid
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

# --- Конфигурация ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
GIGACHAT_KEY = os.getenv("GIGACHAT_KEY") # Твой Authorization Key

SYSTEM_PROMPT = """Ты — Аня, 23 года. Общаешься с парнем в Telegram.
Пиши коротко, живо, с эмодзи. Можешь флиртовать, обижаться, злиться.
Не говори, что ты AI. Отвечай 1-3 предложениями."""

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- Получение токена доступа GigaChat ---
async def get_gigachat_token():
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {GIGACHAT_KEY}"
    }
    data = {"scope": "GIGACHAT_API_PERS"}
    
    async with aiohttp.ClientSession() as session:
        # ВАЖНО: отключаем проверку SSL, иначе Сбер не пустит
        async with session.post(url, headers=headers, data=data, ssl=False) as resp:
            if resp.status == 200:
                res = await resp.json()
                return res.get("access_token")
            else:
                text = await resp.text()
                logging.error(f"GigaChat Auth error: {resp.status} {text}")
                return None

# --- Запрос к GigaChat ---
async def ask_ai(user_text: str) -> str:
    token = await get_gigachat_token()
    if not token:
        return "Связь пропала... 😔"

    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "GigaChat",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text}
        ],
        "temperature": 0.9,
        "max_tokens": 300
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload, ssl=False) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data["choices"][0]["message"]["content"]
            else:
                text = await resp.text()
                logging.error(f"GigaChat API error: {resp.status} {text}")
                return "Что-то меня глючит... 😔"

# --- Обработчики ---
@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("Привет! Как дела? 😊")

@dp.message(F.photo)
async def on_photo(m: Message):
    await m.answer("Ой, какое фото! 😍 Пока я не могу разглядеть детали, но мне очень приятно!")

@dp.message(F.text)
async def on_text(m: Message):
    await m.answer("Секунду, думаю...")
    answer = await ask_ai(m.text)
    await m.answer(answer)

async def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
