# 🤖 AI Agent Job Hunt

An intelligent job hunting assistant powered by AI that automates resume analysis, job scraping, matching, and application form filling.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## ✨ Features

### 🎯 Core Capabilities
- **📄 Resume Analysis**: AI-powered PDF resume parsing with structured profile extraction
- **🔍 LinkedIn Scraping**: Automated job scraping with intelligent pagination and filtering
- **🎯 Smart Matching**: AI-driven job-to-candidate matching with 0-5 scoring system
- **💰 Salary Extraction**: Automatic extraction and parsing of salary information
- **📝 Form Auto-Fill**: Automated form filling for Lark/Feishu (extensible to other platforms)
- **🌐 Web Interface**: Beautiful dashboard for resume management and job search

### 🛠️ Technical Features
- **Multi-LLM Support**: Compatible with DeepSeek, OpenAI, Qwen, and other OpenAI SDK providers
- **Cookie Authentication**: Secure LinkedIn authentication via browser cookies
- **Extensible Architecture**: Abstract base classes for easy platform expansion
- **Async Operations**: High-performance async scraping with Playwright
- **Configurable Pipelines**: JSON-based configuration for form fields and workflows

### 🎨 User Experience
- Real-time progress tracking
- Match score visualization
- Detailed job information extraction
- Resume profile summary
- Automatic form submission (optional)

![project_overview](project_overview.png)

---

## 📦 Installation

### Prerequisites

