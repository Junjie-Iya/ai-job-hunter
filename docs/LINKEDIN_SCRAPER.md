# LinkedIn Scraper Documentation

## Overview

The LinkedIn scraper module provides automated job scraping from LinkedIn with visual feedback through bounding box overlays. It uses Playwright for browser automation and LLM for intelligent job information extraction.

## Architecture

```
scrapers/
├── __init__.py          # Module exports
├── models.py           # JobPosting data model
├── bbox_utils.py       # Bounding box visualization
└── linkedin.py         # Main LinkedIn scraper
```

## Features

- Cookie-based authentication (no password needed)
- Visual bbox highlighting of selected elements
- Configurable search filters (experience level, time posted)
- LLM-powered job information extraction
- Pagination support
- Headless or visible browser mode
- Automatic data saving

## Usage

### Basic Usage

```python
from src.scrapers import LinkedInScraper

# Simple synchronous usage
from src.scrapers.linkedin import scrape_linkedin_jobs

jobs = scrape_linkedin_jobs(
    job_title="Software Engineer",
    exp_level="mid",
    posted_in="week",
    max_jobs=20,
    location="Paris, France",
    headless=False,  # Show browser for debugging
)

print(f"Scraped {len(jobs)} jobs")
for job in jobs:
    print(f"{job.job_title} at {job.company_name} - Match: {job.match_score}/5")
```

### Advanced Usage with Context Manager

```python
import asyncio
from src.scrapers import LinkedInScraper

async def scrape_jobs():
    async with LinkedInScraper(headless=False, slow_mo=100) as scraper:
        # Authenticate
        await scraper.authenticate()

        # Search with filters
        await scraper.search_jobs(
            job_title="Data Scientist",
            exp_level="entry",
            posted_in="24h",
            location="Remote"
        )

        # Scrape jobs
        jobs = await scraper.scrape_jobs(
            job_title="Data Scientist",
            max_jobs=30,
            save_results=True
        )

        return jobs

jobs = asyncio.run(scrape_jobs())
```

## Configuration

### Environment Variables

Required in `.env`:

```bash
LINKEDIN_COOKIE=your_li_at_cookie_value
```

### Getting LinkedIn Cookie

1. Log in to LinkedIn in your browser
2. Open Developer Tools (F12)
3. Go to Application/Storage > Cookies > https://www.linkedin.com
4. Find cookie named `li_at`
5. Copy its value to `.env` file

### Parameters

**Experience Levels:**
- `internship`: Internship positions
- `entry`: Entry level
- `associate`: Associate level
- `mid` or `senior`: Mid-Senior level
- `director`: Director level
- `executive`: Executive level

**Time Posted:**
- `24h`: Last 24 hours
- `week`: Last week
- `month`: Last month

## BBox Visualization

The scraper highlights selected elements with colored bounding boxes:

```python
from src.scrapers.bbox_utils import BBoxVisualizer

# In your scraper
await BBoxVisualizer.add_bbox(
    page=page,
    element=element,
    label="Job Card 1",
    color="#00FF00",  # Green
    duration=2000  # 2 seconds
)

# Highlight and click
await BBoxVisualizer.highlight_and_click(
    page=page,
    selector=".job-card",
    label="Selected Job",
    wait_before_click=1000
)

# Clear all bboxes
await BBoxVisualizer.clear_all_bboxes(page)
```

**Color Conventions:**
- Green (#00FF00): Selected job cards
- Red (#FF0000): Error or important elements
- Blue (#0088FF): Multiple elements being processed

## JobPosting Model

Extracted job information structure:

```python
{
    "company_name": "Tech Corp",
    "company_logo_url": "https://...",
    "job_title": "Senior Software Engineer",
    "job_type": "Hybrid",  # On-site/Hybrid/Remote
    "location": "Paris, France",
    "contract_type": "CDI",  # CDI/CDD/Intern/Contract
    "technical_skills": ["Python", "React", "AWS"],
    "language_skills": [
        {"language": "English", "level": "Professional"},
        {"language": "French", "level": "Fluent"}
    ],
    "apply_url": "https://linkedin.com/jobs/view/123456",
    "job_responsibilities": "Lead backend development...",
    "job_qualifications": "5+ years experience...",
    "company_description": "Leading AI company...",
    "match_score": null,  # Filled by matching module
    "match_reason": null,
    "source": "linkedin",
    "scraped_at": "2025-01-27T14:30:22",
    "job_id": "123456"
}
```

## Error Handling

```python
from src.scrapers import LinkedInScraper
from loguru import logger

async def safe_scrape():
    try:
        async with LinkedInScraper() as scraper:
            await scraper.authenticate()
            jobs = await scraper.scrape_jobs("Developer", max_jobs=10)
            return jobs
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
    return []
```

## Output Storage

Scraped jobs are automatically saved to `data/jobs/` with format:
```
linkedin_{job_title}_{timestamp}.json
```

Example: `linkedin_Software_Engineer_20250127_143022.json`

## Performance Considerations

1. **Rate Limiting**: Add delays between requests to avoid detection
2. **Headless Mode**: Use `headless=True` for faster scraping in production
3. **Slow Mode**: Set `slow_mo=0` for maximum speed (no visualization delay)
4. **Batch Size**: Process 10-20 jobs at a time to balance speed and reliability

```python
# Production configuration
jobs = scrape_linkedin_jobs(
    job_title="Engineer",
    max_jobs=50,
    headless=True,  # No visual browser
)
```

## Troubleshooting

### Cookie Issues

If authentication fails:
1. Ensure cookie is fresh (cookies expire)
2. Check cookie value has no extra spaces
3. Try logging out and back in to get new cookie

### Element Not Found

If selectors fail:
1. LinkedIn may have updated their HTML structure
2. Update selectors in `linkedin.py`
3. Use browser inspector to find new selectors

### Slow Performance

1. Reduce `slow_mo` value or set to 0
2. Enable `headless=True`
3. Reduce wait times in code
4. Use faster LLM provider

## Browser Modes

**Visible Mode** (for debugging):
```python
scraper = LinkedInScraper(headless=False, slow_mo=100)
```

**Headless Mode** (for production):
```python
scraper = LinkedInScraper(headless=True, slow_mo=0)
```

## Future Enhancements

- Support for more job platforms (Indeed, Glassdoor)
- Advanced filtering (salary, company size)
- Resume-based automatic application
- Job alert scheduling
- Duplicate detection
- Better anti-bot detection handling
