# Development Guide

## Project Overview

AI Agent Job Hunt is an AI-powered job hunting assistant that automates resume analysis, job scraping, and intelligent job matching.

## Architecture

### High-Level Architecture

```
┌─────────────┐
│ Web UI      │ (Flask)
└──────┬──────┘
       │
┌──────▼──────────────────────────────────────┐
│         Core Application Layer               │
├──────────────┬──────────────┬────────────────┤
│ Resume       │ Job Scraping │ Job Matching   │
│ Analysis     │              │                │
└──────┬───────┴──────┬───────┴────────┬───────┘
       │              │                 │
┌──────▼──────┐ ┌────▼────────┐ ┌─────▼──────┐
│ LLM         │ │ Playwright  │ │ Data       │
│ Providers   │ │ Browser     │ │ Storage    │
└─────────────┘ └─────────────┘ └────────────┘
```

### Module Structure

- **LLM Module** (`src/llm/`): Unified interface for multiple LLM providers
- **Resume Module** (`src/resume/`): PDF parsing and AI-powered analysis
- **Scrapers Module** (`src/scrapers/`): Web scraping with browser automation
- **Matching Module** (`src/matching/`): Job-resume matching and scoring
- **Forms Module** (`src/forms/`): Automated form filling
- **Web Module** (`src/web/`): Flask-based web interface

## Setup Development Environment

### Prerequisites