- Python 3.8+
- [uv](https://docs.astral.sh/uv/) (recommended for fast installation)

### Option 1: Automated Setup (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/AgentJobHunt.git
cd AgentJobHunt

# Run setup script (installs uv automatically if needed)
chmod +x setup.sh
./setup.sh

# Configure your environment
cp .env.example .env
nano .env  # Add your API keys and LinkedIn cookies

# Start the application
./run.sh
```

### Option 2: Manual Setup

```bash
# Create virtual environment with uv
uv venv

# Install dependencies (10-100x faster than pip!)
uv pip install -r requirements.txt

# Or use traditional pip
# pip install -r requirements.txt

# Install Playwright browsers
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
playwright install chromium

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys and LinkedIn cookies

# Run the application
python -m src.web.app
```

---

## ⚙️ Configuration

### Environment Variables

Edit `.env` file with your credentials:

```bash
# LLM Configuration
LLM_PROVIDER=deepseek           # Options: deepseek, openai, qwen
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat

# LinkedIn Configuration
LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json  # Recommended
# OR use single cookie (fallback)
# LINKEDIN_COOKIE=your_li_at_cookie_here

# Browser Settings
LINKEDIN_HEADLESS=true          # Set to false for debugging

# Form Auto-Fill (Optional)
ENABLE_FORM_FILL=false          # Enable automatic form filling
FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json
AUTO_SUBMIT_FORM=false          # Auto-submit forms (use with caution!)

# Application Settings
WEB_HOST=0.0.0.0
WEB_PORT=5555
DEBUG=false
```

### LinkedIn Authentication

See [docs/LINKEDIN_COOKIES.md](docs/LINKEDIN_COOKIES.md) for detailed instructions on exporting cookies from your browser.

**Quick method:**
1. Install [Cookie Editor](https://cookie-editor.cgagnier.ca/) browser extension
2. Log in to LinkedIn
3. Export cookies as JSON
4. Save to `config/linkedin_cookies.json`

---

## 🚀 Usage

### Web Interface (Recommended)

```bash
# Using run script
./run.sh

# Or manually
source .venv/bin/activate
python -m src.web.app
```

Then open your browser to `http://localhost:5555`

**Workflow:**
1. 📤 Upload your resume (PDF)
2. 🔍 Search for jobs by title, location, experience level
3. ⭐ View match scores and job details
4. 📝 (Optional) Auto-fill application forms

### CLI Usage

#### Quick Start

```bash
# 1. Analyze resume
python cli.py analyze resume.pdf

# 2. Scrape jobs with matching
python cli.py scrape "Software Engineer" \
  --with-profile data/profiles/john_doe.json \
  --location "Paris, France" \
  --max-jobs 20

# See all options
python cli.py scrape --help
```

#### All Options

| Option | Description | Example |
|--------|-------------|---------|
| `--with-profile` | Resume PDF or JSON for matching | `resume.pdf` or `data/profiles/john_doe.json` |
| `--location` | Location filter | `"Paris, France"` |
| `--exp-levels` | Experience levels (comma-separated) | `entry,mid-senior` |
| `--posted-in` | Posted time filter | `24h`, `week`, `month` |
| `--max-jobs` | Maximum jobs to scrape | `50` |
| `--enable-form-fill` | Enable form auto-fill | (requires `.env` config) |
| `--show-browser` | Show browser window | (for debugging) |
| `--output` | Save to JSON file | `-o jobs.json` |

#### Configuration via `.env`

```bash
# Auto-save job card screenshots
AUTO_SAVE_SCREENSHOTS=true
SCREENSHOT_LANGUAGE=zh  # or 'en'

# Form auto-fill
ENABLE_FORM_FILL=true
FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json

# Note: Screenshots require web server running
# Terminal 1: python -m src.web.app
# Terminal 2: python cli.py scrape ...
```

#### Python API

```python
# Analyze resume
from pathlib import Path
from src.resume import ResumeAnalyzer

analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume(Path('resume.pdf'))
print(analyzer.get_profile_summary(profile))

# Scrape LinkedIn jobs
from src.scrapers.linkedin import scrape_linkedin_jobs

jobs = scrape_linkedin_jobs(
    job_title='Software Engineer',
    exp_levels=['mid-senior'],
    location='San Francisco',
    max_jobs=10
)

# Scrape with matching
jobs = scrape_linkedin_jobs(
    job_title='Backend Developer',
    max_jobs=20,
    candidate_profile=profile.model_dump()  # Auto-match and score
)
# Jobs are sorted by match_score
```

---

## 📁 Project Structure

```
AgentJobHunt/
├── src/
│   ├── llm/              # LLM provider abstraction (DeepSeek, OpenAI, etc.)
│   ├── resume/           # Resume analysis and profile extraction
│   ├── scrapers/         # Job scraping modules
│   │   ├── linkedin.py   # LinkedIn scraper
│   │   ├── models.py     # Job posting data models
│   │   └── html_cleaner.py
│   ├── forms/            # Form auto-fill system
│   │   ├── base.py       # Abstract base classes
│   │   ├── lark_filler.py # Lark/Feishu implementation
│   │   └── configs/      # Form configurations (JSON)
│   ├── web/              # Web interface (Flask)
│   │   ├── app.py
│   │   ├── templates/
│   │   └── static/
│   ├── config.py         # Application configuration
│   └── utils.py          # Utility functions
├── data/
│   ├── resumes/          # Uploaded resume storage
│   ├── profiles/         # Analyzed resume profiles (JSON)
│   └── jobs/             # Scraped job data (JSON)
├── config/               # Configuration files
│   └── linkedin_cookies.json
├── docs/                 # Documentation
│   ├── QUICKSTART.md     # Quick start guide
│   ├── FORM_FILLING.md   # Form auto-fill guide
│   ├── LINKEDIN_COOKIES.md
│   └── DEVELOPMENT.md
├── test_form_filler.py   # Form filling test script
├── requirements.txt      # Python dependencies
├── .env.example          # Environment template
└── README.md
```

---

## 📚 Documentation

- **[CLI Guide](CLI_GUIDE.md)** - Complete command-line interface documentation
- **[Quick Start Guide](docs/QUICKSTART.md)** - Get started in 5 minutes
- **[Form Auto-Fill](docs/FORM_FILLING.md)** - Configure automatic form filling
- **[LinkedIn Authentication](docs/LINKEDIN_COOKIES.md)** - Set up LinkedIn cookies
- **[API Reference](docs/API.md)** - Module and function documentation
- **[Development Guide](docs/DEVELOPMENT.md)** - Contributing and extending
- **[Test Guide](TEST_FORM_FILLER.md)** - Testing form filling functionality

---

## 🎯 Key Features Explained

### Resume Analysis
- Extracts structured information from PDF resumes
- Identifies skills, experience, education, languages
- Generates AI-powered profile summaries
- Stores profiles for reuse and matching

### Smart Job Matching
- AI analyzes job requirements vs candidate profile
- Scores matches from 0-5 based on:
  - Technical skill alignment
  - Experience level fit
  - Language requirements
  - Education background
- Provides reasoning for each match score

### Salary Extraction
- Automatically detects salary information in job postings
- Handles various formats:
  - `$100k-$150k/year`
  - `€60k per annum`
  - `£50-70k`
  - `Competitive salary`
- Returns `"unknown"` if not mentioned

### Form Auto-Fill
- Extensible architecture supporting multiple platforms
- Built-in support for Lark/Feishu forms
- Field mapping via JSON configuration
- Data transformation functions (join, convert, map)
- Optional automatic submission
- Navigates back to LinkedIn after filling

---

## 🧪 Testing

### Test Form Filling

```bash
# Test field detection
python test_form_filler.py detect

# Test full form filling workflow
python test_form_filler.py
```

See [TEST_FORM_FILLER.md](TEST_FORM_FILLER.md) for detailed testing guide.

---

## 🔧 Advanced Configuration

### Adding New Form Platforms

1. Create new filler class extending `FormFiller`:
```python
# src/forms/google_filler.py
from .base import FormFiller

class GoogleFormFiller(FormFiller):
    async def fill_form(self, data, submit=False):
        # Implementation for Google Forms
        pass
```

2. Create configuration JSON:
```json
// src/forms/configs/google_form.json
{
  "name": "Job Application (Google)",
  "platform": "google",
  "url": "https://docs.google.com/forms/...",
  "fields": [...]
}
```

3. Use it:
```python
from src.forms import GoogleFormFiller

filler = GoogleFormFiller.from_config_file("config.json")
await filler.fill_form(job_data)
```

### Customizing Job Extraction

Edit LLM prompts in `src/scrapers/linkedin.py` to extract additional fields or modify extraction logic.

---

## 🐛 Troubleshooting

### Common Issues

**LinkedIn scraping fails:**
- Check your cookies are still valid (LinkedIn expires them periodically)
- Verify LINKEDIN_COOKIE_FILE path is correct
- Try running with LINKEDIN_HEADLESS=false to see browser behavior

**Form fields not found:**
- Run `python test_form_filler.py detect` to debug field detection
- Check field names match exactly (including spaces)
- Review [TEST_FORM_FILLER.md](TEST_FORM_FILLER.md)

**LLM extraction errors:**
- Verify LLM_API_KEY is correct
- Check LLM_BASE_URL is accessible
- Try reducing max_jobs to avoid rate limits

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for development guidelines.

---

## 📋 Roadmap

- [ ] Support for Indeed, Glassdoor, and other job boards
- [ ] Google Forms and Typeform auto-fill support
- [ ] Browser extension for easier authentication
- [ ] Email notifications for new matches
- [ ] Application tracking dashboard
- [ ] Resume improvement suggestions
- [ ] Interview preparation based on job requirements
- [ ] Salary negotiation insights

---

## ⚠️ Disclaimer

This tool is for educational and personal use only. Please:
- Respect website Terms of Service
- Use reasonable rate limits
- Don't spam applications
- Verify all auto-filled information before submission

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [Playwright](https://playwright.dev/) - Browser automation
- [DeepSeek](https://www.deepseek.com/) - LLM provider
- [pdfplumber](https://github.com/jsvine/pdfplumber) - PDF parsing
- [Flask](https://flask.palletsprojects.com/) - Web framework

---

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

**Happy Job Hunting! 🎯**
