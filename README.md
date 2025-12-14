# 🔍 Data Engineer Job Scraper Indonesia

> **Personal Project** — Built during my spare time to automate job hunting and practice web scraping with modern async Python.

A full-stack web scraping solution that collects Data Engineer job listings from major Indonesian job portals and visualizes them in a beautiful, interactive dashboard.

![Dashboard Overview](images/dashboard_overview.png)

## ✨ Why I Built This

As a Data Engineer, I wanted to:
- **Automate** my job search instead of manually checking multiple portals
- **Practice** modern async Python with Playwright for browser automation
- **Build** a complete end-to-end data pipeline (Extract → Transform → Visualize)
- **Learn** anti-bot bypass techniques and dynamic web scraping

## 🎯 Key Features

| Feature | Description |
|---------|-------------|
| **Multi-Source Scraping** | Collects from JobStreet, Glints, and LinkedIn simultaneously |
| **Smart Date Filtering** | Filters jobs posted in the last 7 days |
| **Anti-Bot Measures** | User-agent rotation, random delays, stealth mode |
| **NLP Text Parsing** | Automatically extracts responsibilities & qualifications from descriptions |
| **Real-time Dashboard** | Filter by source, search by keyword, sort by date |
| **Job Details View** | Click any job to see full description in split-panel |

## 📸 Dashboard Preview

![Dashboard with Job Details](images/dashboard_detail.png)

**Interactive Features:**
- 🔍 Search jobs by keyword
- 🏷️ Filter by source (JobStreet, Glints, LinkedIn)
- 📅 Sort by posting date (Most Recent first)
- 📋 View full job details in side panel
- 🔗 One-click apply via direct link

## 🛠️ Tech Stack

- **Scraping**: Python 3.11, Playwright (async), BeautifulSoup
- **Dashboard**: Streamlit with custom CSS styling
- **Containerization**: Docker & Docker Compose
- **Data Format**: JSON with structured schema

## 🚀 Quick Start

### Using Docker (Recommended)
```bash
# Clone repository
git clone https://github.com/sahrudindev/jobscraper.git
cd jobscraper

# Run scraper (creates jobs_data.json)
docker-compose run scraper

# Launch dashboard
docker-compose up dashboard

# Open http://localhost:8501
```

### Using Python
```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Run scraper
python scraper.py

# Launch dashboard
streamlit run dashboard.py
```

## 📁 Project Structure

```
├── scraper.py           # Async Playwright scraper (JobStreet, Glints, LinkedIn)
├── dashboard.py         # Streamlit dashboard with premium UI
├── data/
│   └── jobs_data.json   # Scraped job listings
├── images/              # Dashboard screenshots
├── docker-compose.yml   # Container orchestration
├── Dockerfile           # Docker image definition
└── requirements.txt     # Python dependencies
```

## 📊 Data Schema

Each job entry contains:

```json
{
  "source": "Glints",
  "job_title": "Data Engineer",
  "company_name": "PT Example Company",
  "posted_date": "2024-12-14",
  "job_link": "https://...",
  "full_description": "...",
  "responsibilities": "Parsed duties...",
  "qualifications": "Parsed requirements..."
}
```

## 🧠 Technical Highlights

### Async Web Scraping
- Uses `asyncio` + Playwright for parallel browser automation
- JavaScript-based DOM extraction for dynamic content
- Graceful error handling — continues scraping even if one site fails

### Anti-Bot Techniques
- Randomized User-Agent rotation
- Human-like delays between requests
- Stealth browser flags to avoid detection

### Smart Text Processing
- Regex-based section detection for responsibilities/qualifications
- Relative date parsing ("2 days ago" → actual date)
- Deduplication by job URL

## ⚠️ Limitations

- **LinkedIn**: Often blocked due to aggressive anti-bot measures
- **Dynamic Selectors**: Job portal HTML may change, requiring selector updates
- **Rate Limiting**: Some sites may temporarily block after heavy scraping

## 📝 Lessons Learned

1. **Headed vs Headless**: Some sites detect headless browsers — headed mode is more reliable
2. **JavaScript Extraction**: `page.evaluate()` is more reliable than CSS selectors for dynamic content
3. **Error Recovery**: Always wrap scrapers in try-catch to prevent total failure

## � License

MIT License — Feel free to use, modify, and share!

---

<p align="center">
  <i>Built with ☕ and curiosity</i>
</p>
