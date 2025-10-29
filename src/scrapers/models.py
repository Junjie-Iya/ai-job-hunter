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
    job_responsibilities_zh: Optional[str] = Field(None, description="Brief job responsibilities in Chinese")
    job_qualifications: Optional[str] = Field(None, description="Brief qualifications required")
    job_qualifications_zh: Optional[str] = Field(None, description="Brief qualifications required in Chinese")
    company_description: Optional[str] = Field(None, description="Brief company description")
    company_description_zh: Optional[str] = Field(None, description="Brief company description in Chinese")

    # Matching (filled by matching module)
    match_score: Optional[float] = Field(None, ge=0, le=5, description="Match score 0-5")
    match_reason: Optional[str] = Field(None, description="One-line match reasoning")
    match_reason_zh: Optional[str] = Field(None, description="One-line match reasoning in Chinese")

    # Recommendation (based on salary, location, company, industry)
    recommendation_score: Optional[float] = Field(None, ge=0, le=5, description="Recommendation score 0-5")
    recommendation_reason: Optional[str] = Field(None, description="Key points for recommendation")
    recommendation_reason_zh: Optional[str] = Field(None, description="Key points for recommendation in Chinese")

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
                "job_responsibilities_zh": "领导后端开发团队...",
                "job_qualifications": "5+ years experience with Python...",
                "job_qualifications_zh": "5年以上Python开发经验...",
                "company_description": "Leading tech company in AI...",
                "company_description_zh": "人工智能领域的领先科技公司...",
                "match_score": 4.5,
                "match_reason": "Strong Python background aligns with requirements",
                "match_reason_zh": "丰富的Python背景符合岗位要求",
                "recommendation_score": 4.2,
                "recommendation_reason": "• Competitive salary range\n• Prime location in Paris\n• Growing AI industry",
                "recommendation_reason_zh": "• 薪资具有竞争力\n• 巴黎优质地段\n• AI行业发展迅速"
            }
        }
