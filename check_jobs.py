"""Find new UAE finance jobs (JSearch API) and send an iPhone push notification.

Usage:  python check_jobs.py fetch    (update the job list)
        python check_jobs.py notify   (send the notification for what fetch found)
"""
import json, os, re, sys, time, unicodedata
from datetime import datetime, timedelta, timezone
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
# At target companies, any finance title is kept.
FINANCE_FILTER = re.compile(r"financ|fp\s*&\s*a|accountant|accounting|budget|audit|treasury", re.I)
# Company names (and alternative names) from your target list.
TARGETS = [['Microsoft'], ['Google'], ['IBM'], ['ABB'], ['Halliburton'], ['Landmark Group'], ['Shell'], ['Unilever'], ['Nestlé'], ['Amazon', 'AWS', 'Amazon Web Services'], ['Siemens'], ['SLB', 'Schlumberger'], ['Procter & Gamble', 'P&G'], ['DHL'], ['GE', 'General Electric'], ['Huawei'], ['Emerson Electric'], ['Accenture'], ['McKinsey'], ['Boston Consulting Group', 'BCG'], ['Schneider Electric'], ['Honeywell'], ['Marriott'], ['FedEx'], ['Ministry of Education'], ['Ministry of Finance'], ['Federal Authority for Identity'], ['Government of Dubai', 'Dubai Government'], ['Roads and Transport Authority', 'RTA'], ['Dubai Culture & Arts Authority'], ['Financial Audit Authority – Dubai'], ['Dubai Health Authority', 'DHA'], ['Dubai Electricity & Water Authority', 'DEWA'], ['Mubadala Investment Company'], ['AD Ports', 'Abu Dhabi Ports'], ['Etihad Rail'], ['Dubai Holding'], ['TECOM Group', 'Dubai Holding subsidiary'], ['Wasl Asset Management Group'], ['Istithmar World'], ['ENOC', 'Emirates National Oil'], ['Sharjah National Oil Corporation', 'SNOC'], ['IFZA', 'International Free Zone Authority'], ['Dubai Municipality'], ['Masdar', 'Abu Dhabi Future Energy Co.'], ['Abu Dhabi Investment Authority', 'ADIA'], ['DIFC', 'Dubai International Financial Centre'], ['Sharjah Investment & Development Authority', 'Shurooq'], ['Dubai Airport Free Zone', 'DAFZA'], ['General Civil Aviation Authority', 'GCAA'], ['ADNOC'], ['DP World'], ['Emirates Group'], ['Emirates Flight Catering'], ['TAQA', 'Abu Dhabi National Energy'], ['Dubai Airports'], ['e&', 'Etisalat'], ['du', 'EITC', 'Emirates Integrated Telecommunications'], ['G42', 'Group 42'], ['Emaar'], ['DAMAC'], ['Aldar'], ['Nakheel'], ['Majid Al Futtaim'], ['Al Futtaim'], ['Mediclinic Middle East'], ['NMC Healthcare'], ['GEMS Education'], ['Jumeirah Group'], ['Rotana Hotels'], ['Transguard Group'], ['Agility Logistics UAE'], ['Aramex'], ['Serco Middle East'], ['Ali & Sons Holding LLC'], ['Gargash Group'], ['Index Holding'], ['Mohebi Martin Brower Logistics LLC'], ['Chalhoub Group'], ['Sobha Realty'], ['Azizi Developments'], ['Danube'], ['Binghatti'], ['NMDC Group'], ['Choithram'], ['Al Marwan'], ['iKonsult Recruitment Solutions'], ['M.A.H.Y KOORY & Co'], ['Saudi German Hospitals Group'], ['Ejjeh'], ['UNIGRAF'], ['Eco Driving'], ['Zanaya Shipping Services'], ['Sharaf Shipping Agency'], ['GMT Global Manufacture'], ['A&A Associates'], ['Akaar Global'], ['Sirius Aviation Capital'], ['Bloomfield Partners'], ['Great Homes'], ['HeadHunters'], ['DFL International Logistics'], ['Aykon Global'], ['Green Apple Shipping'], ['InZone'], ['Emifast'], ['Tawzif'], ['Gulf United FC'], ['Rödl Middle East'], ['Danube Building Materials Group'], ['Autoshinka Group of Companies'], ['Flexway Manufacturing'], ['Hilton'], ['Unibal Group'], ['Elite Group Holding'], ['Dubai Euro Group'], ['Gulf Model School'], ['Reportage Properties'], ['EDRAJ Properties'], ['FAMA Group'], ['Filtrona'], ['Kingston Stanley'], ['Carter Knight'], ['Deloitte'], ['PwC', 'PricewaterhouseCoopers'], ['EY', 'Ernst & Young'], ['KPMG'], ['BDO'], ['RSM'], ['Grant Thornton'], ['Crowe'], ['Baker Tilly'], ['Forvis Mazars', 'Mazars'], ['PKF UAE'], ['HLB HAMT'], ['Kreston Menon', 'Morison Menon'], ['Farahat & Co'], ['BMS Auditing'], ['KGRN Chartered Accountants'], ['Reyson Badger'], ['ebs Chartered Accountants'], ['Hallmark Auditors'], ['CDA Audit'], ['JAXA Chartered Accountants'], ['Jitendra Chartered Accountants'], ['AA Consultancy'], ['Premier Auditing'], ['Alliott Hadi Shahid'], ['Emirates Chartered Accountants Group'], ['Puthran Chartered Accountants'], ['Now Consultant'], ['SAIF Chartered Accountants']]
KEEP_DAYS = 92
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


def norm(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name.replace("&", " and ")).split())


def is_target(company):
    c = norm(company)
    for aliases in TARGETS:
        for alias in map(norm, aliases):
            # very short names must start the company name, to avoid false matches
            if c == alias or (alias != "du" and (c.startswith(alias + " ") or
                              (len(alias) > 4 and f" {alias} " in f" {c} "))):
                return True
    return False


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
        "posted": raw.get("job_posted_at_datetime_utc") or "",
        "salary_min": raw.get("job_min_salary"),
        "salary_max": raw.get("job_max_salary"),
        "salary_period": raw.get("job_salary_period") or "",
        "salary_currency": raw.get("job_salary_currency") or "",
        "found": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def fetch():
    key = os.environ.get("JSEARCH_API_KEY")
    if not key:
        sys.exit("Missing secret JSEARCH_API_KEY")
    seen = load(SEEN_FILE, [])
    known = set(seen)
    new, failures = [], 0
    stored = load(JOBS_FILE, [])
    by_key = {dedupe_key(j): j for j in stored}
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
            wanted = TITLE_FILTER.search(job["title"]) or (
                FINANCE_FILTER.search(job["title"]) and is_target(job["company"]))
            if not job["link"].startswith("http") or not wanted:
                continue
            k = dedupe_key(job)
            if k in by_key:   # fill in salary / date for jobs already listed
                by_key[k].update({f: v for f, v in job.items() if f != "found" and v})
            if k not in known:
                known.add(k)
                seen.append(k)
                new.append(job)
        time.sleep(2)
    if failures == len(SEARCHES):
        sys.exit("All searches failed. Check your API key and monthly quota.")
    cutoff = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    save(JOBS_FILE, [j for j in new + stored if j["found"] >= cutoff])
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
