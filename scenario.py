
import json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

from consent_flow import handle_consent_flow


# Убираем значения cookies из отчёта
def safe_cookie(cookie):
    return {
        "name": cookie["name"],
        "domain": cookie["domain"],
        "path": cookie["path"],
        "secure": cookie["secure"],
        "httpOnly": cookie["httpOnly"]
    }


# Определяем уникальную cookie
def cookie_key(cookie):
    return (
        cookie["name"],
        cookie["domain"],
        cookie["path"]
    )


# Сравниваем два состояния
def compare_cookies(before, after):

    before_keys = {
        cookie_key(cookie)
        for cookie in before
    }

    after_keys = {
        cookie_key(cookie)
        for cookie in after
    }

    new_keys = after_keys - before_keys
    removed_keys = before_keys - after_keys

    new_cookies = [
        safe_cookie(cookie)
        for cookie in after
        if cookie_key(cookie) in new_keys
    ]

    removed_cookies = [
        safe_cookie(cookie)
        for cookie in before
        if cookie_key(cookie) in removed_keys
    ]

    return {
        "new_cookies": new_cookies,
        "removed_cookies": removed_cookies,
        "new_count": len(new_cookies),
        "removed_count": len(removed_cookies)
    }


# Открываем сайт
def open_website(page, url):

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
        print("Не дождались DOMContentLoaded")

    page.wait_for_timeout(3000)


# Проверяем один сценарий
def run_scenario_v2(browser, url, scenario_name):

    print(f"\n--- {scenario_name.upper()} ---")

    # Новая независимая сессия
    context = browser.new_context()
    page = context.new_page()

    # Разделяем запросы на два этапа
    requests_before = []
    requests_after = []

    phase = "before"

    def record_request(request):

        domain = urlparse(request.url).hostname

        item = {
            "domain": domain,
            "resource_type": request.resource_type
        }

        if phase == "before":
            requests_before.append(item)
        else:
            requests_after.append(item)

    page.on("request", record_request)

    try:
        # Первый этап: открытие сайта
        open_website(page, url)

        # Сохраняем cookies до действия
        before = context.cookies()

        print("Cookies до:", len(before))
        print("Запросы до:", len(requests_before))

        # Все следующие запросы записываем отдельно
        phase = "after"

        consent_result = None
        status = "baseline"

        
        # Второй этап: взаимодействие
        if scenario_name in ["accept", "reject"]:

            try:
                # Обрабатываем несколько баннеров
                consent_result = handle_consent_flow(
                    page,
                    scenario_name,
                    max_attempts=3
                )

                # Сохраняем подробный статус
                status = consent_result["status"]

                print(
                    "Результат согласия:",
                    status
                )

            except Exception as error:

                print("Ошибка обработки согласия:", error)

                consent_result = {
                    "requested_action": scenario_name,
                    "status": "failed",
                    "actions": [],
                    "error": str(error)
                }

                status = "failed"

        else:
            # Baseline: ничего не нажимаем
            page.wait_for_timeout(3000)


        # Сохраняем cookies после действия
        after = context.cookies()

        comparison = compare_cookies(
            before,
            after
        )

        print("Cookies после:", len(after))
        print("Новых cookies:", comparison["new_count"])
        print(
            "Удалённых cookies:",
            comparison["removed_count"]
        )
        print("Запросы после:", len(requests_after))
        print("Статус:", status)

        return {
            "scenario": scenario_name,
            "status": status,
            "initial_url": url,
            "final_url": page.url,
            "consent_action": consent_result,

            "before": {
                "cookies_count": len(before),
                "cookies": [
                    safe_cookie(cookie)
                    for cookie in before
                ],
                "requests_count": len(requests_before),
                "network_requests": requests_before
            },

            "after": {
                "cookies_count": len(after),
                "cookies": [
                    safe_cookie(cookie)
                    for cookie in after
                ],
                "requests_count": len(requests_after),
                "network_requests": requests_after
            },

            "comparison": comparison
        }

    except Exception as error:

        print("Ошибка сценария:", error)

        return {
            "scenario": scenario_name,
            "status": "failed",
            "error": str(error)
        }

    finally:
        context.close()


def main():

    url = input("Введите адрес сайта: ").strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    results = {
        "website": url,
        "measurement_method": "before_after_action",
        "scenarios": []
    }

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        try:
            for name in [
                "baseline",
                "accept",
                "reject"
            ]:

                result = run_scenario_v2(
                    browser,
                    url,
                    name
                )

                results["scenarios"].append(result)

        finally:
            browser.close()

    with open(
        "scenario_v2_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nОтчёт: scenario_v2_results.json")


if __name__ == "__main__":
    main()
