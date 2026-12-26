
import json
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright



PRIVACY_KEYWORDS = [
    # English
    "privacy policy",
    "privacy notice",
    "data protection",
    "privacy statement",

    # Latvian
    "privātuma politika",
    "privātuma paziņojums",
    "privātuma atruna",
    "personas datu aizsardzība",
    "personas datu apstrāde",

    # Latvian URL variations
    "privatuma-politika",
    "privatuma-atruna",
    "privatuma-pazinojums",

    # Russian
    "политика конфиденциальности",
    "защита персональных данных",
    "обработка персональных данных"
]

def find_privacy_policy(page):

    found_links = []
    seen_urls = set()

    # Получаем все ссылки страницы
    links = page.locator("a[href]").all()

    for link in links:

        try:
            text = link.inner_text(timeout=2000).strip()
            href = link.get_attribute("href", timeout=2000)

            if not href:
                continue

            # Проверяем текст и адрес ссылки
            search_text = (
                text + " " + href
            ).lower()

            matches = any(
                keyword in search_text
                for keyword in PRIVACY_KEYWORDS
            )

            if not matches:
                continue

            # Преобразуем относительный адрес в абсолютный
            full_url = urljoin(page.url, href)

            # Принимаем только HTTP(S)-ссылки
            if urlparse(full_url).scheme not in [
                "http",
                "https"
            ]:
                continue

            if full_url in seen_urls:
                continue

            seen_urls.add(full_url)

            found_links.append({
                "text": text,
                "url": full_url
            })

        except Exception:
            # Пропускаем недоступные элементы
            continue

    return {
        "detected": len(found_links) > 0,
        "count": len(found_links),
        "links": found_links
    }


def main():

    url = input("Введите адрес сайта: ").strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        try:
            page = browser.new_page()

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            page.wait_for_timeout(3000)

            result = find_privacy_policy(page)

        finally:
            browser.close()

    print("\n--- Privacy Policy ---")
    print("Найдена:", result["detected"])
    print("Количество ссылок:", result["count"])

    for link in result["links"]:
        print(
            link["text"],
            "->",
            link["url"]
        )

    with open(
        "privacy_policy_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            {
                "website": url,
                "privacy_policy": result
            },
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nОтчёт сохранён!")


if __name__ == "__main__":
    main()
