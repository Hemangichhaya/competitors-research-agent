# 🔍 Competitors Research Agent

An AI-powered multi-agent pipeline that automatically monitors competitor companies by scraping their blog posts and press releases, classifying content, generating summaries and tags, storing results in a database, and delivering a formatted HTML email digest — all on a scheduled or on-demand basis.

---

## 📌 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Agent](#running-the-agent)
- [Pipeline Stages](#pipeline-stages)
- [Modules Reference](#modules-reference)
- [Utility Scripts](#utility-scripts)
- [Troubleshooting](#troubleshooting)

---

## Overview

The Competitors Research Agent does the following automatically:

1. **Scrapes** blog posts from competitor websites (e.g., Microsoft Azure blog)
2. **Scrapes** press releases from news pages (e.g., Microsoft News)
3. **Classifies** each article as `Important` or `Not Important` using GPT-4o
4. **Summarizes** important articles into concise professional summaries
5. **Tags** each article with 4–6 relevant keywords
6. **Stores** all processed results in a local SQLite database and ChromaDB
7. **Emails** an HTML digest report to configured recipients

---

## Architecture

```
run.py  (Entry Point)
   │
   ├── Scrape Press Releases  (core/press_relase_working.py)
   │
   └── For each company in COMPANIES list:
         │
         └── LangGraph Multi-Agent Workflow (workflow/graph.py)
               │
               ├── Node 1: Ingest     → Scrape blog posts
               ├── Node 2: Classify   → Label as Important / Not Important
               ├── Node 3: Summarize  → Generate 250-word summaries
               └── Node 4: Tag        → Generate keyword tags
         │
         ├── Match press releases to vendor (match.py)
         ├── Store results in ChromaDB (core/store_chromadb.py)
         └── Send HTML email digest (delivery/email_notification.py)
```

### Agent Flow

```
[Ingest] ──► [Classify] ──► [Summarize] ──► [Tag] ──► END
```

Three specialized ReAct agents handle classification, summarization, and tagging, each backed by Azure OpenAI GPT-4o.

---

## Project Structure

```
competitors research agent/
│
├── run.py                          # Main entry point — orchestrates the full pipeline
├── match.py                        # LLM-based press release ↔ vendor matching
├── store_database.py               # SQLite storage helpers
├── fetch_data_from_db.py           # Query and retrieve stored data
├── fetch_test.py                   # Test fetching logic
├── get_channel_id.py               # YouTube channel ID lookup utility
├── test.py                         # General test script
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables (API keys, email config)
│
├── agents/
│   └── agents.py                   # Three LangGraph ReAct agents (classify, summarize, tag)
│
├── core/
│   ├── llm.py                      # Azure OpenAI LLM initialization
│   ├── ingest_working.py           # Blog post scraper (Selenium/Playwright)
│   ├── press_relase_working.py     # Press release scraper
│   ├── my_youtube_scraper.py       # YouTube video fetcher
│   ├── store_chromadb.py           # ChromaDB vector store integration
│   └── scraped_blog_posts_combined_final.txt  # Sample/cached scraped data
│
├── workflow/
│   ├── graph.py                    # LangGraph StateGraph definition
│   ├── nodes.py                    # Node functions: ingest, classify, summarize, tag
│   └── state.py                    # VendorState TypedDict schema
│
├── tools/
│   └── tools.py                    # LangChain tools: classify_tool, summarize_tool, tag_content
│
└── delivery/
    └── email_notification.py       # HTML email generation and SMTP delivery
```

---

## Prerequisites

Ensure the following are installed on your system:

- **Python 3.11+** (project was developed with Python 3.13)
- **pip** (Python package manager)
- **Google Chrome** (required for Selenium-based scraping)
- **ChromeDriver** matching your Chrome version (or use `webdriver-manager`)
- **Playwright** browsers (installed separately after pip install)

You also need access to:

- **Azure OpenAI** account with a deployed GPT-4o model
- **Gmail account** with App Password enabled (for sending email digests)
- **YouTube Data API v3 key** (optional, for YouTube scraping feature)

---

## Installation

### Step 1 — Clone or extract the project

```bash
# If you have the zip file:
unzip "competitors research agent.zip"
cd "competitors research agent"
```

### Step 2 — Create a virtual environment

```bash
python -m venv venv
```

Activate it:

```bash
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Install Playwright browsers

Playwright requires browser binaries to be downloaded separately:

```bash
playwright install
```

For Chromium only (lighter download):

```bash
playwright install chromium
```

---

## Configuration

All configuration is handled through the `.env` file in the project root.

### Edit `.env`

Open `.env` and fill in your actual credentials:

```env
# ─── Azure OpenAI ──────────────────────────────────────────────
AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your-gpt4o-deployment-name
AZURE_OPENAI_API_VERSION=2025-01-01-preview

# ─── Email (Gmail SMTP) ────────────────────────────────────────
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_gmail@gmail.com
EMAIL_PASS=your_gmail_app_password
EMAIL_TO=recipient1@example.com, recipient2@example.com

# ─── YouTube API (Optional) ────────────────────────────────────
YOUTUBE_API_KEY=your_youtube_api_key_here
```

### Gmail App Password Setup

Standard Gmail passwords will not work with SMTP. You need an **App Password**:

1. Go to your Google Account → **Security**
2. Enable **2-Step Verification** (required)
3. Go to **Security → App Passwords**
4. Select app: **Mail**, device: **Other** → enter a name
5. Copy the generated 16-character password into `EMAIL_PASS`

### Adding / Removing Competitors

Edit the `COMPANIES` list and `press_relase_links` list in `run.py`:

```python
COMPANIES = [
    {
        "vendor": "Microsoft Azure",
        "url": "https://azure.microsoft.com/en-us/blog/"
    },
    {
        "vendor": "ServiceNow",
        "url": "https://www.servicenow.com/blogs"
    },
    # Add more vendors here
]

press_relase_links = [
    "https://news.microsoft.com/source/topics/ai/",
    # Add more press release URLs here
]
```

---

## Running the Agent

Make sure your virtual environment is activated before running any command.

### Run Once (default)

Executes the full pipeline immediately and exits:

```bash
python run.py
```

or explicitly:

```bash
python run.py --once
```

### Run on a Schedule

Runs the pipeline every day at a specific time (24-hour format):

```bash
# Run daily at 5:00 PM
python run.py --schedule --time 17:00

# Run daily at 9:30 AM
python run.py --schedule --time 09:30
```

The scheduler checks every 60 seconds and triggers the pipeline at the specified time. Press `Ctrl+C` to stop.

### Command-line Arguments

| Argument | Description | Example |
|---|---|---|
| *(none)* | Run once and exit | `python run.py` |
| `--once` | Explicitly run once | `python run.py --once` |
| `--schedule` | Run on a daily schedule | `python run.py --schedule` |
| `--time HH:MM` | Time for scheduled run (default: `17:02`) | `python run.py --schedule --time 08:00` |

---

## Pipeline Stages

### Stage 1 — Ingest (Blog Scraping)

**File:** `workflow/nodes.py` → `node_ingest()`  
**Scraper:** `core/ingest_working.py`

- Uses Selenium/Playwright to scrape blog posts from each vendor URL
- Deduplicates articles by URL
- Filters to only articles published in the **last 20 days**
- Supported date formats: `July 29 2025`, `2025-07-29`, ISO 8601 with timezone

### Stage 2 — Classification

**File:** `workflow/nodes.py` → `node_classify()`  
**Agent:** `agents/agents.py` → `classification_agent`  
**Tool:** `tools/tools.py` → `classify_tool`

Classifies each article as **Important** or **Not Important** based on relevance to:

- AI, ML, LLMs, Copilot, GPT
- Automation, RPA, bots, workflows
- Software agents, agentic systems
- Process optimization, lean operations
- BPO, outsourcing, digital transformation

Falls back to a direct Azure OpenAI call if the ReAct agent fails.

### Stage 3 — Summarization

**File:** `workflow/nodes.py` → `node_summarize()`  
**Agent:** `agents/agents.py` → `summarization_agent`  
**Tool:** `tools/tools.py` → `summarize_tool`

Generates a concise ~250-word professional summary for each article, preserving key technical details and data points.

### Stage 4 — Tagging

**File:** `workflow/nodes.py` → `node_tag()`  
**Agent:** `agents/agents.py` → `tagging_agent`  
**Tool:** `tools/tools.py` → `tag_content`

Generates 4–6 lowercase comma-separated keyword tags per article (e.g., `ai, automation, azure, cloud, llm`).

### Press Release Matching

**File:** `match.py`

After blog scraping, scraped press releases are matched to each vendor using an LLM prompt. Only articles confirmed to be about the vendor are included in the email.

### Storage

**SQLite** (`store_database.py`): All processed items are stored in `content_analysis.db` with columns: title, publish\_date, url, classification, summary, tags, vendor.

**ChromaDB** (`core/store_chromadb.py`): Embeddings-based vector storage for semantic search over results.

### Email Delivery

**File:** `delivery/email_notification.py`

Sends a single HTML email per vendor containing two sections:

- **📬 Updates** — blog posts with title, date, link, tags, and AI-generated summary
- **📰 Press Releases** — matched press articles with title, date, link, source, and excerpt

---

## Modules Reference

| Module | Purpose |
|---|---|
| `run.py` | Pipeline orchestrator and CLI entry point |
| `workflow/graph.py` | LangGraph StateGraph with 4 nodes wired in sequence |
| `workflow/state.py` | `VendorState` TypedDict: `vendor`, `url`, `items` |
| `workflow/nodes.py` | Node functions: ingest, classify, summarize, tag |
| `agents/agents.py` | Three ReAct agents built with `create_react_agent` |
| `tools/tools.py` | LangChain `@tool` decorated functions for agents |
| `core/llm.py` | Shared `AzureChatOpenAI` LLM instance |
| `core/ingest_working.py` | Blog post scraper using browser automation |
| `core/press_relase_working.py` | Press release scraper |
| `core/my_youtube_scraper.py` | YouTube latest video fetcher (optional) |
| `core/store_chromadb.py` | ChromaDB vector store for semantic search |
| `match.py` | LLM-based press release ↔ vendor relevance filter |
| `store_database.py` | SQLite init, insert, and print helpers |
| `delivery/email_notification.py` | HTML email builder and SMTP sender |

---

## Utility Scripts

### `fetch_data_from_db.py`

Query and display data stored in the SQLite database:

```bash
python fetch_data_from_db.py
```

### `get_channel_id.py`

Look up a YouTube channel's ID by name or handle:

```bash
python get_channel_id.py
```

Edit the `names` list inside the file to specify which channels to look up. Requires `YOUTUBE_API_KEY` in `.env`.

### `fetch_test.py` / `test.py`

Development and debugging scripts for testing individual components.

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'dotenv'`

The correct package name is `python-dotenv`, not `dotenv`:

```bash
pip install python-dotenv
```

Then update `requirements.txt`:

```
python-dotenv
```

### Selenium / ChromeDriver errors

Make sure Chrome is installed and ChromeDriver version matches your Chrome version. Alternatively, add `webdriver-manager` to your requirements:

```bash
pip install webdriver-manager
```

### Playwright browser not found

Run:

```bash
playwright install chromium
```

### Azure OpenAI authentication errors

Double-check your `.env` values:

- `AZURE_OPENAI_API_KEY` — must be the key from your Azure portal, not an OpenAI.com key
- `AZURE_OPENAI_ENDPOINT` — must end with `/` and match the endpoint shown in Azure portal
- `AZURE_OPENAI_DEPLOYMENT_NAME` — must match the exact deployment name (case-sensitive)

### Email not sending

- Ensure `EMAIL_PASS` is a Gmail **App Password** (16 chars, no spaces), not your regular Gmail password
- Make sure 2-Step Verification is enabled on the Gmail account
- Check that `EMAIL_TO` contains valid email addresses separated by commas

### No articles found (0 items after date filter)

The pipeline filters articles from the **last 20 days**. If the scraper returns articles with unparseable or missing dates, they are excluded. You can adjust the window in `workflow/nodes.py`:

```python
three_days_ago = today - timedelta(days=20)  # Change this number
```

### ChromaDB errors

ChromaDB stores data in a local directory. If you get persistence errors, try deleting the ChromaDB directory and rerunning:

```bash
rm -rf ./chroma_db   # or wherever your ChromaDB is configured to persist
python run.py
```
