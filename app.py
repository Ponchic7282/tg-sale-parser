Ыdef get_kb(alerts_on=0):
    alert_text = "🔔 Уведомления о скидках 75%+: ВКЛ" if alerts_on else "🔕 Уведомления о скидках 75%+: ВЫКЛ"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Открыть пастер скидок", web_app=WebAppInfo(url=GITHUB_SITE_URL))],
        [InlineKeyboardButton(text=f"⭐ Купить VIP ({VIP_PRICE_STARS} Stars)", callback_data="buy_vip")],
        [InlineKeyboardButton(text=alert_text, callback_data="toggle_alerts")]
    ])

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    _, _, alerts_on = get_user_data(message.from_user.id)
    await message.answer(
        "👋 Привет! Это парсер горячих скидок Steam.\n\n"
        f"🆓 Бесплатно: **{FREE_LIMIT} запуска** с задержкой 15 сек.\n"
        f"💎 VIP за **{VIP_PRICE_STARS} ⭐**: безлимит, без задержек, фильтры и авто-уведомления о скидках от 75%!",
        reply_markup=get_kb(alerts_on),
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "toggle_alerts")
async def toggle_alerts(callback: types.CallbackQuery):
    _, is_vip, alerts_on = get_user_data(callback.from_user.id)
    if not is_vip:
        await callback.answer("🔒 Уведомления о супер-скидках доступны только для VIP!", show_alert=True)
        return
    new_state = 0 if alerts_on else 1
    conn = sqlite3.connect("users.db")
    conn.execute("UPDATE users SET alerts_on = ? WHERE user_id = ?", (new_state, callback.from_user.id))
    conn.commit()
    conn.close()
    await callback.message.edit_reply_markup(reply_markup=get_kb(new_state))
    await callback.answer("Настройки уведомлений обновлены!")

@dp.callback_query(F.data == "buy_vip")
async def buy_vip(callback: types.CallbackQuery):
    await callback.message.answer_invoice(
        title="VIP-доступ к пастеру Steam",
        description="Безлимит, без задержек, VIP-фильтры и уведомления о скидках 75%+.",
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
    await message.answer("🎉 **VIP активирован!** Теперь тебе доступны фильтры, безлимит и уведомления!", reply_markup=get_kb(1), parse_mode="Markdown")

async def vip_notifier_loop():
    sent_ids = set()
    while True:
        await asyncio.sleep(3600)
        deals = fetch_fresh_deals()
        hot_deals = [d for d in deals if d.get("discount", 0) >= 75 and d.get("id") not in sent_ids]
        if not hot_deals:
            continue
        conn = sqlite3.connect("users.db")
        vip_users = [row[0] for row in conn.execute("SELECT user_id FROM users WHERE is_vip = 1 AND alerts_on = 1").fetchall()]
        conn.close()
        for deal in hot_deals[:3]:
            sent_ids.add(deal.get("id"))
            text = f"🔥 **Супер-скидка -{deal['discount']}%!**\n🎮 {deal['title']}\n💰 Цена: **{deal['price']}** (было {deal['old_price']})\n🔗 [Открыть в Steam]({deal['url']})"
            for uid in vip_users:
                try:
                    await bot.send_message(uid, text, parse_mode="Markdown", disable_web_page_preview=False)
                except Exception:
                    pass

async def handle_check(request):
    data = await request.json()
    user_id = verify_telegram_user(data.get("initData", ""))
    if not user_id:
        return web.json_response({"error": "Доступ разрешён только внутри Telegram бота!"}, status=403)
    uses_left, is_vip, _ = get_user_data(user_id)
    return web.json_response({"is_vip": bool(is_vip), "uses_left": uses_left, "delay": 0 if is_vip else 15})

async def handle_use(request):
    data = await request.json()
    user_id = verify_telegram_user(data.get("initData", ""))
    if not user_id:
        return web.json_response({"error": "Поддельный запрос или открыто вне Telegram"}, status=403)
    uses_left, is_vip, _ = get_user_data(user_id)
    if not is_vip:
        if uses_left <= 0:
            return web.json_response({"allowed": False, "error": "Бесплатные попытки закончились! Купи VIP в боте."}, status=402)
        conn = sqlite3.connect("users.db")
        conn.execute("UPDATE users SET uses_left = ? WHERE user_id = ?", (uses_left - 1, user_id))
        conn.commit()
        conn.close()
        uses_left -= 1

    parser_data = fetch_fresh_deals()
    return web.json_response({"allowed": True, "is_vip": bool(is_vip), "uses_left": 999 if is_vip else uses_left, "items": parser_data})

async def handle_ping(request):
    return web.Response(text="Bot & Secure API are running!")

@web.middleware
async def cors_middleware(request, handler):
    if request.method == "OPTIONS":
        response = web.Response(status=200)
    else:
        try:
            response = await handler(request)
        except web.HTTPException as ex:
            response = ex
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

async def main():
    init_db()
    app = web.Application(middlewares=[cors_middleware])
    
    app.router.add_post("/api/check_user", handle_check)
    app.router.add_post("/api/use_attempt", handle_use)
    app.router.add_get("/", handle_ping)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", 8080)))
    await site.start()

    asyncio.create_task(vip_notifier_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
