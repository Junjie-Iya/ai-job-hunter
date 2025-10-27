# Resume Analysis Module Documentation

## Overview

The Resume Analysis module extracts structured information from PDF resumes using AI. It parses PDF files, extracts text content, and uses LLM to analyze and structure the candidate information.

## Architecture

```
resume/
├── __init__.py          # Module exports
├── models.py           # Data models (CandidateProfile)
├── parser.py           # PDF text extraction
└── analyzer.py         # Main resume analyzer with LLM
```

## Core Components

### 1. CandidateProfile Model

Structured representation of candidate information:

```python
from src.resume import CandidateProfile

profile = CandidateProfile(
    name="John Doe",
    email="john@example.com",
    title="Software Engineer",
    years_of_experience=5.0,
    technical_skills=["Python", "JavaScript", "Docker"],
    languages=[
        {"language": "English", "proficiency": "Native"},
        {"language": "French", "proficiency": "Professional"}
    ],
    work_experience=[...],
    education=[...]
)
```

### 2. PDFParser

Low-level PDF text extraction:

```python
from src.resume.parser import PDFParser
from pathlib import Path

parser = PDFParser()

# Extract text
text = parser.extract_text(Path("resume.pdf"))

# Validate PDF
is_valid = parser.validate_pdf(Path("resume.pdf"))
```

### 3. ResumeAnalyzer

High-level resume analysis with LLM:

```python
from src.resume import ResumeAnalyzer
from pathlib import Path

analyzer = ResumeAnalyzer()

# Analyze resume
profile = analyzer.analyze_resume(
    pdf_path=Path("resume.pdf"),
    save_profile=True  # Save to data/profiles/
)

# Access profile data
print(profile.name)
print(profile.technical_skills)
print(profile.years_of_experience)
```

## Usage Examples

### Basic Analysis

```python
from pathlib import Path
from src.resume import ResumeAnalyzer

analyzer = ResumeAnalyzer()

# Analyze a resume
pdf_path = Path("data/resumes/john_doe_resume.pdf")
profile = analyzer.analyze_resume(pdf_path)

# Print summary
print(analyzer.get_profile_summary(profile))
```

Output:
```
Name: John Doe
Title: Software Engineer
Experience: 5.0 years
Key Skills: Python, JavaScript, React, Docker, AWS, SQL
Languages: English (Native), French (Professional)
```

### Load Existing Profile

```python
# Load previously analyzed profile
profile_path = Path("data/profiles/john_doe_resume_20250127_143022.json")
profile = analyzer.load_profile(profile_path)

print(f"Loaded profile for: {profile.name}")
print(f"Technical skills: {', '.join(profile.technical_skills)}")
```

### Batch Processing

```python
from pathlib import Path
from src.resume import ResumeAnalyzer
from loguru import logger

analyzer = ResumeAnalyzer()
resume_dir = Path("data/resumes")

for pdf_file in resume_dir.glob("*.pdf"):
    try:
        logger.info(f"Processing: {pdf_file.name}")
        profile = analyzer.analyze_resume(pdf_file)
        print(f"Analyzed: {profile.name or 'Unknown'}")
    except Exception as e:
        logger.error(f"Failed to process {pdf_file.name}: {e}")
```

### Programmatic Access

```python
profile = analyzer.analyze_resume(Path("resume.pdf"))

# Access structured data
for exp in profile.work_experience:
    print(f"{exp['title']} at {exp['company']}")
    print(f"Duration: {exp['duration']}")
    print(f"Description: {exp['description']}")
    print()

for edu in profile.education:
    print(f"{edu['degree']} from {edu['institution']} ({edu['year']})")
```

## Data Model

### CandidateProfile Fields

**Basic Information:**
- `name`: Candidate name (optional)
- `email`: Email address (optional)
- `phone`: Phone number (optional)
- `location`: Current location (optional)

**Professional Summary:**
- `title`: Current/target job title (optional)
- `years_of_experience`: Total years of experience (float, optional)
- `summary`: Professional summary text (optional)

**Skills:**
- `technical_skills`: List of technical skills
- `soft_skills`: List of soft skills
- `languages`: List of dicts with `language` and `proficiency`
- `certifications`: List of certifications

**Experience:**
- `work_experience`: List of dicts with:
  - `title`: Job title
  - `company`: Company name
  - `duration`: Time period (e.g., "2020-2024")
  - `description`: Brief description

**Education:**
- `education`: List of dicts with:
  - `degree`: Degree name
  - `institution`: Institution name
  - `year`: Graduation year or period

**Preferences:**
- `preferred_roles`: List of preferred job roles
- `preferred_industries`: List of preferred industries

**Metadata:**
- `resume_path`: Path to original PDF
- `analyzed_at`: ISO timestamp of analysis

## Output Storage

Analyzed profiles are saved to `data/profiles/` with naming convention:
```
{original_filename}_{timestamp}.json
```

Example: `john_doe_resume_20250127_143022.json`

## Error Handling

```python
from pathlib import Path
from src.resume import ResumeAnalyzer
from loguru import logger

analyzer = ResumeAnalyzer()

try:
    profile = analyzer.analyze_resume(Path("resume.pdf"))
except FileNotFoundError:
    logger.error("PDF file not found")
except ValueError as e:
    logger.error(f"Invalid PDF or analysis failed: {e}")
except Exception as e:
    logger.error(f"Unexpected error: {e}")
```

## CLI Usage

```bash
# Analyze a single resume
python -m src.resume.analyzer --pdf path/to/resume.pdf

# Analyze and save profile
python -m src.resume.analyzer --pdf resume.pdf --save

# Load and display existing profile
python -m src.resume.analyzer --load data/profiles/profile.json
```

## Configuration

The analyzer uses LLM configuration from `.env`:

```bash
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-xxx
LLM_MODEL=deepseek-chat
```

Analysis parameters:
- Temperature: 0.3 (lower for factual extraction)
- JSON Mode: Enabled for structured output
- Max Tokens: Automatic based on resume length

## Best Practices

1. **PDF Quality**: Ensure PDFs contain text (not just images)
2. **File Validation**: Always validate PDFs before processing
3. **Error Handling**: Catch and log exceptions for batch processing
4. **Profile Storage**: Keep profiles for future job matching
5. **Privacy**: Store resume data securely, comply with data protection laws

## Limitations

- PDF must contain extractable text (not scanned images)
- OCR not currently supported
- Minimum 100 characters required for analysis
- Complex layouts may affect extraction quality
- LLM quality depends on provider and model

## Future Enhancements

- OCR support for scanned PDFs
- Multi-format support (DOCX, HTML)
- Image extraction (profile photos, charts)
- Resume quality scoring
- Keyword optimization suggestions
