# Form Auto-Fill Documentation

## Overview

The form auto-fill system allows you to automatically fill job information into external forms (like Lark/Feishu, Google Forms, Typeform, etc.) after scraping jobs from LinkedIn.

**Key Features:**
- ✅ Automatic navigation back to LinkedIn after filling (seamless workflow)
- ✅ Salary information extraction and auto-fill
- ✅ Multi-strategy field detection for robust form filling
- ✅ Optional automatic form submission
- ✅ Extensible architecture for multiple platforms

## Architecture

### Extensible Design

The system is designed to be highly extensible:

```
src/forms/
├── base.py              # Abstract base classes (platform-agnostic)
├── lark_filler.py       # Lark/Feishu implementation
├── google_filler.py     # Future: Google Forms
├── typeform_filler.py   # Future: Typeform
└── configs/             # Form configurations
    ├── lark_job_poster.json
    └── google_job_form.json (future)
```

### Key Components

1. **`FormFiller` (Abstract Base Class)**
   - Defines the interface for all form fillers
   - Provides common functionality (field extraction, value transformation)
   - Platform-agnostic

2. **`LarkFormFiller`**
   - Implementation for Lark/Feishu forms
   - Uses Playwright for browser automation
   - Supports text, select, and multi-select fields

3. **`FormConfig`**
   - JSON-based configuration
   - Defines field mappings and transformations
   - Easy to customize without code changes

## Configuration

### 1. Environment Variables

Add to your `.env` file:

```bash
# Enable form filling
ENABLE_FORM_FILL=true

# Path to form configuration JSON
FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json

# Auto-submit form after filling (optional, default: false)
AUTO_SUBMIT_FORM=false  # Set to true to automatically submit forms
```

**⚠️ Warning about AUTO_SUBMIT_FORM:**
- When set to `true`, forms will be automatically submitted after filling
- Use with caution! Test thoroughly with dummy data first
- Recommended: Keep as `false` to manually review before submission
- Useful for: Automated workflows after thorough testing

### 2. Form Configuration File

Edit `src/forms/configs/lark_job_poster.json`:

```json
{
  "name": "Job Poster (Lark)",
  "platform": "lark",
  "url": "https://your-feishu-form-url.com/...",
  "submit_selector": "button.base-form-container_form_submit_btn",
  "wait_after_fill": 800,
  "fields": [
    {
      "name": "Company Name",
      "field_type": "text",
      "source_field": "company_name",
      "required": true
    },
    {
      "name": "Job Type",
      "field_type": "select",
      "source_field": "job_type",
      "options": {
        "On-site": "On-site",
        "Hybrid": "Hybrid",
        "Remote": "Remote"
      }
    }
  ]
}
```

### Field Configuration Options

| Parameter | Type | Description |
|-----------|------|-------------|
| `name` | string | Display name of the field (must match form) |
| `field_type` | string | `text`, `select`, `multi_select`, `number` |
| `source_field` | string | Field from JobPosting model |
| `selector` | string | (Optional) CSS selector to locate field |
| `options` | object | (Optional) Value mapping for select fields |
| `transform` | string | (Optional) Transform function name |
| `required` | boolean | Whether field is required |

### Available Transformations

| Transform | Description | Example |
|-----------|-------------|---------|
| `join_comma` | Join list with comma | `["Python", "Java"]` → `"Python, Java"` |
| `join_semicolon` | Join list with semicolon | `["A", "B"]` → `"A; B"` |
| `to_string` | Convert to string | `3.5` → `"3.5"` |
| `to_float` | Convert to float | `"3.5"` → `3.5` |
| `language_list` | Extract language names | `[{lang: "EN"}]` → `["EN"]` |

## Usage

### Programmatic Usage

```python
from src.scrapers import LinkedInScraper
from src.forms import LarkFormFiller
from pathlib import Path

async def scrape_and_fill():
    # Load form configuration
    config_path = Path("./src/forms/configs/lark_job_poster.json")

    # Create form filler
    async with LarkFormFiller.from_config_file(str(config_path)) as form_filler:
        # Create scraper
        async with LinkedInScraper(headless=False) as scraper:
            jobs = await scraper.scrape_jobs(
                job_title="Software Engineer",
                max_jobs=5,
                form_filler=form_filler  # Pass form filler
            )

    print(f"Scraped and filled {len(jobs)} jobs")

# Manual form filling with submission control
async def fill_single_form():
    from src.forms import LarkFormFiller

    config_path = "./src/forms/configs/lark_job_poster.json"
    filler = LarkFormFiller.from_config_file(config_path)

    job_data = {
        "company_name": "Google",
        "job_title": "Software Engineer",
        # ... more fields
    }

    # Fill without submitting (default)
    await filler.fill_form(job_data, submit=False)

    # Fill and submit
    await filler.fill_form(job_data, submit=True)
```

