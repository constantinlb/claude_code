# Company Listings Scraper

A web scraper for collecting company listings from German business succession (Unternehmensnachfolge) platforms.

## Supported Platforms

- **DUB.de** - Deutsche Unternehmensbörse
- **nexxt-change.org** - KfW Business Succession Platform

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

## Usage

### Basic Usage

```bash
# Scrape all sources (default)
python main.py

# Scrape specific source
python main.py --sources dub

# Scrape multiple sources
python main.py --sources dub nexxt
```

### Output Options

```bash
# Export as CSV (default)
python main.py --format csv

# Export as JSON
python main.py --format json

# Export as Excel
python main.py --format excel

# Custom output directory
python main.py --output-dir ./data
```

### Scraping Options

```bash
# Limit pages per source
python main.py --max-pages 5

# Adjust delay between requests
python main.py --delay 3.0

# Show browser window (non-headless)
python main.py --no-headless

# Increase timeout
python main.py --timeout 60000
```

## Output Data

Each listing contains the following fields:

| Field | Description |
|-------|-------------|
| title | Company/listing title |
| listing_id | Unique identifier |
| source | Platform (DUB, nexxt-change) |
| url | Direct link to listing |
| industry | Business sector |
| location | Company location |
| asking_price | Sale price |
| revenue | Annual revenue |
| ebit | EBIT/operating profit |
| employees | Number of employees |
| description | Listing description |
| reason_for_sale | Why selling |
| scraped_at | Timestamp |

## Legal Notice

This tool is intended for personal research and analysis only. Please:

- Respect the terms of service of each platform
- Use reasonable delays between requests
- Do not overload the servers
- Comply with GDPR when handling personal data

## Project Structure

```
├── main.py           # CLI application
├── models.py         # Data models
├── scraper_base.py   # Base scraper class
├── scraper_dub.py    # DUB.de scraper
├── scraper_nexxt.py  # nexxt-change scraper
├── exporter.py       # Data export utilities
├── requirements.txt  # Python dependencies
└── output/           # Exported data
```

## Requirements

- Python 3.8+
- Playwright
- pandas
- rich (for CLI output)
