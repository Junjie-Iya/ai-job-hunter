"""Job posting data models"""
from typing import List, Optional
from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    """Structured job posting information"""

    # Basic Information
    company_name: str = Field(..., description="Company name")
    company_logo_url: Optional[str] = Field(None, description="Company logo URL")
    job_title: str = Field(..., description="Job title")

    # Location and Type
    job_type: Optional[str] = Field(None, description="On-site/Hybrid/Remote")
    location: Optional[str] = Field(None, description="Work location")
    contract_type: Optional[str] = Field(None, description="CDI/CDD/Intern/Contract")
    salary: Optional[str] = Field(None, description="Salary information or 'unknown' if not specified")

    # Skills Required
    technical_skills: List[str] = Field(default_factory=list, description="Required technical skills")
    language_skills: List[dict] = Field(default_factory=list, description="Required language skills")

    # Application
    apply_url: str = Field(..., description="Application URL")

    # Descriptions
    job_responsibilities: Optional[str] = Field(None, description="Brief job responsibilities")
    job_qualifications: Optional[str] = Field(None, description="Brief qualifications required")
    company_description: Optional[str] = Field(None, description="Brief company description")

    # Matching (filled by matching module)
    match_score: Optional[float] = Field(None, ge=0, le=5, description="Match score 0-5")
    match_reason: Optional[str] = Field(None, description="One-line match reasoning")

    # Metadata
    source: str = Field(default="linkedin", description="Job source platform")
    scraped_at: Optional[str] = Field(None, description="Scraping timestamp")
    job_id: Optional[str] = Field(None, description="Platform-specific job ID")

    class Config:
        json_schema_extra = {
            "example": {
                "company_name": "Tech Corp",
                "company_logo_url": "https://logo.url",
                "job_title": "Senior Software Engineer",
                "job_type": "Hybrid",
                "location": "Paris, France",
                "contract_type": "CDI",
                "salary": "$120k-$150k/year",
                "technical_skills": ["Python", "React", "AWS"],
                "language_skills": [
                    {"language": "English", "level": "Professional"},
                    {"language": "French", "level": "Fluent"}
                ],
                "apply_url": "https://linkedin.com/jobs/view/123456",
                "job_responsibilities": "Lead backend development team...",
                "job_qualifications": "5+ years experience with Python...",
                "company_description": "Leading tech company in AI...",
                "match_score": 4.5,
                "match_reason": "Strong Python background aligns with requirements"
            }
        }