### Web Interface Usage

The form filling is automatically integrated when enabled in `.env`:

1. Set `ENABLE_FORM_FILL=true` in `.env`
2. Configure `FORM_CONFIG_PATH`
3. (Optional) Set `AUTO_SUBMIT_FORM=true` to auto-submit forms
4. Use the web interface normally
5. Forms will be auto-filled (and optionally submitted) after each job is scraped

**Recommended Workflow:**
1. Start with `AUTO_SUBMIT_FORM=false` and `LINKEDIN_HEADLESS=false`
2. Test form filling with a few jobs to verify accuracy
3. Once confident, optionally enable `AUTO_SUBMIT_FORM=true`

## Adding Support for New Form Platforms

### 1. Create New Filler Class

```python
# src/forms/google_filler.py
from .base import FormFiller, FormField

class GoogleFormFiller(FormFiller):
    async def fill_form(self, data, submit=True):
        # Implementation for Google Forms
        pass

    async def fill_field(self, field, value):
        # Field-specific logic for Google Forms
        pass
```

### 2. Create Configuration

```json
// src/forms/configs/google_job_form.json
{
  "name": "Job Form (Google)",
  "platform": "google",
  "url": "https://docs.google.com/forms/...",
  "fields": [...]
}
```

### 3. Export in `__init__.py`

```python
from .google_filler import GoogleFormFiller
__all__ = [..., "GoogleFormFiller"]
```

## Field Type Examples

### Text Field
```json
{
  "name": "Company Name",
  "field_type": "text",
  "source_field": "company_name"
}
```

### Single Select
```json
{
  "name": "Job Type",
  "field_type": "select",
  "source_field": "job_type",
  "options": {
    "Remote": "Remote Work",
    "On-site": "Office"
  }
}
```

### Multi-Select
```json
{
  "name": "Languages",
  "field_type": "multi_select",
  "source_field": "language_skills",
  "transform": "language_list",
  "options": {
    "English": "English",
    "French": "French"
  }
}
```

### Transformed Field
```json
{
  "name": "Skills",
  "field_type": "text",
  "source_field": "technical_skills",
  "transform": "join_comma"
}
```

## Troubleshooting

### Form Not Filling

1. **Check URL**: Ensure `url` in config matches your form URL
2. **Check Selectors**: Field names must match exactly
3. **Check Transform**: Verify transformation functions are correct
4. **Enable Debug**: Set `LINKEDIN_HEADLESS=false` to see browser

### Field Not Found

- The `name` field must match the exact text in the form
- Use `selector` parameter for custom CSS selectors if needed

### Value Not Mapping

- Check `options` mapping for select fields
- Verify `transform` function is appropriate for data type

### Form Not Submitting

1. **Check Submit Selector**: Verify `submit_selector` in config matches the button
2. **Button Disabled**: Form may have validation preventing submission
3. **Check Logs**: Look for "Submit button not found" or "Submit button is disabled" messages
4. **Test Manually**: Set `AUTO_SUBMIT_FORM=false` and verify form fills correctly first

**Common Submit Button Selectors:**
- Lark: `button.base-form-container_form_submit_btn`
- Google Forms: `div[role="button"][jsname="M2UYVd"]`
- Generic: `button[type="submit"]` or `input[type="submit"]`

## Security Notes

⚠️ **Important:**
- Form URLs may contain sensitive information
- Never commit form URLs to version control
- Use environment variables for sensitive configuration
- Test with dummy data first

## Future Extensions

Planned support for:
- ✅ Lark/Feishu Forms
- ⏳ Google Forms
- ⏳ Typeform
- ⏳ Microsoft Forms
- ⏳ Custom webhook integration
- ⏳ Batch form submission
- ⏳ Form submission validation
