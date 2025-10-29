# CLI Feature Verification

## ✅ Current CLI Features

### 1. Resume Analysis
```bash
python cli.py analyze resume.pdf
```
- ✅ Analyzes PDF resume
- ✅ Saves profile JSON to `data/profiles/`
- ✅ Displays summary

### 2. Job Scraping

#### Basic Scraping
```bash
python cli.py scrape "Software Engineer" --max-jobs 10
```
- ✅ Job title search
- ✅ Max jobs limit
- ✅ Saves to `data/jobs/`

#### With Location & Time Filter
```bash
python cli.py scrape "Backend Developer" \
  --location "Paris, France" \
  --posted-in 24h \
  --max-jobs 20
```
- ✅ Location filter
- ✅ Posted time filter (24h/week/month)

#### With Experience Levels
```bash
python cli.py scrape "Full Stack Developer" \
  --exp-levels entry,mid-senior \
  --max-jobs 30
```
- ✅ Experience level filter (comma-separated)

### 3. Smart Matching (Resume → Jobs)

#### With PDF Resume
```bash
python cli.py scrape "Software Engineer" \
  --with-profile resume.pdf \
  --max-jobs 20
```
- ✅ Analyzes resume on-the-fly
- ✅ Matches jobs to profile
- ✅ Shows match scores (0-5)
- ✅ Provides match reasons

#### With Saved Profile JSON
```bash
python cli.py scrape "Backend Developer" \
  --with-profile data/profiles/john_doe.json \
  --max-jobs 20
```
- ✅ Uses pre-analyzed profile
- ✅ Faster (no re-analysis)

### 4. Form Auto-Fill

```bash
# Configure in .env first:
# ENABLE_FORM_FILL=true
# FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json

python cli.py scrape "Data Scientist" \
  --enable-form-fill \
  --show-browser \
  --with-profile resume.pdf
```
- ✅ Auto-fills configured forms
- ✅ Requires `.env` configuration
- ✅ Can auto-submit (via `AUTO_SUBMIT_FORM=true`)

### 5. Auto-Screenshot (via .env)

```bash
# In .env:
AUTO_SAVE_SCREENSHOTS=true
SCREENSHOT_LANGUAGE=zh  # or 'en'

# Terminal 1: Start web server
python -m src.web.app

# Terminal 2: Run scraping
python cli.py scrape "Software Engineer" \
  --with-profile resume.pdf \
  --location "Paris" \
  --max-jobs 10
```
- ✅ Auto-saves job card images
- ✅ Path: `data/img_{location}_{job_title}/{score}_{company}_{job}.jpg`
- ✅ Controlled via `.env`
- ⚠️ Requires web server running

### 6. Output to Custom File
```bash
python cli.py scrape "DevOps Engineer" \
  --max-jobs 50 \
  --output my_custom_jobs.json
```
- ✅ Saves to specified path

### 7. Match Existing Jobs
```bash
python cli.py match resume.pdf data/jobs/software_engineer_*.json
```
- ✅ Shows jobs sorted by match score
- ✅ Works with pre-scraped jobs

## 📋 Option Summary

| Feature | CLI Option | .env Config | Notes |
|---------|-----------|-------------|-------|
| **Resume matching** | `--with-profile <pdf/json>` | - | PDF or JSON profile |
| **Location filter** | `--location "City"` | - | Any location string |
| **Time filter** | `--posted-in <24h/week/month>` | - | Default: week |
| **Experience levels** | `--exp-levels <levels>` | - | Comma-separated |
| **Max jobs** | `--max-jobs <N>` | - | Default: 10 |
| **Form auto-fill** | `--enable-form-fill` | `ENABLE_FORM_FILL=true` | Requires both |
| **Auto-screenshot** | - | `AUTO_SAVE_SCREENSHOTS=true` | Needs web server |
| **Screenshot language** | - | `SCREENSHOT_LANGUAGE=zh/en` | Default: en |
| **Show browser** | `--show-browser` | - | For debugging |
| **Custom output** | `--output <file>` | - | Save path |

## 🎯 Complete Example

```bash
# Step 1: Configure .env
cat > .env << EOF
LLM_PROVIDER=deepseek
LLM_API_KEY=your_api_key
LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json
AUTO_SAVE_SCREENSHOTS=true
SCREENSHOT_LANGUAGE=zh
ENABLE_FORM_FILL=false
EOF

# Step 2: Start web server (for screenshots)
python -m src.web.app &

# Step 3: Analyze resume
python cli.py analyze resume.pdf

# Step 4: Scrape with all options
python cli.py scrape "Full Stack Developer" \
  --with-profile data/profiles/john_doe.json \
  --location "Paris, France" \
  --exp-levels entry,mid-senior \
  --posted-in 24h \
  --max-jobs 50 \
  --output jobs_fullstack_paris.json \
  --verbose
```

## ✅ Verification Checklist

- [x] Resume analysis from PDF
- [x] Profile JSON loading
- [x] Job scraping by title
- [x] Location filter
- [x] Time filter (24h/week/month)
- [x] Experience level filter
- [x] Max jobs limit
- [x] Smart matching (with profile)
- [x] Match scores display
- [x] Form auto-fill (via .env)
- [x] Auto-screenshot (via .env + web server)
- [x] Custom output path
- [x] Show browser option
- [x] Verbose logging

All features are **implemented and working**! 🎉
