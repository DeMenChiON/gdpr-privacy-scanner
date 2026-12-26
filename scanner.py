
import json
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

from playwright.sync_api import sync_playwright

# Новые модули
from scenario import run_scenario_v2
from tracker_changes import classify_cookies

# Уже существующие модули
from trackers import analyze_scenario
from privacy_policy import find_privacy_policy
from consent import find_cookie_banner


def normalize_url(url):

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
    ):
        raise ValueError("Invalid website URL")

    return url


def scan_website(url):
    """Запускаем все проверки одного сайта."""

    url = normalize_url(url)

    result = {
        "scan_id": str(uuid4()),
        "website": url,
        "scanned_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "measurement_method": "before_after_action",
                "cookie_banner": {
            "status": "not_checked",
            "detected": False,
            "count": 0,
            "banners": []
        },
        "privacy_policy": {
            "status": "not_checked",
            "detected": False,
            "links": []
        },
        "scenarios": {},
        "limitations": [
            "Consent interactions may be partial.",
            "Known services use a limited domain list.",
            "Before and after request periods are different.",
            "Results do not establish GDPR violations."
        ]
    }

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        try:
            # ---------------------------------
            # 1. Проверяем Privacy Policy
            # ---------------------------------

            print("\nПроверяем Privacy Policy...")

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

                policy = find_privacy_policy(page)
                policy["status"] = "completed"

                result["privacy_policy"] = policy

                print(
                    "Privacy Policy найдена:",
                    policy["detected"]
                )

            except Exception as error:

                result["privacy_policy"] = {
                    "status": "failed",
                    "detected": False,
                    "links": [],
                    "error": str(error)
                }

                print("Ошибка Privacy Policy:", error)

            finally:
                context.close()

            # ---------------------------------
            # Проверяем cookie-баннер
            # ---------------------------------

            print("\nПроверяем cookie-баннер...")

            banner_context = browser.new_context()

            try:
                banner_page = banner_context.new_page()

                banner_page.goto(
                    url,
                    wait_until="commit",
                    timeout=30000
                )

                try:
                    banner_page.wait_for_load_state(
                        "domcontentloaded",
                        timeout=15000
                    )
                except Exception:
                    pass

                banner_page.wait_for_timeout(3000)

                # Повторяем поиск при временной ошибке
                last_error = None

                for attempt in range(3):

                    try:
                        detection = find_cookie_banner(
                            banner_page
                        )

                        # Сохраняем только нужные сведения
                        banner_items = []

                        for banner in detection.get(
                            "banners", []
                        ):
                            banner_items.append({
                                "language": banner.get(
                                    "language"
                                ),
                                "buttons": banner.get(
                                    "buttons", []
                                )
                            })

                        result["cookie_banner"] = {
                            "status": "completed",
                            "detected": (
                                len(banner_items) > 0
                            ),
                            "count": len(banner_items),
                            "banners": banner_items
                        }

                        print(
                            "Найдено кандидатов в баннеры:",
                            len(banner_items)
                        )

                        break

                    except Exception as error:
                        last_error = str(error)

                        print(
                            "Ошибка поиска баннера:",
                            last_error
                        )

                        banner_page.wait_for_timeout(1000)

                else:
                    result["cookie_banner"] = {
                        "status": "failed",
                        "detected": False,
                        "count": 0,
                        "banners": [],
                        "error": last_error
                    }

            except Exception as error:

                result["cookie_banner"] = {
                    "status": "failed",
                    "detected": False,
                    "count": 0,
                    "banners": [],
                    "error": str(error)
                }

                print("Проверка баннера не удалась:", error)

            finally:
                banner_context.close()


            # ---------------------------------
            # 2. Выполняем три сценария
            # ---------------------------------

            for name in [
                "baseline",
                "accept",
                "reject"
            ]:

                scenario = run_scenario_v2(
                    browser,
                    url,
                    name
                )

                # Если сценарий завершился ошибкой,
                # не записываем нули вместо измерений
                if (
                    "before" not in scenario
                    or "after" not in scenario
                    or "comparison" not in scenario
                ):
                    result["scenarios"][name] = {
                        "status": "failed",
                        "error": scenario.get("error"),
                        "cookies_count": None,
                        "requests_count": None,
                        "known_services_count": None,
                        "known_services": [],
                        "consent_action": None,
                        "before": None,
                        "after": None,
                        "comparison": None,
                        "new_known_cookies": [],
                        "new_known_cookies_count": None
                    }

                    continue

                before = scenario["before"]
                after = scenario["after"]
                comparison = scenario["comparison"]

                # ---------------------------------
                # 3. Классифицируем новые cookies
                # ---------------------------------

                new_known_cookies = classify_cookies(
                    comparison["new_cookies"]
                )

                # ---------------------------------
                # 4. Анализируем известные сервисы
                # ---------------------------------

                # Используем cookies из конечного
                # состояния и запросы обоих этапов.
                #
                # Это позволяет сохранить совместимость
                # с существующим trackers.py.
                tracker_input = {
                    "scenario": name,
                    "status": scenario["status"],
                    "cookies": after["cookies"],
                    "network_requests": (
                        before["network_requests"]
                        + after["network_requests"]
                    )
                }

                tracker_result = analyze_scenario(
                    tracker_input
                )

                # ---------------------------------
                # 5. Формируем результат сценария
                # ---------------------------------

                result["scenarios"][name] = {
                    "status": scenario["status"],

                    # Поля для старого интерфейса
                    "cookies_count": after["cookies_count"],
                    "requests_count": (
                        before["requests_count"]
                        + after["requests_count"]
                    ),
                    "known_services_count": (
                        tracker_result["tracker_count"]
                    ),
                    "known_services": (
                        tracker_result["trackers"]
                    ),

                    # Поле для старого интерфейса
                    "consent_action": scenario.get(
                        "consent_action"
                    ),

                    # Новые поля версии 2
                    "before": before,
                    "after": after,
                    "comparison": comparison,
                    "new_known_cookies": new_known_cookies,
                    "new_known_cookies_count": len(
                        new_known_cookies
                    )
                }

        finally:
            browser.close()

    return result


def main():

    url = input("Введите адрес сайта: ")

    try:
        result = scan_website(url)

    except Exception as error:
        print("Ошибка сканирования:", error)
        return

    # Сохраняем единый отчёт
    with open(
        "unified_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n=== ИТОГОВЫЙ ОТЧЁТ V2 ===")
    print("Сайт:", result["website"])

    policy = result["privacy_policy"]

    print(
        "Privacy Policy:",
        policy["detected"],
        "| Статус:",
        policy["status"]
    )

    for name, scenario in result["scenarios"].items():

        print(f"\n--- {name.upper()} ---")

        print("Статус:", scenario["status"])

        comparison = scenario["comparison"]

        if comparison is None:
            print("Измерение не выполнено")
            continue

        print(
            "Cookies до:",
            scenario["before"]["cookies_count"]
        )

        print(
            "Cookies после:",
            scenario["after"]["cookies_count"]
        )

        print(
            "Новых cookies:",
            comparison["new_count"]
        )

        print(
            "Известных новых cookies:",
            scenario["new_known_cookies_count"]
        )

        print(
            "Известных сервисов:",
            scenario["known_services_count"]
        )

    print("\nОтчёт: unified_report.json")


if __name__ == "__main__":
    main()
