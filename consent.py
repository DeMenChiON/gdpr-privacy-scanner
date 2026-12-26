# Определяем назначение кнопки
def classify_button(text):

    text = " ".join(text.lower().split())

    button_keywords = {
        "settings": [
            "manage options",
            "manage preferences",
            "settings",
            "iestatījumi",
            "настройки",
            "настроить"
        ],
        "reject": [
            "reject",
            "decline",
            "do not agree",
            "disagree",
            "noraidīt",
            "nepiekrītu",
            "отклонить",
            "отказаться",
            "не согласен"
        ],
        "accept": [
            "accept",
            "agree",
            "allow all",
            "piekrist",
            "piekrītu",
            "atļaut",
            "принять",
            "согласен",
            "разрешить"
        ]
    }

    for action, keywords in button_keywords.items():
        for keyword in keywords:
            if keyword in text:
                return action

    return "unknown"

def find_cookie_banner(page):

        cookie_words = [
            "cookie",
            "cookies",
            "sīkdatn",
            "куки",
            "файлы cookie"
        ]

        consent_words = {
            "lv": [
                "piekrist",
                "piekrītu",
                "nepiekrītu",
                "noraidīt",
                "atļaut",
                "iestatījumi"
            ],
            "en": [
                "accept",
                "reject",
                "agree",
                "allow all",
                "decline",
                "manage options",
                "manage preferences",
                "cookie settings"
            ],
            "ru": [
                "принять",
                "отклонить",
                "разрешить",
                "согласен",
                "согласиться",
                "отказаться",
                "настройки"
            ]
        }

        selectors = [
            '[role="dialog"]',
            '[aria-modal="true"]',
            'dialog',
            '[id*="cookie" i]',
            '[class*="cookie" i]',
            '[id*="consent" i]',
            '[class*="consent" i]',
            '[id*="privacy" i]',
            '[class*="privacy" i]',
            '[id*="banner" i]',
            '[class*="banner" i]',
            '[id*="message" i]',
            '[class*="message" i]'
        ]

        # Список всех найденных баннеров
        banners = []

        # Храним уже обработанные тексты
        seen_texts = set()

        # Проверяем страницу и встроенные iframe
        for frame in page.frames:

            for selector in selectors:

                elements = frame.locator(selector)

                for element in elements.all()[:30]:

                    try:
                        if not element.is_visible():
                            continue

                        text = element.inner_text(
                            timeout=1000
                        ).strip()

                        if not text or len(text) > 3000:
                            continue

                        lower_text = " ".join(
                            text.lower().split()
                        )

                        # Проверяем упоминание cookies
                        has_cookie = any(
                            word in lower_text
                            for word in cookie_words
                        )

                        if not has_cookie:
                            continue

                        # Определяем язык
                        language = "unknown"

                        for lang, words in consent_words.items():
                            if any(
                                word in lower_text
                                for word in words
                            ):
                                language = lang
                                break

                        if language == "unknown":
                            continue

                        # Пропускаем повторяющиеся тексты
                        if lower_text in seen_texts:
                            continue

                        # Ищем кнопки внутри баннера
                        buttons = []

                        button_elements = element.locator(
                            'button, [role="button"], a'
                        )

                        for button in button_elements.all():

                            if not button.is_visible():
                                continue

                            button_text = button.inner_text(
                                timeout=1000
                            ).strip()

                            if not button_text:
                                continue

                            action = classify_button(button_text)

                            buttons.append({
                                "text": button_text,
                                "action": action
                            })

                        # Проверяем наличие элементов согласия
                        has_consent_action = any(
                            button["action"] != "unknown"
                            for button in buttons
                        )

                        if not has_consent_action:
                            continue

                        # Запоминаем обработанный текст
                        seen_texts.add(lower_text)

                        # Добавляем баннер в список
                        banners.append({
                            "language": language,
                            "text": text[:1500],
                            "buttons": buttons,
                            "selector": selector
                        })

                    except Exception:
                        continue

        # Возвращаем все найденные баннеры
        return {
            "detected": len(banners) > 0,
            "count": len(banners),
            "banners": banners
        }

# Выполняем выбранное действие на cookie-баннере
def click_consent_button(page, action):

    # Проверяем допустимость действия
    if action not in ["accept", "reject", "settings"]:
        return {
            "clicked": False,
            "action": action,
            "reason": "Unsupported action"
        }

    # Получаем информацию о найденных баннерах
    cookie_banner = find_cookie_banner(page)

    # Перебираем найденные баннеры
    for banner in cookie_banner["banners"]:

        # Перебираем кнопки баннера
        for button in banner["buttons"]:

            # Ищем кнопку нужного назначения
            if button["action"] != action:
                continue

            button_text = button["text"]

            # Проверяем страницу и iframe
            for frame in page.frames:

                # Ищем элементы найденного баннера
                elements = frame.locator(
                    banner["selector"]
                )

                for element in elements.all()[:30]:

                    try:
                        if not element.is_visible():
                            continue

                        # Ищем кнопку с точным текстом
                        buttons = element.get_by_text(
                            button_text,
                            exact=True
                        )

                        for candidate in buttons.all():

                            try:
                                if not candidate.is_visible():
                                    continue

                                # Проверяем доступность
                                # кнопки без нажатия
                                candidate.click(
                                    trial=True,
                                    timeout=1500
                                )

                                # Нажимаем кнопку
                                candidate.click(
                                    timeout=2000
                                )

                                return {
                                    "clicked": True,
                                    "action": action,
                                    "button_text": button_text
                                }

                            except Exception:
                                continue

                    except Exception:
                        continue

    # Если подходящая кнопка не найдена
    # или недоступна для нажатия
    return {
        "clicked": False,
        "action": action,
        "reason": "No accessible matching button"
    }

# Отклоняем отдельные категории cookies
# на странице настроек BBC
def reject_bbc_settings(page):

    results = []

    categories = {
        "functional": "#personalisationfalse",
        "performance": "#performancefalse"
    }

    for category, selector in categories.items():

        try:
            # Находим переключатель
            radio = page.locator(selector)

            # Проверяем наличие элемента
            if radio.count() != 1:
                results.append({
                    "category": category,
                    "success": False,
                    "reason": "Element not found or ambiguous"
                })

                continue

            # Проверяем состояние до изменения
            before = radio.is_checked(timeout=3000)

            # Выбираем вариант отказа
            radio.check(timeout=3000)

            # Ждём сохранения настройки
            page.wait_for_timeout(1000)

            # Проверяем состояние после изменения
            after = radio.is_checked(timeout=3000)

            results.append({
                "category": category,
                "checked_before": before,
                "checked_after": after,
                "success": after
            })

        except Exception as error:

            results.append({
                "category": category,
                "success": False,
                "reason": str(error)
            })

    return results
