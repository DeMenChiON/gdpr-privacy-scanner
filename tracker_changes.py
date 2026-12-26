
import json

from trackers import identify_tracker


# Находим известные сервисы среди cookies
def classify_cookies(cookies):

    detected = []

    for cookie in cookies:

        tracker = identify_tracker(
            cookie.get("domain")
        )

        if tracker is None:
            continue

        detected.append({
            "cookie": cookie["name"],
            "domain": cookie["domain"],
            "service": tracker["service"],
            "category": tracker["category"]
        })

    return detected


def main():

    # Читаем результаты нового сканера
    with open(
        "scenario_v2_results.json",
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    report = {
        "website": data["website"],
        "scenarios": []
    }

    for scenario in data["scenarios"]:

        name = scenario["scenario"]

        print(f"\n--- {name.upper()} ---")

        if "comparison" not in scenario:
            print("Нет данных для анализа")
            continue

        # Получаем cookies, появившиеся
        # после действия
        new_cookies = scenario[
            "comparison"
        ]["new_cookies"]

        # Классифицируем их
        known = classify_cookies(
            new_cookies
        )

        print("Всего новых cookies:", len(new_cookies))
        print("Совпадений с базой:", len(known))

        for item in known:
            print(
                item["cookie"],
                "|",
                item["service"],
                "|",
                item["category"]
            )

        # Сохраняем результат сценария
        report["scenarios"].append({
            "scenario": name,
            "status": scenario["status"],
            "new_cookies_count": len(new_cookies),
            "known_cookie_matches_count": len(known),
            "known_cookies": known
        })

    # Сохраняем новый отчёт
    with open(
        "tracker_changes_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nОтчёт: tracker_changes_results.json")


if __name__ == "__main__":
    main()
