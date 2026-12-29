import asyncio
import os
import sqlite3
from aiohttp import web
import aiohttp_cors
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice, PreCheckoutQuery, WebAppInfo

BOT_TOKEN = os.getenv("BOT_TOKEN", "ТВОЙ_ТОКЕН_ОТ_BOTFATHER")
GITHUB_SITE_URL = os.getenv("GITHUB_SITE_URL", "https://github.io")
VIP_PRICE_STARS = 15
FREE_LIMIT = 3

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- БАЗА ДАННЫХ ---
def init_db():
    conn = sqlite3.connect("users.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            uses_left INTEGER DEFAULT 3,
            is_vip INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def get_user_data(user_id: int):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT uses_left, is_vip FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO users (user_id, uses_left, is_vip) VALUES (?, ?, 0)", (user_id, FREE_LIMIT))
        conn.commit()
        conn.close()
        return FREE_LIMIT, 0
    conn.close()
    return row

def set_vip(user_id: int):
    conn = sqlite3.connect("users.db")
    conn.execute("INSERT OR IGNORE INTO users (user_id, uses_left, is_vip) VALUES (?, 3, 1)", (user_id,))
    conn.execute("UPDATE users SET is_vip = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

# --- ЛОГИКА БОТА ---
def get_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Открыть пастер", web_app=WebAppInfo(url=GITHUB_SITE_URL))],
        [InlineKeyboardButton(text=f"⭐ Купить VIP ({VIP_PRICE_STARS} Stars)", callback_data="buy_vip")]
    ])

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    get_user_data(message.from_user.id)
    await message.answer(
        "👋 Привет! Нажми кнопку ниже, чтобы открыть пастер.\n"
        f"🆓 Бесплатно: **{FREE_LIMIT} запуска** с задержкой 15 сек.\n"
        f"💎 VIP за **{VIP_PRICE_STARS} ⭐**: безлимит и без задержек!",
        reply_markup=get_kb(),
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "buy_vip")
async def buy_vip(callback: types.CallbackQuery):
    await callback.message.answer_invoice(
        title="VIP-доступ к пастеру",
        description="Безлимитные запуски без задержек навсегда.",
        payload="vip_forever",
        currency="XTR",
        prices=[LabeledPrice(label="VIP-доступ", amount=VIP_PRICE_STARS)]
    )
    await callback.answer()

@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(query.id, ok=True)

@dp.message(F.successful_payment)
async def success_pay(message: types.Message):
    set_vip(message.from_user.id)
    await message.answer("🎉 **VIP активирован!** Обнови страницу пастера.", reply_markup=get_kb(), parse_mode="Markdown")

# --- API ДЛЯ ТВОЕГО САЙТА НА GITHUB ---
async def handle_check(request):
    data = await request.json()
    user_id = data.get("user_id")
    if not user_id:
        return web.json_response({"error": "Нет ID"}, status=403)
    uses_left, is_vip = get_user_data(int(user_id))
    return web.json_response({
        "is_vip": bool(is_vip),
        "uses_left": uses_left,
        "delay": 0 if is_vip else 15
    })

async def handle_use(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    uses_left, is_vip = get_user_data(user_id)
    if is_vip:
        return web.json_response({"allowed": True, "is_vip": True, "uses_left": 999})
    if uses_left <= 0:
        return web.json_response({"allowed": False, "is_vip": False, "uses_left": 0})
    
    conn = sqlite3.connect("users.db")
    conn.execute("UPDATE users SET uses_left = ? WHERE user_id = ?", (uses_left - 1, user_id))
    conn.commit()
    conn.close()
    return web.json_response({"allowed": True, "is_vip": False, "uses_left": uses_left - 1})

async def handle_ping(request):
    return web.Response(text="Bot & API are running!")

async def main():
    init_db()
    app = web.Application()
    cors = aiohttp_cors.setup(app, defaults={
        "*": aiohttp_cors.ResourceOptions(allow_credentials=True, expose_headers="*", allow_headers="*")
    })
    
    cors.add(app.router.add_post("/api/check_user", handle_check))
    cors.add(app.router.add_post("/api/use_attempt", handle_use))
    app.router.add_get("/", handle_ping)

    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
