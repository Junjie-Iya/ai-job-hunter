# API Documentation

## Overview

The AI Agent Job Hunt API provides endpoints for resume analysis, job scraping, and job matching.

## Base URL

```
http://localhost:5555/api
```

## Endpoints

### 1. Upload and Analyze Resume

**Endpoint:** `POST /api/upload-resume`

**Description:** Upload a PDF resume for AI-powered analysis

**Request:**
- Content-Type: `multipart/form-data`
- Body:
  - `resume`: PDF file (max 16MB)

**Response:**

```json
{
  "success": true,
  "profile": {
    "name": "John Doe",
    "email": "john@example.com",
    "title": "Software Engineer",
    "years_of_experience": 5.0,
    "technical_skills": ["Python", "JavaScript", "Docker"],
    "languages": [
      {"language": "English", "proficiency": "Native"}
    ],
    "work_experience": [...],
    "education": [...],
    "analyzed_at": "2025-01-27T14:30:22"
  },
  "summary": "Name: John Doe\nTitle: Software Engineer\n..."
}
```

**Error Response:**

```json
{
  "error": "Error message"
}
```

**Status Codes:**
- 200: Success
- 400: Invalid request (no file, wrong format)
- 500: Server error

---

### 2. Get All Profiles

**Endpoint:** `GET /api/profiles`

**Description:** Retrieve list of all analyzed resume profiles

**Response:**

```json
{
  "profiles": [
    {
      "filename": "john_doe_20250127_143022.json",
      "name": "John Doe",
      "title": "Software Engineer",
      "analyzed_at": "2025-01-27T14:30:22"
    }
  ]
}
```

**Status Codes:**
- 200: Success
- 500: Server error

---

### 3. Get Specific Profile

**Endpoint:** `GET /api/profile/<filename>`

**Description:** Retrieve a specific profile by filename

**Parameters:**
- `filename`: Profile JSON filename

**Response:**

```json
{
  "profile": {
    "name": "John Doe",
    "email": "john@example.com",
    ...
  },
  "summary": "Name: John Doe\n..."
}
```

**Status Codes:**
- 200: Success
- 404: Profile not found
- 500: Server error

---

### 4. Search Jobs

**Endpoint:** `POST /api/search-jobs`

**Description:** Search and scrape jobs from LinkedIn with optional profile matching

**Request:**

```json
{
  "job_title": "Software Engineer",
  "exp_level": "mid",
  "posted_in": "week",
  "max_jobs": 10,
  "location": "Paris, France",
  "profile_filename": "john_doe_20250127_143022.json"
}
```

**Request Fields:**
- `job_title` (required): Job title keyword
- `exp_level` (optional): Experience level
  - Values: `internship`, `entry`, `associate`, `mid`, `senior`, `director`, `executive`
- `posted_in` (optional): Time filter
  - Values: `24h`, `week`, `month`
  - Default: `week`
- `max_jobs` (optional): Maximum jobs to scrape
  - Range: 1-50
  - Default: 10
- `location` (optional): Location filter
- `profile_filename` (optional): Profile for matching

**Response:**

```json
{
  "success": true,
  "count": 10,
  "jobs": [
    {
      "company_name": "Tech Corp",
      "company_logo_url": "https://...",
      "job_title": "Senior Software Engineer",
      "job_type": "Hybrid",
      "location": "Paris, France",
      "contract_type": "CDI",
      "technical_skills": ["Python", "React", "AWS"],
      "language_skills": [
        {"language": "English", "level": "Professional"}
      ],
      "apply_url": "https://linkedin.com/jobs/view/123456",
      "job_responsibilities": "Lead backend development...",
      "job_qualifications": "5+ years experience...",
      "company_description": "Leading AI company...",
      "match_score": 4.5,
      "match_reason": "Strong Python background aligns with requirements",
      "source": "linkedin",
      "scraped_at": "2025-01-27T14:30:22",
      "job_id": "123456"
    }
  ]
}
```

**Status Codes:**
- 200: Success
- 400: Invalid request (missing job_title)
- 500: Server error

---

### 5. Get Scraped Jobs

**Endpoint:** `GET /api/jobs`

**Description:** Get list of all scraped job files

