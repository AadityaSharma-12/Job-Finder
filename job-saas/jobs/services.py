import requests
import json
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "mistral"


# -----------------------------
# 1️⃣ Parse user query with Ollama
# -----------------------------
def parse_job_query(user_query):

    prompt = f"""
    Extract structured job search info from this query:

    "{user_query}"

    Return ONLY valid JSON in this format:
    {{
        "role": "",
        "location": "",
        "experience": "",
        "remote": false
    }}
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload)

        if response.status_code != 200:
            raise Exception("Ollama not running")

        result_text = response.json()["response"]

        return json.loads(result_text)

    except Exception:
        return {
            "role": user_query,
            "location": "",
            "experience": "",
            "remote": False
        }


# -----------------------------
# 2️⃣ Scrape Indeed (Updated)
# -----------------------------
def search_jobs_with_scraping(parsed_data):

    role = parsed_data.get("role", "")
    location = parsed_data.get("location", "")

    search_url = f"https://www.indeed.com/jobs?q={role}&l={location}"

    jobs = []

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Safari/537.36"
        )

        page = context.new_page()

        page.goto(search_url, timeout=60000)

        # Wait for job cards to load
        page.wait_for_selector("div.job_seen_beacon", timeout=15000)

        html = page.content()
        soup = BeautifulSoup(html, "html.parser")

        job_cards = soup.find_all("div", class_="job_seen_beacon")

        for card in job_cards[:10]:

            link_elem = card.find("a", href=True)
            title_elem = card.find("h2")

            if link_elem and title_elem:

                title = title_elem.get_text(strip=True)
                job_url = "https://www.indeed.com" + link_elem["href"]

                jobs.append({
                    "title": title,
                    "link": job_url
                })

        browser.close()

    return jobs


# -----------------------------
# 3️⃣ Main search function
# -----------------------------
def search_jobs(user_query):

    parsed_data = parse_job_query(user_query)

    jobs = search_jobs_with_scraping(parsed_data)

    return jobs


# -----------------------------
# 4️⃣ Test Run
# -----------------------------
if __name__ == "__main__":
    results = search_jobs("Python developer in New York")

    for job in results:
        print(job)