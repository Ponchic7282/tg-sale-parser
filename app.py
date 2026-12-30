    <script>
        const API_URL = "https://" + ["kw3o-mp2o-dvzm", "gw-1a", "dockhost", "net"].join(".");
        let userDelay = 15;
        let isVip = false;
        let allGames = [];
        let currentFilter = 'all';

        const tg = window.Telegram ? window.Telegram.WebApp : null;

        async function checkAccess() {
            if (!tg || !tg.initData) {
                document.body.innerHTML = "<h3 style='text-align:center;margin-top:40px;'>⛔ Доступ закрыт</h3><p style='text-align:center;color:#94a3b8;'>Откройте этот сайт только через официального бота в Telegram!</p>";
                return;
            }
            try {
                const res = await fetch(`${API_URL}/api/check_user`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ initData: tg.initData })
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error);

                isVip = data.is_vip;
                userDelay = data.delay;

                const badge = document.getElementById("status-badge");
                const info = document.getElementById("info-text");
                const btn = document.getElementById("run-btn");

                if (isVip) {
                    badge.className = "badge vip";
                    badge.innerText = "💎 VIP-ТАРИФ АКТИВЕН";
                    info.innerText = "Безлимитные запуски • Без задержек • Все фильтры открыты";
                    btn.disabled = false;
                    document.getElementById("f-50").innerText = "🔥 Скидка 50%+";
                    document.getElementById("f-500").innerText = "💰 До 500 ₽";
                } else {
                    badge.className = "badge free";
                    badge.innerText = "🆓 БЕСПЛАТНЫЙ ТАРИФ";
                    info.innerText = `Осталось бесплатных запусков: ${data.uses_left} (Задержка: ${userDelay} сек)`;
                    btn.disabled = data.uses_left <= 0;
                    if (data.uses_left <= 0) info.innerText = "❌ Бесплатные попытки закончились! Купи VIP за 15 ⭐ в боте.";
                }
            } catch (err) {
                document.getElementById("info-text").innerText = "Ошибка связи: " + err.message;
            }
        }

        function setFilter(type) {
            if (type !== 'all' && !isVip) {
                if (tg && tg.showAlert) tg.showAlert("🔒 Фильтры доступны только с VIP-подпиской (15 ⭐ в боте)!");
                return;
            }
            currentFilter = type;
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            document.getElementById('f-' + type).classList.add('active');
            renderGames();
        }

        function renderGames() {
            const resultsDiv = document.getElementById("results");
            const query = document.getElementById("search-box").value.toLowerCase();
            resultsDiv.innerHTML = "";

            const filtered = allGames.filter(item => {
                const matchName = (item.title || "").toLowerCase().includes(query);
                if (!matchName) return false;
                if (currentFilter === '50') return (item.discount || 0) >= 50;
                if (currentFilter === '500') return (item.price_num || 9999) <= 500;
                return true;
            });

            if (filtered.length === 0) {
                resultsDiv.innerHTML = "<p style='text-align:center;color:#94a3b8;'>По вашему запросу ничего не найдено.</p>";
                return;
            }

            filtered.forEach(item => {
                const imgHtml = item.image ? `<img src="${item.image}" alt="${item.title}">` : "";
                resultsDiv.innerHTML += `
                    <div class="card">
                        ${imgHtml}
                        <div class="card-body">
                            <div class="card-title">${item.title}</div>
                            <div class="price-row">
                                <span class="discount-tag">-${item.discount}%</span>
                                <div class="prices">
                                    <span class="old-price">${item.old_price || ""}</span>
                                    <span class="new-price">${item.price}</span>
                                </div>
                            </div>
                            ${item.url ? `<a href="${item.url}" target="_blank" class="steam-link">Открыть в Steam ↗</a>` : ""}
                        </div>
                    </div>
                `;
            });
        }

        async function startParser() {
            const btn = document.getElementById("run-btn");
            const resultsDiv = document.getElementById("results");
            btn.disabled = true;

            if (!isVip && userDelay > 0) {
                for (let i = userDelay; i > 0; i--) {
                    resultsDiv.innerHTML = `<p style='text-align:center;color:#fbbf24;'>⏳ Бесплатный режим: ждём ${i} сек...<br><span style='font-size:12px;color:#94a3b8;'>Купи VIP за 15 ⭐ в боте, чтобы убрать ожидание</span></p>`;
                    await new Promise(r => setTimeout(r, 1000));
                }
            }

            resultsDiv.innerHTML = "<p style='text-align:center;'>🔄 Загружаем свежие скидки Steam...</p>";
            const res = await fetch(`${API_URL}/api/use_attempt`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ initData: tg.initData })
            });
            const data = await res.json();

            if (!data.allowed) {
                resultsDiv.innerHTML = `<p style='text-align:center;color:#ef4444;'>${data.error}</p>`;
                return;
            }

            allGames = Array.isArray(data.items) ? data.items : new Array();
            document.getElementById("controls").style.display = "block";
            renderGames();
            checkAccess();
        }

        if (tg) {
            tg.expand();
            checkAccess();
        } else {
            document.getElementById("info-text").innerText = "Ошибка: откройте сайт внутри Telegram";
        }
    </script>
</body>
</html>