**Response:**

```json
{
  "job_files": [
    {
      "filename": "linkedin_Software_Engineer_20250127_143022.json",
      "modified_at": 1706364622
    }
  ]
}
```

**Status Codes:**
- 200: Success
- 500: Server error

---

### 6. Health Check

**Endpoint:** `GET /api/health`

**Description:** Check if API is running

**Response:**

```json
{
  "status": "healthy"
}
```

**Status Codes:**
- 200: Success

---

## Data Models

### CandidateProfile

```typescript
{
  name?: string
  email?: string
  phone?: string
  location?: string
  title?: string
  years_of_experience?: number
  summary?: string
  technical_skills: string[]
  soft_skills: string[]
  languages: Array<{
    language: string
    proficiency: string
  }>
  certifications: string[]
  work_experience: Array<{
    title: string
    company: string
    duration: string
    description: string
  }>
  education: Array<{
    degree: string
    institution: string
    year: string
  }>
  preferred_roles: string[]
  preferred_industries: string[]
  resume_path?: string
  analyzed_at?: string
}
```

### JobPosting

```typescript
{
  company_name: string
  company_logo_url?: string
  job_title: string
  job_type?: string  // "On-site" | "Hybrid" | "Remote"
  location?: string
  contract_type?: string  // "CDI" | "CDD" | "Intern" | "Contract"
  technical_skills: string[]
  language_skills: Array<{
    language: string
    level: string
  }>
  apply_url: string
  job_responsibilities?: string
  job_qualifications?: string
  company_description?: string
  match_score?: number  // 0-5
  match_reason?: string
  source: string  // "linkedin"
  scraped_at?: string
  job_id?: string
}
```

## Error Handling

All endpoints return consistent error format:

```json
{
  "error": "Descriptive error message"
}
```

Common HTTP status codes:
- 400: Bad Request (invalid input)
- 404: Not Found
- 500: Internal Server Error

## Rate Limiting

Currently no rate limiting implemented. Consider adding in production:

- Resume upload: 10 requests/hour
- Job search: 5 requests/hour
- Profile retrieval: Unlimited

## Authentication

Currently no authentication required. Consider adding in production:

- API key authentication
- JWT tokens
- OAuth integration

## CORS

CORS is enabled by default. Configure in production as needed.

## Examples

### cURL Examples

**Upload Resume:**
```bash
curl -X POST http://localhost:5555/api/upload-resume \
  -F "resume=@path/to/resume.pdf"
```

**Search Jobs:**
```bash
curl -X POST http://localhost:5555/api/search-jobs \
  -H "Content-Type: application/json" \
  -d '{
    "job_title": "Software Engineer",
    "exp_level": "mid",
    "max_jobs": 10
  }'
```

**Get Profiles:**
```bash
curl http://localhost:5555/api/profiles
```

### JavaScript Examples

**Upload Resume:**
```javascript
const formData = new FormData();
formData.append('resume', fileInput.files[0]);

const response = await fetch('/api/upload-resume', {
  method: 'POST',
  body: formData
});

const data = await response.json();
console.log(data.profile);
```

**Search Jobs:**
```javascript
const response = await fetch('/api/search-jobs', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    job_title: 'Software Engineer',
    exp_level: 'mid',
    max_jobs: 20
  })
});

const data = await response.json();
console.log(data.jobs);
```

### Python Examples

**Upload Resume:**
```python
import requests

files = {'resume': open('resume.pdf', 'rb')}
response = requests.post('http://localhost:5555/api/upload-resume', files=files)
data = response.json()
print(data['profile'])
```

**Search Jobs:**
```python
import requests

payload = {
    'job_title': 'Software Engineer',
    'exp_level': 'mid',
    'max_jobs': 10
}

response = requests.post('http://localhost:5555/api/search-jobs', json=payload)
data = response.json()
print(f"Found {data['count']} jobs")
```

## WebSocket Support

Not currently implemented. Consider adding for:
- Real-time job scraping progress
- Live job matching updates
- Notification system

## Future Enhancements

- GraphQL API support
- Pagination for large datasets
- Filtering and sorting options
- Bulk operations
- Webhooks for job alerts
- API versioning
