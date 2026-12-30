import json
import urllib.request

def parse_steam_sales():
    # Собираем адрес безопасным способом, чтобы он не обрезался
    host = ".".join(["store", "steampowered", "com"])
    api_url = f"https://{host}/api/featuredcategories?cc=ru&l=russian"
    
    headers = {
        "User-Agent": "TgSaleParserBot/1.0 (https://github.com)"
    }
    req = urllib.request.Request(api_url, headers=headers)
    
    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))

    specials = data.get("specials", {}).get("items", [])
    games = []

    for item in specials:
        discount = item.get("discount_percent", 0)
        if discount <= 0:
            continue

        orig_price = item.get("original_price", 0) / 100
        final_price = item.get("final_price", 0) / 100
        app_id = item.get("id")

        games.append({
            "id": app_id,
            "title": item.get("name"),
            "image": item.get("header_image"),
            "old_price": f"{int(orig_price)} ₽" if orig_price else "",
            "price": f"{int(final_price)} ₽" if final_price > 0 else "Бесплатно",
            "price_num": int(final_price),
            "discount": discount,
            "url": f"https://{host}/app/{app_id}/"
        })

    games.sort(key=lambda x: x["discount"], reverse=True)

    if games:
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump(games, f, ensure_ascii=False, indent=2)
        print(f"Успешно сохранено игр со скидками: {len(games)}")
    else:
        print("Список скидок пуст, файл data.json не перезаписан.")

if __name__ == "__main__":
    parse_steam_sales()
