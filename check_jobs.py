"""Find new UAE finance jobs (JSearch API) and send an iPhone push notification.

Usage:  python check_jobs.py fetch    (update the job list)
        python check_jobs.py notify   (send the notification for what fetch found)
"""
import json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path

import requests

# ---- Edit these to change what you search for ----
SEARCHES = [
    "Financial Analyst",
    "FP&A",
    "Financial Reporting Analyst",
    "Budget Analyst",
    "Financial Accountant",
]
# A job is kept only if its title matches this pattern.
TITLE_FILTER = re.compile(
    r"financ\w*\s+(\w+\s+)?(analyst|accountant|report|plan)|fp\s*&\s*a|fp\s*and\s*a|"
    r"budget\w*\s+(\w+\s+)?analyst|(analyst|accountant)\W+(\w+\W+)?financ|reporting\s+(analyst|accountant)",
    re.I,
)
# --------------------------------------------------

API_URL = "https://api.openwebninja.com/jsearch/search-v2"
JOBS_FILE = Path("site/jobs.json")
SEEN_FILE = Path("seen.json")
PENDING_FILE = Path("pending.json")


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def search(query, key):
    r = requests.get(
        API_URL,
        headers={"x-api-key": key},
        params={"query": f"{query} jobs in United Arab Emirates", "country": "ae",
                "language": "en", "date_posted": "week"},
        timeout=60,
    )
    r.raise_for_status()
    data = r.json().get("data")
    if isinstance(data, dict):
        data = data.get("jobs")
    if not isinstance(data, list):
        raise ValueError("Unexpected API response format")
    return data


def dedupe_key(job):
    text = f"{job['title']}|{job['company']}|{job['location']}"
    return re.sub(r"\W+", "", text.lower())


def tidy(raw):
    location = raw.get("job_location") or ", ".join(
        x for x in (raw.get("job_city"), raw.get("job_state")) if x)
    return {
        "title": (raw.get("job_title") or "").strip(),
        "company": (raw.get("employer_name") or "Company not stated").strip(),
        "location": location or "UAE",
        "link": raw.get("job_apply_link") or raw.get("job_google_link") or "",
        "source": raw.get("job_publisher") or "",
        "found": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def fetch():
    key = os.environ.get("JSEARCH_API_KEY")
    if not key:
        sys.exit("Missing secret JSEARCH_API_KEY")
    seen = load(SEEN_FILE, [])
    known = set(seen)
    new, failures = [], 0
    for query in SEARCHES:
        try:
            results = search(query, key)
        except Exception as e:
            failures += 1
            print(f"Search failed for {query!r}: {e}")
            continue
        print(f"{query}: {len(results)} results")
        for raw in results:
            if (raw.get("job_country") or "AE").upper() != "AE":
                continue
            job = tidy(raw)
            if not job["link"].startswith("http") or not TITLE_FILTER.search(job["title"]):
                continue
            k = dedupe_key(job)
            if k not in known:
                known.add(k)
                seen.append(k)
                new.append(job)
        time.sleep(2)
    if failures == len(SEARCHES):
        sys.exit("All searches failed. Check your API key and monthly quota.")
    save(JOBS_FILE, (new + load(JOBS_FILE, []))[:300])
    save(SEEN_FILE, seen[-3000:])
    save(PENDING_FILE, new)
    print(f"{len(new)} new job(s)")


def notify():
    new = load(PENDING_FILE, [])
    if not new:
        print("Nothing new, no notification.")
        return
    raw = os.environ.get("PUSH_CONFIG")
    if not raw:
        print("PUSH_CONFIG not set yet, skipping notification.")
        return
    from pywebpush import webpush
    config = json.loads(raw)
    body = "\n".join(f"{j['title']} - {j['company']}" for j in new[:3])
    if len(new) > 3:
        body += f"\n+ {len(new) - 3} more"
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "job-alerts")
    webpush(
        subscription_info=config["subscription"],
        data=json.dumps({"title": f"{len(new)} new job(s) in UAE", "body": body}),
        vapid_private_key=config["privateKey"],
        vapid_claims={"sub": f"mailto:{owner}@users.noreply.github.com"},
        ttl=86400,
    )
    print("Notification sent.")


if __name__ == "__main__":
    {"fetch": fetch, "notify": notify}[sys.argv[1]]()
