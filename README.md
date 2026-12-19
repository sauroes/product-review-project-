# Groww Review Pulse

A local-first product-feedback pipeline for public Groww app reviews.

## Automatic collection

The collector fetches recent public reviews from Groww's Google Play listing in India. It stores them in a local SQLite database and deduplicates by Google Play review ID. Repeated runs add only newly seen reviews.

The collector runs on your Windows PC, not on GitHub. The PC must be awake and online when the scheduled task runs. Ollama is used for analysis locally, so no paid hosted AI API is required.

## Windows setup

1. Install Python 3.10+ and Ollama.
2. Clone this repository and open PowerShell in the repository folder.
3. Create an environment and install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Fetch the first batch:

   ```powershell
   python scripts/fetch_reviews.py --count 200
   ```

5. Install the daily 8:00 AM collector task:

   ```powershell
   .\scripts\install_daily_task.ps1
   ```

6. Run it immediately if desired:

   ```powershell
   Start-ScheduledTask -TaskName GrowwReviewPulseDailyFetch
   ```

7. Pull a local model if you have not already:

   ```powershell
   ollama pull qwen2.5:7b
   ```

8. Launch the dashboard:

   ```powershell
   streamlit run app.py
   ```

## Current capabilities

- Fetch latest public Google Play reviews for Groww India.
- Store reviews locally in SQLite; deduplicate by review ID.
- Daily collection through Windows Task Scheduler.
- Select a rolling 1–12 week review window.
- Analyse with local Ollama.
- Cluster up to five themes and show the top three.
- Verify generated quotes against exact source text.
- Generate a product pulse capped at 250 words.
- Require human approval before exporting Markdown or JSON.

## Current limitations

- Source: Google Play India, English-language reviews only.
- The fetcher depends on public listing access and the third-party google-play-scraper library; platform changes may affect it. It does not bypass login walls, CAPTCHAs, or access controls.
- Apple App Store and other review sources are not included yet.
- Fee explanation backed by official Groww sources, MCP approval workflow, Google Docs append, and Gmail draft creation are future stages.
- No emails are sent automatically.

## Privacy

The SQLite database and raw CSV files are local and excluded from Git. Do not commit private customer data, credentials, or API keys.
