"""Resume data models"""
from typing import List, Optional
from pydantic import BaseModel, Field


class CandidateProfile(BaseModel):
    """Structured candidate profile extracted from resume"""

    # Basic Information
    name: Optional[str] = Field(None, description="Candidate name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="Current location")

    # Professional Summary
    title: Optional[str] = Field(None, description="Current/target job title")
    years_of_experience: Optional[float] = Field(None, description="Total years of experience")
    summary: Optional[str] = Field(None, description="Professional summary")

    # Skills
    technical_skills: List[str] = Field(default_factory=list, description="Technical skills")
    soft_skills: List[str] = Field(default_factory=list, description="Soft skills")
    languages: List[dict] = Field(default_factory=list, description="Language skills with proficiency")
    certifications: List[str] = Field(default_factory=list, description="Certifications")

    # Experience
    work_experience: List[dict] = Field(default_factory=list, description="Work history")

    # Education
    education: List[dict] = Field(default_factory=list, description="Educational background")

    # Preferences
    preferred_roles: List[str] = Field(default_factory=list, description="Preferred job roles")
    preferred_industries: List[str] = Field(default_factory=list, description="Preferred industries")

    # Metadata
    resume_path: Optional[str] = Field(None, description="Path to original resume file")
    analyzed_at: Optional[str] = Field(None, description="Analysis timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "title": "Software Engineer",
                "years_of_experience": 5.0,
                "technical_skills": ["Python", "JavaScript", "React", "Docker"],
                "languages": [
                    {"language": "English", "proficiency": "Native"},
                    {"language": "French", "proficiency": "Professional"}
                ],
                "work_experience": [
                    {
                        "title": "Senior Software Engineer",
                        "company": "Tech Corp",
                        "duration": "2020-2024",
                        "description": "Led development of microservices"
                    }
                ],
                "education": [
                    {
                        "degree": "Master of Computer Science",
                        "institution": "University of Technology",
                        "year": "2019"
                    }
                ]
            }
        }
