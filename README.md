# Website Privacy Scanner

A local Python application for a preliminary assessment of website privacy behaviour. It uses Streamlit for the interface and Playwright to run Chromium.

## Run locally

Use a desktop session with Python 3 and a graphical display. Chromium opens in a visible window. The commands below are for macOS or Linux, starting in the repository directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m streamlit run app.py
```

On Windows, create the environment with `py -m venv .venv`, then activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`. Run the same three `python -m` commands.

## Assess a website

Enter a website URL and select **Scan Website**. Leave the Chromium window open while the assessment runs. The scanner checks for potential privacy policy links and cookie banners, then visits the website in a fresh browser context for each scenario.

| Scenario | Action |
| --- | --- |
| Baseline | Observe the page without interacting with the banner. |
| Accept | Attempt to accept cookies using the detected controls. |
| Reject | Attempt to reject cookies using the detected controls. |

Review the interaction status alongside the cookie counts, network requests and known service matches. Select **Download JSON Report** to save the results locally. Review reports before sharing them as they may contain website URLs and other browsing data.

## Interpreting the results

A click does not establish that the website saved or applied a preference. Page content, network timing and observation periods can vary across visits. A missing match may reflect the limited list of known domains. The scanner does not determine GDPR compliance.

## Source files

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit interface and JSON download |
| `scanner.py` | URL handling, browser lifecycle and report assembly |
| `privacy_policy.py` | Identification of potential privacy policy links |
| `consent.py` | Banner and consent control detection |
| `consent_flow.py` | Consent interaction attempts and outcomes |
| `scenario.py` | Scenario execution, network observations and cookie comparison |
| `trackers.py` | Matching domains against a local service list |
| `tracker_changes.py` | Classification of cookies by service |
