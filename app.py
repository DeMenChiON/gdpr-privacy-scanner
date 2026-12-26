
import json

import streamlit as st

from scanner import scan_website


# Настройки приложения
st.set_page_config(
    page_title="Website Privacy Scanner",
    page_icon="🔐",
    layout="wide"
)


# Заголовок
st.title("🔐 Website Privacy Scanner")
st.write("Automated Website Privacy Assessment Tool")

st.caption(
    "Analyze cookies, consent interactions, "
    "known tracking services, and privacy policy links."
)


# Сохраняем результаты после сканирования
if "result" not in st.session_state:
    st.session_state.result = None


# Форма ввода сайта
with st.form("scan_form"):

    url = st.text_input(
        "Website URL",
        value="https://www.bbc.com"
    )

    start = st.form_submit_button(
        "🔍 Scan Website",
        use_container_width=True
    )


# Запуск сканирования
if start:

    # Убираем результаты предыдущей проверки
    st.session_state.result = None

    if not url.strip():
        st.error("Please enter a website URL.")

    else:
        try:
            with st.spinner("Scanning website..."):
                result = scan_website(url)

            st.session_state.result = result
            st.success("Scan completed!")

        except Exception as error:
            st.error(f"Scan failed: {error}")


# Отображаем результаты, если они существуют
result = st.session_state.result