- Python 3.8+
- [uv](https://docs.astral.sh/uv/) - Fast Python package installer

### Installation Steps

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Navigate to project
cd AgentJobHunt

# Create virtual environment with uv
uv venv

# Install dependencies (10-100x faster than pip!)
uv pip install -r requirements.txt

# Install Playwright browsers
source .venv/bin/activate
playwright install chromium
deactivate

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys and LinkedIn cookie
```

### Configuration

Edit `.env` file:

```bash
# LLM Configuration
LLM_PROVIDER=deepseek
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat

# LinkedIn Cookie
LINKEDIN_COOKIE=your_li_at_cookie_here

# Application Settings
DEBUG=true
LOG_LEVEL=INFO

# Web Interface
WEB_HOST=0.0.0.0
WEB_PORT=5555
```

## Development Workflow

### Running the Application

**Web Interface:**
```bash
# Using run script
./run.sh

# Or activate venv and run directly
source .venv/bin/activate
python -m src.web.app
# Access at http://localhost:5555
```

**Resume Analysis (CLI):**
```bash
source .venv/bin/activate
python -c "
from pathlib import Path
from src.resume import ResumeAnalyzer

analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(Path('data/resumes/resume.pdf'))
print(analyzer.get_profile_summary(profile))
"
```

**Job Scraping (CLI):**
```bash
source .venv/bin/activate
python -c "
from src.scrapers.linkedin import scrape_linkedin_jobs

jobs = scrape_linkedin_jobs(
    job_title='Software Engineer',
    exp_level='mid',
    max_jobs=10,
    headless=False
)
print(f'Scraped {len(jobs)} jobs')
"
```

### Code Style

- Use Python 3.8+ features
- Follow PEP 8 style guide
- Use type hints where applicable
- English comments and docstrings only
- Minimal emoji usage in code

### Logging

Use `loguru` for all logging:

```python
from loguru import logger

logger.info("Informational message")
logger.debug("Debug message")
logger.warning("Warning message")
logger.error("Error message")
```

### Error Handling

Always use proper exception handling:

```python
try:
    result = risky_operation()
except SpecificException as e:
    logger.error(f"Operation failed: {e}")
    # Handle gracefully
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    raise
```

## Module Development

### Adding a New LLM Provider

1. Update `src/llm/factory.py`:

```python
provider_configs = {
    # ...
    "newprovider": {
        "base_url": "https://api.newprovider.com/v1",
        "model": "model-name",
    },
}
```

2. Update `.env.example`
3. Test with existing code (no changes needed if OpenAI-compatible)

### Adding a New Job Platform

1. Create `src/scrapers/platform_name.py`
2. Implement scraper class following `LinkedInScraper` pattern
3. Export in `src/scrapers/__init__.py`
4. Add documentation in `docs/`

Example structure:

```python
class PlatformScraper:
    async def authenticate(self): ...
    async def search_jobs(self): ...
    async def scrape_jobs(self): ...
```

### Extending the Web Interface

**Add new API endpoint:**

```python
# In src/web/app.py
@app.route('/api/new-endpoint', methods=['POST'])
def new_endpoint():
    try:
        data = request.json
        # Process data
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        logger.error(f"Endpoint failed: {e}")
        return jsonify({'error': str(e)}), 500
```

**Add new UI component:**

1. Update `src/web/templates/index.html`
2. Add styles in `src/web/static/css/style.css`
3. Add JavaScript in `src/web/static/js/main.js`

## Testing

### Manual Testing

```bash
# Activate virtual environment
source .venv/bin/activate

# Test resume analysis
python -c "
from pathlib import Path
from src.resume import ResumeAnalyzer
analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(Path('test_resume.pdf'))
assert profile.name is not None
print('Resume analysis: OK')
"

# Test job scraping (set headless=True for CI)
python -c "
from src.scrapers.linkedin import scrape_linkedin_jobs
jobs = scrape_linkedin_jobs(job_title='Engineer', max_jobs=1, headless=True)
assert len(jobs) > 0
print('Job scraping: OK')
"

# Test job matching
python -c "
from src.matching import JobMatcher
from src.resume.models import CandidateProfile
from src.scrapers.models import JobPosting

matcher = JobMatcher()
profile = CandidateProfile(name='Test', technical_skills=['Python'])
job = JobPosting(company_name='Test Co', job_title='Engineer', apply_url='http://test.com')
matched = matcher.match_job(job, profile)
assert matched.match_score is not None
print('Job matching: OK')
"
```

### Test Cases to Cover

- Resume analysis with various PDF formats
- LinkedIn scraping with different search criteria
- Job matching with different experience levels
- Form filling with missing data
- API error responses

## Data Management

### Data Directory Structure

```
data/
├── resumes/           # Original PDF resumes
├── profiles/          # Analyzed profiles (JSON)
└── jobs/              # Scraped job postings (JSON)
```

### Data Files Naming

- Resumes: Original filename (sanitized)
- Profiles: `{resume_name}_{timestamp}.json`
- Jobs: `{platform}_{job_title}_{timestamp}.json`

## Performance Optimization

### Browser Automation

- Use `headless=True` in production
- Set `slow_mo=0` for maximum speed
- Implement proper wait strategies
- Reuse browser instances when possible

### LLM Usage

- Use appropriate temperature settings
- Implement response caching for repeated queries
- Monitor token usage
- Use batch processing when possible

### Data Processing

- Stream large files when possible
- Implement pagination for large datasets
- Use async/await for concurrent operations
- Cache frequently accessed data

## Debugging

### Enable Debug Mode

```bash
# In .env
DEBUG=true
LOG_LEVEL=DEBUG
```

### Browser Debugging

Run scraper in visible mode:

```python
scraper = LinkedInScraper(headless=False, slow_mo=500)
```

### Common Issues

**Issue: LinkedIn cookie expired**
- Solution: Get fresh cookie from browser

**Issue: PDF extraction fails**
- Solution: Check if PDF contains text (not scanned image)

**Issue: LLM returns invalid JSON**
- Solution: Check system message, enable json_mode

**Issue: Element not found in scraper**
- Solution: LinkedIn may have updated HTML, check selectors

## Deployment Considerations

### Environment Variables

Never commit `.env` file. Use environment-specific configs.

### LinkedIn Cookie Security

- Store cookie securely (encrypted or environment variable)
- Rotate cookies regularly
- Use separate accounts for testing/production

### Rate Limiting

- Implement delays between requests
- Monitor for anti-bot detection
- Use proxies if needed

### Production Settings

```bash
DEBUG=false
LOG_LEVEL=INFO
WEB_HOST=0.0.0.0
WEB_PORT=5555
```

### Scaling

- Use task queue (Celery) for long-running jobs
- Implement job scheduling (APScheduler)
- Add database for persistent storage
- Use Redis for caching

## Contributing

### Workflow

1. Create feature branch
2. Implement changes
3. Test thoroughly
4. Update documentation
5. Submit pull request

### Documentation Requirements

Every module must have:
- Clear docstrings for all public functions
- Module-level documentation in `docs/`
- Usage examples
- Error handling documentation

### Code Review Checklist

- Code follows project style
- All functions have docstrings
- Error handling implemented
- Logging added appropriately
- Documentation updated
- No hardcoded credentials
- English comments only

## Maintenance

### Regular Tasks

- Update dependencies monthly
- Check for LinkedIn HTML changes
- Monitor LLM API changes
- Review and rotate credentials
- Backup data directory
- Check logs for errors

### Monitoring

Monitor these metrics:
- API call success rates
- Scraping success rates
- Average processing times
- Error frequencies
- Data storage growth

## Resources

### Documentation

- [LLM Module](LLM_MODULE.md)
- [Resume Module](RESUME_MODULE.md)
- [LinkedIn Scraper](LINKEDIN_SCRAPER.md)

### External Resources

- [Playwright Documentation](https://playwright.dev/python/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [DeepSeek API](https://platform.deepseek.com/docs)
- [Flask Documentation](https://flask.palletsprojects.com/)

## Future Roadmap

### Planned Features

- [ ] Support for Indeed, Glassdoor
- [ ] Automated job applications
- [ ] Email/Slack notifications
- [ ] Job alert scheduling
- [ ] Advanced analytics dashboard
- [ ] Multi-user support
- [ ] Mobile app
- [ ] Resume optimization suggestions
- [ ] Interview preparation assistant
