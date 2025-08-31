import asyncio
import logging
import os #новая строчка
import random #новая строчка
from datetime import datetime, timedelta

import aiosqlite
from aiogram import Bot, Dispatcher, Router, types, F
from aiogram.filters import CommandStart, Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# === Настройки ===
API_TOKEN = os.getenv("API_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
DB_PATH = "users.db"

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

bot = Bot(API_TOKEN)
dp = Dispatcher()
router = Router()

# ---------- Картинки LuckyJet -----------
IMAGES = [
    "https://picsum.photos/id/1018/800/500",
]

# ---------- Клавиатура ----------
def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚀 Get LuckyJet signal")],
            [KeyboardButton(text="💰 Subscription")],
            [KeyboardButton(text="📊 Profile")],
            [KeyboardButton(text="❓ FAQ")],
        ],
        resize_keyboard=True
    )

# ---------- Работа с БД ----------
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                name TEXT,
                subscription_until TEXT
            )
        """)
        await db.commit()

async def add_user(user_id: int, name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, name, subscription_until) VALUES (?, ?, ?)",
            (user_id, name, None)
        )
        await db.commit()

async def get_subscription(user_id: int) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT subscription_until FROM users WHERE user_id = ?",
            (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else None

async def set_subscription(user_id: int, days: int):
    until = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET subscription_until = ? WHERE user_id = ?",
            (until, user_id)
        )
        await db.commit()

# ---------- Хендлеры ----------
@router.message(CommandStart())
async def on_start(message: types.Message):
    user = message.from_user
    await add_user(user.id, user.full_name)
    await message.answer(
        f"Welcome, {user.first_name}! 👋 It's Stingray Hack Bot.",
        reply_markup=main_kb()
    )

@router.message(F.text == "🚀 Get LuckyJet signal")
async def send_images(message: types.Message):
    sub = await get_subscription(message.from_user.id)
    if sub and datetime.strptime(sub, "%Y-%m-%d %H:%M:%S") > datetime.now():
        img = random.choice(IMAGES)
        await message.answer_photo(img)
    else:
        await message.answer("❌ You don't have an active subscription. Create one using the «💰 Subscription» button")

@router.message(F.text == "💰 Subscription")
async def show_prices(message: types.Message):
    await message.answer(
        "📌 Subscription Plans:\n"
        " \n"
        "1 day — 10 USDT(5 TON)\n"
        "7 days — 30 USDT(10 TON)\n"
        "30 days — 50 USDT(16 TON)\n"
        "60 days — 70 USDT(23 TON)\n"
        "120 days — 100 USDT(32 TON)\n"
        "360 days — 150 USDT(48 TON)\n"
        "Lifetime — 300 USDT(96 TON)"
        " \n"
        "💰 To purchase, please contact here: @f0rreal \n"
    )

@router.message(F.text == "📊 Profile")
async def show_stats(message: types.Message):
    sub = await get_subscription(message.from_user.id)
    if sub:
        expire = datetime.strptime(sub, "%Y-%m-%d %H:%M:%S")
        days_left = (expire - datetime.now()).days
        if days_left >= 0:
            await message.answer(
                f"👤 Name: {message.from_user.full_name}\n"
                f"📅 Subscription: {days_left} days left"
            )
            return
    await message.answer(
        f"👤 Name: {message.from_user.full_name}\n"
        f"❌ Subscription not active"
    )

@router.message(F.text == "❓ FAQ")
async def show_prices(message: types.Message):
    await message.answer(
        "❓ What kind of bot is this?\n"
        "— This bot is designed to hack 1win casino.\n" 
        "This is the only and best bot that is currently available at the moment\n"
        " \n"
        "❓ Why such a price?\n"
        "The subscription price depends on competitors. In addition, we need to pay for the efforts of our team.\n" 
        "We spent about half a year looking for a vulnerability and successfully found and used it!\n"
        " \n"
        "❓ Channel and admin\n"
        "Telegram channel of this bot: @stingrayco . Bot admin: @f0rreal"
    )

# Админ: /give_sub <user_id> <days>
@router.message(Command("give_sub"))
async def give_sub(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3:
        await message.answer("Use: /give_sub user_id days")
        return
    _, user_id, days = parts
    try:
        await set_subscription(int(user_id), int(days))
        await message.answer(f"✅ Subscription issued to user {user_id} for {days} days.")
    except Exception as e:
        logging.exception("Error issuing subscription")
        await message.answer(f"Erroe: {e}")

# ---------- Запуск ----------
async def main():
    await init_db()
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())