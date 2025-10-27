# Quick Start Guide

Get up and running with AI Agent Job Hunt in 5 minutes.

## Prerequisites

- Python 3.8 or higher
- [uv](https://docs.astral.sh/uv/) - Fast Python package installer (10-100x faster than pip)
- 10 GB free disk space (for Playwright browser)

## Installation

### 0. Install uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Verify installation
uv --version
```

### 1. Automated Setup (Recommended)

```bash
cd AgentJobHunt

# Run setup script (auto-installs uv if needed)
./setup.sh
```

### 2. Manual Setup (Alternative)

```bash
cd AgentJobHunt

# Create virtual environment with uv
uv venv

# Install dependencies (much faster than pip!)
uv pip install -r requirements.txt

# Install Playwright browsers
source .venv/bin/activate
playwright install chromium
deactivate
```

### 3. Configure Environment

```bash
# Copy example config
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

Required configuration:

```bash
# LLM API Key (get from DeepSeek, OpenAI, or Qwen)
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-your-api-key-here

# LinkedIn Cookie (see below for instructions)
LINKEDIN_COOKIE=your-li-at-cookie-value
```

### 4. Get LinkedIn Cookie

1. Open Chrome/Firefox and log in to LinkedIn
2. Press F12 to open Developer Tools
3. Go to: Application → Storage → Cookies → https://www.linkedin.com
4. Find cookie named `li_at`
5. Copy the value
6. Paste into `.env` file as `LINKEDIN_COOKIE`

### 5. Get LLM API Key

**Option A: DeepSeek (Recommended - Cheaper)**
1. Visit https://platform.deepseek.com
2. Sign up and get API key
3. Use in `.env`:
   ```
   LLM_PROVIDER=deepseek
   LLM_API_KEY=sk-xxx
   ```

**Option B: OpenAI**
1. Visit https://platform.openai.com
2. Get API key
3. Use in `.env`:
   ```
   LLM_PROVIDER=openai
   LLM_API_KEY=sk-xxx
   LLM_BASE_URL=
   LLM_MODEL=gpt-4
   ```

## Usage

### Web Interface (Easiest)

```bash
# Using run script
./run.sh

# Or activate venv and run directly
source .venv/bin/activate
python -m src.web.app

# Open browser to:
# http://localhost:5555
```

**Steps in Web UI:**
1. Upload PDF resume for analysis
2. View analyzed profile
3. Enter job search criteria
4. Click "Search Jobs"
5. Review matched jobs

### Command Line

**Activate virtual environment first:**
```bash
source .venv/bin/activate
```

**Analyze Resume:**

```bash
python -c "
from pathlib import Path
from src.resume import ResumeAnalyzer

analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(Path('your_resume.pdf'))
print(analyzer.get_profile_summary(profile))
"
```

**Scrape Jobs:**

```bash
python -c "
from src.scrapers.linkedin import scrape_linkedin_jobs

jobs = scrape_linkedin_jobs(
    job_title='Software Engineer',
    exp_level='mid',
    posted_in='week',
    max_jobs=10,
    headless=False  # Set to True to hide browser
)

for job in jobs:
    print(f'{job.job_title} at {job.company_name}')
    print(f'  Location: {job.location}')
    print(f'  Type: {job.job_type}')
    print(f'  URL: {job.apply_url}')
    print()
"
```

**Match Jobs with Resume:**

```bash
python -c "
from pathlib import Path
from src.resume import ResumeAnalyzer
from src.matching import JobMatcher
from src.scrapers.linkedin import scrape_linkedin_jobs

# Analyze resume
analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(Path('your_resume.pdf'))

# Scrape jobs
jobs = scrape_linkedin_jobs(
    job_title='Python Developer',
    max_jobs=10
)

# Match jobs
matcher = JobMatcher()
matched_jobs = matcher.match_jobs_batch(jobs, profile)

# Show top matches
for job in matched_jobs[:5]:
    print(f'{job.job_title} at {job.company_name}')
    print(f'  Match Score: {job.match_score}/5')
    print(f'  Reason: {job.match_reason}')
    print()
"
```

## Example Workflow

### Complete Job Search Pipeline

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the pipeline
python -c "
from pathlib import Path
from src.resume import ResumeAnalyzer
from src.scrapers.linkedin import scrape_linkedin_jobs
from src.matching import JobMatcher
from loguru import logger

# 1. Analyze resume
logger.info('Step 1: Analyzing resume...')
analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(
    Path('data/resumes/my_resume.pdf'),
    save_profile=True
)

logger.info(f'Profile: {profile.name} - {profile.title}')

# 2. Search jobs
logger.info('Step 2: Searching jobs on LinkedIn...')
jobs = scrape_linkedin_jobs(
    job_title='Software Engineer',
    exp_level='mid',
    posted_in='week',
    max_jobs=20,
    location='Paris, France',
    headless=True
)

logger.info(f'Found {len(jobs)} jobs')

# 3. Match jobs
logger.info('Step 3: Matching jobs with profile...')
matcher = JobMatcher()
matched_jobs = matcher.match_jobs_batch(jobs, profile)

# 4. Show results
logger.info('Step 4: Top 5 matches:')
for i, job in enumerate(matched_jobs[:5], 1):
    print(f'\n{i}. {job.job_title} at {job.company_name}')
    print(f'   Score: {job.match_score}/5')
    print(f'   Reason: {job.match_reason}')
    print(f'   Apply: {job.apply_url}')
"
```

## Troubleshooting

### Common Issues

**Issue: "Module not found"**
```bash
# Reinstall dependencies
source .venv/bin/activate
uv pip install -r requirements.txt
```

**Issue: "LinkedIn cookie invalid"**
```bash
# Cookie may have expired
# Get a fresh cookie from your browser (see step 3 above)
```

**Issue: "LLM API key invalid"**
```bash
# Check your API key in .env
# Ensure no extra spaces or quotes
LLM_API_KEY=sk-your-key-here  # Correct
LLM_API_KEY="sk-your-key-here"  # Wrong (remove quotes)
```

**Issue: "Playwright browser not installed"**
```bash
source .venv/bin/activate
playwright install chromium
```

**Issue: "PDF parsing failed"**
```bash
# Ensure PDF contains text (not scanned image)
# Try converting PDF to text-based format first
```

### Debug Mode

Enable detailed logging:

```bash
# In .env
DEBUG=true
LOG_LEVEL=DEBUG
```

### Test Configuration

```bash
source .venv/bin/activate
python -c "
from src.config import Config

print('Configuration:')
print(f'  LLM Provider: {Config.LLM_PROVIDER}')
print(f'  LLM Model: {Config.LLM_MODEL}')
print(f'  Cookie Set: {\"Yes\" if Config.LINKEDIN_COOKIE else \"No\"}')
print(f'  Data Dir: {Config.DATA_DIR}')
"
```

## Next Steps

1. **Read Documentation:**
   - [Development Guide](DEVELOPMENT.md)
   - [API Documentation](API.md)
   - [Module Docs](LLM_MODULE.md)

2. **Customize:**
   - Modify search parameters
   - Adjust matching criteria
   - Customize web interface

3. **Extend:**
   - Add new job platforms
   - Integrate with job application forms
   - Add scheduling for automated searches

## Performance Tips

1. **Use headless mode for speed:**
   ```bash
   # In your Python code
   jobs = scrape_linkedin_jobs(..., headless=True)
   ```

2. **Limit job count for faster results:**
   ```bash
   # In your Python code
   jobs = scrape_linkedin_jobs(..., max_jobs=10)
   ```

3. **Cache profiles to avoid re-analysis:**
   ```bash
   # Profiles are auto-saved to data/profiles/
   # Load existing profile to avoid re-analysis
   profile = analyzer.load_profile(Path('data/profiles/existing.json'))
   ```

4. **uv is faster than pip:**
   - uv installs dependencies 10-100x faster than pip
   - Virtual environment creation is instant
   - Dependency resolution is much faster

4. **Use appropriate LLM for cost:**
   - DeepSeek: Cheaper, good quality
   - GPT-4: More expensive, higher quality
   - Qwen: Alternative option

## Support

- GitHub Issues: Report bugs
- Documentation: Check docs/ folder
- Logs: Check application logs for details

## What's Next?

- Set up scheduled job searches
- Automate job applications
- Create job alerts
- Build custom analytics

Ready to hunt for jobs with AI!
