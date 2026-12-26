
import json


# Небольшая база известных сервисов.
# Категории являются предварительными.
KNOWN_TRACKERS = {


    "casalemedia.com": {
        "name": "Index Exchange",
        "category": "advertising"
    },
    "adnxs.com": {
        "name": "Microsoft Advertising / Xandr",
        "category": "advertising"
    },


    "doubleclick.net": {
        "name": "Google advertising",
        "category": "advertising"
    },
    "adform.net": {
        "name": "Adform",
        "category": "advertising"
    },
    "bidswitch.net": {
        "name": "BidSwitch",
        "category": "advertising"
    },
    "openx.net": {
        "name": "OpenX",
        "category": "advertising"
    },
    "rubiconproject.com": {
        "name": "Magnite / Rubicon",
        "category": "advertising"
    },
    "scorecardresearch.com": {
        "name": "Comscore",
        "category": "analytics"
    },
    "google-analytics.com": {
        "name": "Google Analytics",
        "category": "analytics"
    },
    "dotmetrics.net": {
        "name": "Dotmetrics",
        "category": "analytics"
    }
}


# Нормализуем доменное имя
def normalize_domain(domain):
    if not domain:
        return ""

    return domain.lower().strip().strip(".")


# Проверяем домен по нашей базе
def identify_tracker(domain):
    domain = normalize_domain(domain)

    for known_domain, info in KNOWN_TRACKERS.items():

        # Точное совпадение или поддомен
        if (
            domain == known_domain
            or domain.endswith("." + known_domain)
        ):
            return {
                "service": info["name"],
                "category": info["category"],
                "matched_domain": known_domain
            }

    return None


# Анализируем один сценарий
def analyze_scenario(scenario):

    detected = {}

    # Проверяем cookies
    for cookie in scenario.get("cookies", []):

        tracker = identify_tracker(
            cookie.get("domain")
        )

        if tracker is None:
            continue

        domain = tracker["matched_domain"]

        if domain not in detected:
            detected[domain] = {
                "service": tracker["service"],
                "category": tracker["category"],
                "domain": domain,
                "cookies": [],
                "requests_count": 0
            }

        # Сохраняем только название cookie
        cookie_name = cookie.get("name")

        if cookie_name not in detected[domain]["cookies"]:
            detected[domain]["cookies"].append(cookie_name)

    # Проверяем сетевые запросы
    for request in scenario.get("network_requests", []):

        tracker = identify_tracker(
            request.get("domain")
        )

        if tracker is None:
            continue

        domain = tracker["matched_domain"]

        if domain not in detected:
            detected[domain] = {
                "service": tracker["service"],
                "category": tracker["category"],
                "domain": domain,
                "cookies": [],
                "requests_count": 0
            }

        detected[domain]["requests_count"] += 1

    return {
        "scenario": scenario["scenario"],
        "status": scenario.get("status", "unknown"),
        "measurement_available": (
            "cookies" in scenario
            and "network_requests" in scenario
        ),
        "tracker_count": len(detected),
        "trackers": list(detected.values())
    }


def main():

    # Загружаем результаты предыдущего этапа
    with open(
        "scenario_results.json",
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    report = {
        "url": data.get("url"),
        "classification_method": "known_domain_list",
        "scenarios": []
    }

    # Анализируем каждый сценарий
    for scenario in data.get("scenarios", []):

        result = analyze_scenario(scenario)

        report["scenarios"].append(result)

        print(
            "\n---",
            result["scenario"].upper(),
            "---"
        )

        print("Статус:", result["status"])
        print(
            "Известных сервисов:",
            result["tracker_count"]
        )

        for tracker in result["trackers"]:

            print(
                tracker["service"],
                "|",
                tracker["category"],
                "| Cookies:",
                len(tracker["cookies"]),
                "| Requests:",
                tracker["requests_count"]
            )

    # Сохраняем отчёт
    with open(
        "tracker_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nОтчёт сохранён в tracker_results.json")


if __name__ == "__main__":
    main()
