# LinkedIn Cookie Authentication Guide

## Overview

The LinkedIn scraper supports two authentication methods:
1. **Cookie JSON file** (Recommended) - Export all cookies from browser
2. **Single li_at cookie** (Fallback) - Manual cookie extraction

## Method 1: Using Cookie.json File (Recommended)

### Step 1: Install Cookie Editor Extension

**Chrome/Edge:**
- Install [Cookie Editor](https://chrome.google.com/webstore/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm)

**Firefox:**
- Install [Cookie Editor](https://addons.mozilla.org/en-US/firefox/addon/cookie-editor/)

### Step 2: Export LinkedIn Cookies

1. **Log in to LinkedIn** in your browser
2. **Navigate to** https://www.linkedin.com
3. **Click the Cookie Editor extension icon** in your toolbar
4. **Click the "Export" button** (looks like a download icon)
5. **Click "Export as JSON"**
6. **Save the file** as `linkedin_cookies.json`

### Step 3: Place Cookie File in Project

```bash
# Copy the exported file to config directory
cp ~/Downloads/linkedin_cookies.json ./config/linkedin_cookies.json

# Or place it anywhere and reference it in .env
```

### Step 4: Configure .env

Edit your `.env` file:

```bash
# Point to your cookie file
LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json
```

### Step 5: Test Authentication

```bash
# Run the application
./run.sh

# Or test with CLI
source .venv/bin/activate
python -c "
from src.scrapers.linkedin import scrape_linkedin_jobs
jobs = scrape_linkedin_jobs(
    job_title='Engineer',
    max_jobs=1,
    headless=False
)
print(f'Success! Found {len(jobs)} job')
"
```

## Method 2: Using Single li_at Cookie (Fallback)

### Step 1: Extract li_at Cookie

1. **Log in to LinkedIn**
2. **Press F12** to open Developer Tools
3. **Go to Application tab** → Storage → Cookies → https://www.linkedin.com
4. **Find cookie named `li_at`**
5. **Copy the value**

### Step 2: Configure .env

```bash
# Comment out or remove LINKEDIN_COOKIE_FILE
# LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json

# Use single cookie instead
LINKEDIN_COOKIE=your_li_at_cookie_value_here
```

## Cookie File Format

The scraper supports multiple cookie export formats:

### Cookie Editor Format (Most Common)

```json
[
  {
    "domain": ".linkedin.com",
    "expirationDate": 1756281600,
    "hostOnly": false,
    "httpOnly": true,
    "name": "li_at",
    "path": "/",
    "sameSite": "None",
    "secure": true,
    "value": "AQEDATxxxxxx..."
  },
  {
    "domain": ".linkedin.com",
    "name": "JSESSIONID",
    "value": "ajax:1234567890",
    ...
  }
]
```

### Playwright Format

```json
[
  {
    "name": "li_at",
    "value": "AQEDATxxxxxx...",
    "domain": ".linkedin.com",
    "path": "/",
    "expires": 1756281600,
    "httpOnly": true,
    "secure": true,
    "sameSite": "None"
  }
]
```

### EditThisCookie Format

```json
{
  "cookies": [
    {
      "domain": ".linkedin.com",
      "name": "li_at",
      "value": "AQEDATxxxxxx...",
      ...
    }
  ]
}
```

All formats are automatically detected and converted.

## Important Notes

### Cookie Filtering

The scraper automatically:
- ✅ Keeps only LinkedIn cookies (`*.linkedin.com`)
- ❌ Removes cookies from other domains
- ✅ Converts to Playwright-compatible format

### Cookie Expiration

LinkedIn cookies typically expire after:
- **li_at cookie**: ~1 year
- **Session cookies**: browser session

**When cookies expire:**
1. Log in to LinkedIn again
2. Export fresh cookies
3. Replace old `linkedin_cookies.json`

### Security Best Practices

⚠️ **Cookie files contain sensitive authentication data!**

**DO:**
- ✅ Keep cookie files in `.gitignore`
- ✅ Use environment variables for paths
- ✅ Rotate cookies regularly
- ✅ Use separate LinkedIn account for scraping

**DON'T:**
- ❌ Commit cookie files to Git
- ❌ Share cookie files
- ❌ Use your personal LinkedIn account
- ❌ Keep expired cookies

### Troubleshooting

**Problem: "No LinkedIn cookies found in the file"**

Solution:
```bash
# Check if file contains LinkedIn cookies
cat config/linkedin_cookies.json | grep linkedin

# Make sure you exported from linkedin.com, not another site
```

**Problem: "Authentication may have failed"**

Solution:
```bash
# 1. Check if cookies are expired
# 2. Try exporting fresh cookies
# 3. Test in visible browser mode (headless=False)
```

**Problem: "Invalid JSON format"**

Solution:
```bash
# Validate JSON syntax
python -m json.tool config/linkedin_cookies.json

# If invalid, re-export from browser
```

**Problem: Cookie file not found**

Solution:
```bash
# Check file path in .env
echo $LINKEDIN_COOKIE_FILE

# Check file exists
ls -la config/linkedin_cookies.json

# Use absolute path if needed
LINKEDIN_COOKIE_FILE=/full/path/to/linkedin_cookies.json
```

## Priority Order

The scraper tries authentication methods in this order:

1. **Cookie file** specified in function parameter
2. **Cookie file** from `LINKEDIN_COOKIE_FILE` env variable
3. **Single cookie** from function parameter
4. **Single cookie** from `LINKEDIN_COOKIE` env variable
5. **Error** if nothing is configured

## Advanced: Programmatic Usage

```python
from src.scrapers import LinkedInScraper

async def scrape_with_cookies():
    async with LinkedInScraper(headless=True) as scraper:
        # Method 1: Use cookie file
        await scraper.authenticate(cookie_file='path/to/cookies.json')

        # Method 2: Use single cookie
        # await scraper.authenticate(cookie_li_at='AQEDATxxxxxx...')

        # Search jobs
        await scraper.search_jobs('Software Engineer')
        # ...

import asyncio
asyncio.run(scrape_with_cookies())
```

## Cookie File Location Options

You can place your cookie file anywhere:

```bash
# Option 1: In project config/ directory (recommended)
LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json

# Option 2: In home directory
LINKEDIN_COOKIE_FILE=~/.linkedin_cookies.json

# Option 3: Absolute path
LINKEDIN_COOKIE_FILE=/Users/yourname/cookies/linkedin.json

# Option 4: Relative to project root
LINKEDIN_COOKIE_FILE=./data/linkedin_cookies.json
```

## Updating Cookies

When LinkedIn cookies expire or you need to update:

```bash
# 1. Export new cookies from browser
# 2. Replace old file
cp ~/Downloads/linkedin_cookies.json ./config/linkedin_cookies.json

# 3. No need to restart - will be loaded on next scrape
```

## Example Cookie File

See `config/linkedin_cookies.json.example` for a template.

**To use:**
```bash
# Copy example file
cp config/linkedin_cookies.json.example config/linkedin_cookies.json

# Edit and add your real cookie values
nano config/linkedin_cookies.json
```

## Summary

✅ **Recommended Setup:**
1. Install Cookie Editor extension
2. Export cookies from linkedin.com
3. Save as `config/linkedin_cookies.json`
4. Set `LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json` in `.env`
5. Done!

This method is more reliable than single cookie and easier to refresh when expired.
