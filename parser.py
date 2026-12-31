import json
import re
import time
import urllib.request


def parse_steam_sales():
    store_host = ".".join(["store", "steampowered", "com"])
    cdn_host = ".".join(["shared", "akamai", "steamstatic", "com"])
    headers = {
        "User-Agent": "TgSaleParserBot/2.0 (https://github.com)"
    }

    urls = [
        f"https://{store_host}/search/results/?query&start=0&count=50&specials=1&cc=ru&l=russian&json=1",
        f"https://{store_host}/search/results/?query&start=0&count=50&specials=1&sort_by=Reviews_DESC&cc=ru&l=russian&json=1"
    ]

    games_dict = {}

    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))

            items = data.get("items", [])
            for item in items:
                logo = item.get("logo", "")
                match = re.search(r"/apps/(\d+)/", logo)
                if not match:
                    continue
                app_id = int(match.group(1))
                if app_id in games_dict:
                    continue

                games_dict[app_id] = {
                    "id": app_id,
                    "title": item.get("name"),
                    "image": f"https://{cdn_host}/store_item_assets/steam/apps/{app_id}/header.jpg",
                    "url": f"https://{store_host}/app/{app_id}/"
                }
            time.sleep(1.5)
        except Exception as e:
            print(f"Ошибка при запросе поиска: {e}")

    all_ids = list(games_dict.keys())
    final_games = []

    for i in range(0, len(all_ids), 40):
        batch = all_ids[i:i + 40]
        ids_str = ",".join(map(str, batch))
        details_url = f"https://{store_host}/api/appdetails?appids={ids_str}&cc=ru&l=russian&filters=price_overview"
        try:
            req = urllib.request.Request(details_url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as response:
                details_data = json.loads(response.read().decode("utf-8"))

            for app_id in batch:
                info = details_data.get(str(app_id), {})
                if not info.get("success"):
                    continue
                price_info = info.get("data", {}).get("price_overview")
                if not price_info:
                    continue

                discount = price_info.get("discount_percent", 0)
                if discount <= 0:
                    continue

                orig_price = price_info.get("initial", 0) / 100
                final_price = price_info.get("final", 0) / 100

                game = games_dict[app_id]
                game["old_price"] = f"{int(orig_price)} ₽" if orig_price else ""
                game["price"] = f"{int(final_price)} ₽" if final_price > 0 else "Бесплатно"
                game["price_num"] = int(final_price)
                game["discount"] = discount
                final_games.append(game)

            time.sleep(1.5)
        except Exception as e:
            print(f"Ошибка получения цен: {e}")

    final_games.sort(key=lambda x: x["discount"], reverse=True)

    if final_games:
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump(final_games, f, ensure_ascii=False, indent=2)
        print(f"Успешно сохранено игр со скидками: {len(final_games)}")
    else:
        print("Список скидок пуст, data.json не перезаписан.")


if __name__ == "__main__":
    parse_steam_sales()
