# Groww Review Pulse

A local-first product feedback pipeline for public Groww app reviews.

## Automatic review collection (initial stage)

The collector fetches recent public reviews from the Groww Google Play listing in India and stores them in a local SQLite database. It deduplicates by the Google Play review ID, so repeat runs add only newly seen reviews.

**Important:** the collector runs on your Windows computer, not on GitHub. Your computer must be on and connected to the internet when the scheduled task runs. This approach lets the later analysis use your local Ollama model without a paid hosted AI API.

## Setup on Windows

1. Install Python 3.10 or newer.
2. Clone this repository, then open PowerShell in the repository folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Run the collector once:

   ```powershell
   python scripts/fetch_reviews.py --count 200
   ```

5. Confirm that it prints the number of new reviews and creates `data/groww_reviews.sqlite3`.

## Schedule it daily with Windows Task Scheduler

The next setup stage will add a Windows Task Scheduler command to run the collector daily. The PC must be awake and online. Ollama will be used by the analysis stage; fetching reviews does not require Ollama.

## Planned pipeline

1. Fetch recent public Play Store reviews.
2. Deduplicate and store them locally.
3. Analyse the selected rolling period using local Ollama.
4. Generate a weekly product pulse, theme counts, verified quotes, and fee-confusion signals.
5. Pause for human approval before any Google Docs update or Gmail draft creation.

## Scope and limitations

- Current collector: Google Play, India, English-language reviews.
- It does not bypass login walls, CAPTCHAs, or access controls.
- Store availability and scraping behaviour can change; use reasonable request frequency and respect the platform's terms.
- Apple App Store and other review sources are not included yet.
- No email is sent automatically.
- Do not commit the local SQLite database, raw review exports, credentials, or personal data.
