# 🌍 Hebosa Reddit Lead Discovery System

An automated Reddit monitoring application that identifies people who need Hebosa's services — translation, medical interpretation, local guidance, student support, housing assistance, and more — across German-focused subreddits.

---

## ✨ Features

- **AI-Powered Lead Detection** — Uses OpenAI GPT-4o-mini for semantic analysis, not just keywords
- **Comprehensive Scoring** — 0–100 scoring across Intent, Pain, Urgency, and Hebosa Fit
- **Automated Scheduling** — Runs every 48–72 hours automatically
- **Duplicate Prevention** — Tracks processed post IDs in the database
- **Streamlit Dashboard** — Visual analytics with filtering and export
- **Multi-format Export** — CSV, Excel (with color-coded formatting), and PDF report
- **Docker Support** — Production-ready container configuration

---

## 🗂️ Project Structure

```
hebosa-reddit-leads/
├── src/
│   ├── collectors/
│   │   └── reddit_collector.py     # PRAW-based Reddit scraper
│   ├── analyzers/
│   │   └── ai_analyzer.py          # OpenAI semantic analysis & scoring
│   ├── database/
│   │   ├── models.py               # SQLAlchemy models
│   │   └── repository.py           # Data access layer
│   ├── exporters/
│   │   ├── csv_excel_exporter.py   # CSV & Excel export
│   │   └── pdf_exporter.py         # PDF report generator
│   ├── utils/
│   │   ├── config.py               # Centralized config management
│   │   └── logger.py               # Logging setup
│   └── monitoring_engine.py        # Main orchestration engine
├── dashboard/
│   └── app.py                      # Streamlit dashboard
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── scripts/
│   └── seed_demo_data.py           # Demo data for testing
├── tests/
│   └── test_system.py              # Test suite
├── exports/                        # Generated export files
├── logs/                           # Application logs
├── main.py                         # CLI entry point
├── requirements.txt
└── .env.example
```

---

## 🚀 Quick Start

### 1. Clone & setup

```bash
git clone <repo-url>
cd hebosa-reddit-leads
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

You need:
- **Reddit API credentials** — Create an app at [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) (choose "script" type)
- **OpenAI API key** — Get from [platform.openai.com/api-keys](https://platform.openai.com/api-keys)

### 3. Initialize the database

```bash
python main.py init-db
```

### 4. Run a test with demo data (no API keys needed)

```bash
python scripts/seed_demo_data.py
```

### 5. Launch the dashboard

```bash
python main.py dashboard
# or directly:
streamlit run dashboard/app.py
```

Open: http://localhost:8501

---

## ⚙️ Usage

### CLI Commands

```bash
# Initialize database
python main.py init-db

# Run one monitoring pass now
python main.py run

# Start automated scheduler (48-72h intervals)
python main.py schedule

# Launch dashboard
python main.py dashboard

# Export leads
python main.py export --format csv
python main.py export --format excel
python main.py export --format pdf
python main.py export --format all --min-score 70

# Check system status
python main.py status
```

### Docker Deployment

```bash
# Copy and configure .env
cp .env.example .env
# Edit .env

# Build and start
cd docker
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

The dashboard will be available at http://localhost:8501

---

## 📊 Scoring System

Each lead receives a score from 0–100 based on four dimensions:

| Dimension | Max | Examples |
|-----------|-----|---------|
| Intent Score | 30 | "Need help urgently" = 30, "Any advice?" = 20 |
| Pain Score | 25 | Medical issue = 25, Housing = 22, Translation = 20 |
| Urgency Score | 20 | "Appointment tomorrow" = 20, "Next week" = 15 |
| Hebosa Fit Score | 25 | Direct match = 25, Partial = 10, No match = 0 |

### Priority Levels

| Score | Priority |
|-------|---------|
| 90–100 | 🔴 Critical |
| 75–89 | 🟠 High |
| 60–74 | 🟡 Medium |
| 40–59 | 🟢 Low |
| < 40 | ⬛ Ignore |

Only leads scoring ≥ 60 are stored.

---

## 🏷️ Lead Categories

- Medical Assistance
- Translation
- Business Support
- Student Support
- Housing Assistance
- Immigration & Bureaucracy
- Local Guidance
- Other

---

## 📡 Monitored Subreddits (Default)

- r/germany
- r/berlin
- r/munich
- r/studying_in_germany
- r/studyinGermany
- r/translator

Add more via the `SUBREDDITS` environment variable.

---

## 📤 Export Formats

| Format | Description |
|--------|-------------|
| CSV | UTF-8 encoded, all fields |
| Excel | Color-coded by priority, auto-formatted |
| PDF | Professional branded report with charts and executive summary |

---

## 🔬 Running Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## 🔮 Future Expansion

The architecture is designed to support:

- LinkedIn integration
- Twitter/X integration  
- Facebook Groups monitoring
- Telegram group monitoring
- Multi-language detection (Chinese, Arabic, Persian, etc.)
- Medical tourism platform monitoring
- Business exhibition monitoring

Add new collectors in `src/collectors/` following the `RedditCollector` pattern.

---

## 🏗️ Database Schema

**leads** — Qualified leads with full AI analysis  
**processed_posts** — Post IDs already seen (deduplication)  
**monitoring_runs** — Audit log of each monitoring pass

Supports SQLite (default) and PostgreSQL.

---

## ⚠️ Important Notes

- The system **only discovers and stores leads** — it does NOT contact users
- Reddit API has rate limits — the system includes automatic retry and sleep logic
- OpenAI API costs apply — GPT-4o-mini is used to minimize cost (~$0.15/1M input tokens)
- Posts under score 60 are discarded to maintain lead quality

---

## 📄 License

MIT — See LICENSE file.
