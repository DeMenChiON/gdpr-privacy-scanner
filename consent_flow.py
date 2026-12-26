
from playwright.sync_api import sync_playwright

from consent import (
    find_cookie_banner,
    click_consent_button
)



def check_banners(page, max_retries=3):
    """Проверяем баннеры с повторными попытками."""

    last_error = None

    for attempt in range(max_retries):

        if page.is_closed():
            return {
                "success": False,
                "count": None,
                "error": "Page is closed"
            }

        try:
            result = find_cookie_banner(page)

            return {
                "success": True,
                "count": result.get("count", 0)
            }

        except Exception as error:
            last_error = str(error)

            print(
                f"Ошибка поиска баннеров "
                f"(попытка {attempt + 1}):",
                last_error
            )

            # Даём странице время обновиться
            try:
                page.wait_for_timeout(1000)
            except Exception:
                break

    return {
        "success": False,
        "count": None,
        "error": last_error
    }



# Обрабатываем несколько cookie-баннеров
def handle_consent_flow(page, action, max_attempts=3):

    if action not in ("accept", "reject"):
        raise ValueError("Action must be accept or reject")

    print("\nОбрабатываем согласие:", action)

    actions = []
    used_buttons = set()

    status = "partial"

    for attempt in range(max_attempts):

        print(f"\nПопытка {attempt + 1}")

        if page.is_closed():
            status = "failed"
            break

        # Проверяем наличие баннеров
        banners = check_banners(page)

        if not banners["success"]:
            status = "verification_failed"
            break

        print("Обнаружено баннеров:", banners["count"])


        # Диагностика доступных кнопок
        try:
            banner_details = find_cookie_banner(page)

            for index, banner in enumerate(
                banner_details.get("banners", []),
                start=1
            ):
                print(f"\nБаннер {index}:")

                for button in banner.get("buttons", []):
                    print(
                        "  Кнопка:",
                        button.get("text"),
                        "| Действие:",
                        button.get("action")
                    )

        except Exception as error:
            print(
                "Не удалось получить список кнопок:",
                error
            )


        if banners["count"] == 0:
            status = (
                "clicked_unverified"
                if actions
                else "no_banner_detected"
            )
            break

        # Пытаемся нажать Accept или Reject
        try:
            result = click_consent_button(
                page,
                action
            )

        except Exception as error:
            print("Ошибка нажатия:", error)
            status = "failed"
            break

        
        if not result.get("clicked", False):

            print("Подходящая кнопка не найдена")

            # Определяем, есть ли кнопка настроек
            try:
                current = find_cookie_banner(page)

                has_settings = any(
                    button.get("action") == "settings"
                    for banner in current.get("banners", [])
                    for button in banner.get("buttons", [])
                )

            except Exception:
                has_settings = False

            if action == "reject" and has_settings:
                status = "settings_required"
                print(
                    "Для отказа требуется открыть "
                    "и проверить настройки cookies"
                )
            else:
                status = "partial"

            break


        button_text = result.get(
            "button_text", ""
        ).strip()

        print("Нажата кнопка:", button_text)

        actions.append({
            "action": action,
            "button_text": button_text
        })

        # Не нажимаем один и тот же текст
        # бесконечно, если интерфейс не меняется
        normalized_text = button_text.lower()

        if normalized_text in used_buttons:
            print("Повторяется кнопка с тем же текстом")
            status = "partial"
            break

        used_buttons.add(normalized_text)

        # Ожидаем реакцию сайта
        try:
            page.wait_for_timeout(2000)

        except Exception:
            status = "verification_failed"
            break

    # Финальная проверка после всех попыток
    final_banners = (
        check_banners(page)
        if not page.is_closed()
        else {
            "success": False,
            "count": None
        }
    )

    if final_banners["success"]:

        if final_banners["count"] == 0:
            status = (
                "clicked_unverified"
                if actions
                else "no_banner_detected"
            )

        elif actions and status != "settings_required":
            status = "partial"

    # Если не удалось проверить интерфейс,
    # не объявляем действие завершённым
    elif status != "failed":
        status = "verification_failed"

    return {
        "requested_action": action,
        "status": status,
        "attempts": len(actions),
        "actions": actions,
        "remaining_banners": final_banners["count"],
        "verification_success": final_banners["success"]
    }


# Отдельный тест нового алгоритма
def main():

    url = input("Введите адрес сайта: ").strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    action = input(
        "Действие (accept/reject): "
    ).strip().lower()

    if action not in ("accept", "reject"):
        print("Неизвестное действие")
        return

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        context = browser.new_context()

        try:
            page = context.new_page()

            page.goto(
                url,
                wait_until="commit",
                timeout=30000
            )

            try:
                page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=15000
                )
            except Exception:
                pass

            page.wait_for_timeout(3000)

            result = handle_consent_flow(
                page,
                action
            )

            print("\n=== РЕЗУЛЬТАТ ===")
            print("Статус:", result["status"])
            print("Нажатий:", result["attempts"])
            print(
                "Осталось баннеров:",
                result["remaining_banners"]
            )

            for item in result["actions"]:
                print("Кнопка:", item["button_text"])

        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