if result is not None:

    st.divider()

    st.header("Assessment Results")
    st.write("**Website:**", result["website"])

    # --------------------------------------
    # PRIVACY POLICY
    # --------------------------------------


    # --------------------------------------
    # COOKIE BANNER DETECTION
    # --------------------------------------

    st.subheader("Cookie Banner Detection")

    banner_result = result.get("cookie_banner", {})

    banner_status = banner_result.get(
        "status", "not_checked"
    )

    if banner_status == "completed":

        if banner_result.get("detected", False):

            st.success("Cookie banner detected")

            st.metric(
                "Detected banner candidates",
                banner_result.get("count", 0)
            )

            # Готовим таблицу найденных кнопок
            button_rows = []

            for index, banner in enumerate(
                banner_result.get("banners", []),
                start=1
            ):

                language = banner.get("language") or "unknown"

                for button in banner.get("buttons", []):

                    button_rows.append({
                        "Banner": index,
                        "Language": language,
                        "Button": button.get("text", ""),
                        "Action": button.get(
                            "action", "unknown"
                        )
                    })

            if button_rows:

                st.write("**Detected buttons**")

                st.dataframe(
                    button_rows,
                    hide_index=True,
                    use_container_width=True
                )

        else:

            st.warning(
                "No cookie banner detected. "
                "A banner may still exist."
            )

    elif banner_status == "failed":

        st.warning(
            "Cookie banner detection could not "
            "be completed."
        )

    else:

        st.info("Cookie banner was not checked.")

    st.caption(
        "Detection is based on text and HTML "
        "heuristics and may include false positives "
        "or miss some consent interfaces."
    )


    st.subheader("Privacy Policy")

    policy = result["privacy_policy"]

    if policy["status"] == "completed":

        if policy["detected"]:
            st.success("Privacy Policy link detected")

            for link in policy.get("links", []):
                st.link_button(
                    link.get("text") or "Open Privacy Policy",
                    link["url"]
                )

        else:
            st.warning(
                "No matching privacy policy link found. "
                "This does not prove that a policy is absent."
            )

    else:
        st.warning("Privacy Policy check was not completed.")


    # --------------------------------------
    # CONSENT SCENARIOS
    # --------------------------------------

    st.subheader("Consent Scenarios")

    scenarios = result["scenarios"]

    names = ["baseline", "accept", "reject"]

    columns = st.columns(3)

    for column, name in zip(columns, names):

        scenario = scenarios.get(name, {})

        with column:

            st.markdown(f"### {name.title()}")

            cookies = scenario.get("cookies_count")
            requests = scenario.get("requests_count")
            services = scenario.get("known_services_count")

            st.metric(
                "Cookies",
                cookies if cookies is not None else "N/A"
            )

            st.metric(
                "Network Requests",
                requests if requests is not None else "N/A"
            )

            st.metric(
                "Known Services",
                services if services is not None else "N/A"
            )

            status = scenario.get("status", "unknown")

            
            if status == "clicked_unverified":

                st.success("Consent buttons clicked")

                st.caption(
                    "All detected consent banners disappeared, "
                    "but saved preferences were not verified."
                )

            elif status == "settings_required":

                st.warning("Additional settings required")

                st.caption(
                    "A direct rejection was not available "
                    "for every detected consent interface."
                )

            elif status == "partial":

                st.warning("Partial consent interaction")

            elif status == "failed":

                st.error("Scenario failed")

            elif status == "baseline":

                st.info("No consent action performed")

            else:

                st.info(f"Status: {status}")



    # Объясняем ограничения сценариев
    with st.expander("What do the scenario statuses mean?"):

        st.write(
            "**Baseline:** website is visited without "
            "clicking consent buttons."
        )

        st.write(
            "**Partial:** a consent button was clicked, "
            "but the interaction was not fully completed."
        )

        st.write(
            "**Failed:** the requested interaction "
            "or measurement could not be completed."
        )

        st.write(
            "A successful click does not guarantee "
            "that all consent settings were applied."
        )

        st.write(
            "**Clicked (unverified):** all detected "
            "consent banners disappeared after clicking, "
            "but saved consent preferences were not checked."
        )

        st.write(
            "**Settings required:** at least one consent "
            "interface requires additional settings "
            "to complete the requested rejection."
        )



    # --------------------------------------
    # COMPARISON CHARTS
    # --------------------------------------


    # --------------------------------------
    # COOKIE CHANGES — BEFORE / AFTER
    # --------------------------------------

    st.subheader("Cookie Changes")

    st.caption(
        "Comparison of browser cookies before "
        "and after the consent interaction."
    )

    change_rows = []
    known_cookie_rows = []

    for name in ["baseline", "accept", "reject"]:

        scenario = result["scenarios"].get(name, {})

        before = scenario.get("before")
        after = scenario.get("after")
        comparison = scenario.get("comparison")

        # Пропускаем сценарии без измерений
        if not before or not after or not comparison:
            continue

        change_rows.append({
            "Scenario": name.title(),
            "Before": before["cookies_count"],
            "After": after["cookies_count"],
            "New": comparison["new_count"],
            "Removed": comparison["removed_count"],
            "Known Cookie Matches": scenario.get(
                "new_known_cookies_count", 0
            )
        })

        # Собираем новые cookies известных сервисов
        for cookie in scenario.get("new_known_cookies", []):

            known_cookie_rows.append({
                "Scenario": name.title(),
                "Cookie": cookie["cookie"],
                "Domain": cookie["domain"],
                "Service": cookie["service"],
                "Category": cookie["category"]
            })

    if change_rows:

        st.write("**Cookie measurements**")

        st.dataframe(
            change_rows,
            hide_index=True,
            use_container_width=True
        )

        st.write("**Cookies before and after**")

        st.bar_chart(
            change_rows,
            x="Scenario",
            y=["Before", "After"],
            stack=False
        )

    else:
        st.info("No before/after measurements available.")

    st.subheader("New Cookies — Known Services")

    if known_cookie_rows:

        st.dataframe(
            known_cookie_rows,
            hide_index=True,
            use_container_width=True
        )

    else:
        st.info(
            "No new cookies matched the current "
            "known service domain list."
        )

    st.caption(
        "These are domain-list matches, not "
        "confirmed GDPR violations. Partial consent "
        "scenarios remain unverified."
    )


    st.subheader("Scenario Comparison")

    chart_rows = []

    for name in names:

        scenario = scenarios.get(name, {})

        cookies = scenario.get("cookies_count")
        requests = scenario.get("requests_count")

        if cookies is not None and requests is not None:

            chart_rows.append({
                "Scenario": name.title(),
                "Cookies": cookies,
                "Network Requests": requests
            })

    if chart_rows:

        st.write("**Cookies by scenario**")

        st.bar_chart(
            chart_rows,
            x="Scenario",
            y="Cookies"
        )

        st.write("**Network requests by scenario**")

        st.bar_chart(
            chart_rows,
            x="Scenario",
            y="Network Requests"
        )

        st.caption(
            "Counts may vary between scans. "
            "Partial scenarios are not equivalent "
            "to fully verified consent choices."
        )

    else:
        st.info("No scenario measurements available.")


    # --------------------------------------
    # TRACKING SERVICES
    # --------------------------------------

    st.subheader("Known Tracking Services")

    tracker_rows = []

    for name in names:

        scenario = scenarios.get(name, {})

        for tracker in scenario.get("known_services", []):

            tracker_rows.append({
                "Scenario": name.title(),
                "Service": tracker["service"],
                "Category": tracker["category"],
                "Domain": tracker["domain"],
                "Cookies": len(tracker.get("cookies", [])),
                "Requests": tracker.get("requests_count", 0)
            })

    if tracker_rows:

        st.dataframe(
            tracker_rows,
            hide_index=True
        )

    else:
        st.info(
            "No matches found in the current "
            "limited tracker domain list."
        )


    # --------------------------------------
    # EXPORT
    # --------------------------------------

    st.subheader("Export Report")

    report_json = json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    )

    st.download_button(
        "📥 Download JSON Report",
        data=report_json,
        file_name="privacy_assessment_report.json",
        mime="application/json",
        use_container_width=True
    )

    st.info(
        "This tool reports selected technical privacy "
        "signals. Results do not establish GDPR "
        "compliance or a legal violation."
    )
