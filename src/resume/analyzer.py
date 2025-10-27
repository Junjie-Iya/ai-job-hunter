"""Resume analyzer using LLM"""
import json
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger

from src.llm import get_llm_provider
from src.config import Config
from src.utils import save_json, generate_timestamp, sanitize_filename
from .parser import PDFParser
from .models import CandidateProfile


class ResumeAnalyzer:
    """Analyze resumes and extract structured candidate profiles"""

    def __init__(self):
        """Initialize resume analyzer with LLM provider"""
        self.llm = get_llm_provider(
            provider=Config.LLM_PROVIDER,
            api_key=Config.LLM_API_KEY,
            base_url=Config.LLM_BASE_URL,
            model=Config.LLM_MODEL,
        )
        self.parser = PDFParser()

    def analyze_resume(
        self,
        pdf_path: Path,
        save_profile: bool = True,
    ) -> CandidateProfile:
        """Analyze resume PDF and extract candidate profile

        Args:
            pdf_path: Path to resume PDF file
            save_profile: Whether to save profile to JSON file

        Returns:
            Structured candidate profile

        Raises:
            FileNotFoundError: If PDF doesn't exist
            ValueError: If PDF is invalid or analysis fails
        """
        logger.info(f"Starting resume analysis: {pdf_path.name}")

        # Validate PDF
        if not self.parser.validate_pdf(pdf_path):
            raise ValueError(f"Invalid or corrupted PDF: {pdf_path}")

        # Extract text
        resume_text = self.parser.extract_text(pdf_path)

        if not resume_text or len(resume_text.strip()) < 100:
            raise ValueError("Insufficient content extracted from PDF")

        # Analyze with LLM
        profile = self._analyze_with_llm(resume_text)

        # Add metadata
        profile.resume_path = str(pdf_path)
        profile.analyzed_at = datetime.now().isoformat()

        # Save profile
        if save_profile:
            self._save_profile(profile, pdf_path)

        logger.info(f"Resume analysis completed: {profile.name or 'Unknown'}")
        return profile

    def _analyze_with_llm(self, resume_text: str) -> CandidateProfile:
        """Use LLM to analyze resume text and extract structured data

        Args:
            resume_text: Extracted resume text

        Returns:
            Candidate profile
        """
        system_message = """You are an expert resume analyzer. Extract comprehensive information from the resume and return it as valid JSON.

Follow this exact JSON schema:
{
  "name": "candidate name or null",
  "email": "email or null",
  "phone": "phone or null",
  "location": "location or null",
  "title": "current/target job title or null",
  "years_of_experience": numeric value or null,
  "summary": "professional summary (2-3 sentences) or null",
  "technical_skills": ["skill1", "skill2"],
  "soft_skills": ["skill1", "skill2"],
  "languages": [{"language": "English", "proficiency": "Native"}],
  "certifications": ["cert1", "cert2"],
  "work_experience": [
    {
      "title": "job title",
      "company": "company name",
      "duration": "2020-2024 or 2020-Present",
      "description": "brief description"
    }
  ],
  "education": [
    {
      "degree": "degree name",
      "institution": "institution name",
      "year": "graduation year or duration"
    }
  ],
  "preferred_roles": ["role1", "role2"],
  "preferred_industries": ["industry1", "industry2"]
}

Be thorough but concise. Extract all available information."""

        user_message = f"Analyze this resume and extract information as JSON:\n\n{resume_text}"

        try:
            logger.debug("Sending resume to LLM for analysis")
            response = self.llm.simple_chat(
                user_message=user_message,
                system_message=system_message,
                temperature=0.3,  # Lower temperature for factual extraction
                json_mode=True,
            )
            logger.debug("Received response from LLM")
            logger.debug(f"LLM Response: {response}")
            # Parse JSON response
            profile_data = json.loads(response)
            profile = CandidateProfile(**profile_data)

            logger.debug(f"Successfully parsed profile: {len(profile.technical_skills)} skills")
            return profile

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.debug(f"Response was: {response[:500]}")
            raise ValueError("LLM did not return valid JSON")

        except Exception as e:
            logger.error(f"Resume analysis failed: {e}")
            raise

    def _save_profile(self, profile: CandidateProfile, original_pdf: Path) -> Path:
        """Save candidate profile to JSON file

        Args:
            profile: Candidate profile to save
            original_pdf: Original PDF file path

        Returns:
            Path to saved JSON file
        """
        # Generate filename
        base_name = sanitize_filename(original_pdf.stem)
        timestamp = generate_timestamp()
        filename = f"{base_name}_{timestamp}.json"
        filepath = Config.PROFILE_DIR / filename

        # Save JSON
        save_json(profile.model_dump(), filepath)
        logger.info(f"Saved profile to: {filepath}")

        return filepath

    def load_profile(self, profile_path: Path) -> CandidateProfile:
        """Load candidate profile from JSON file

        Args:
            profile_path: Path to profile JSON file

        Returns:
            Candidate profile
        """
        with open(profile_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return CandidateProfile(**data)

    def get_profile_summary(self, profile: CandidateProfile) -> str:
        """Generate human-readable profile summary

        Args:
            profile: Candidate profile

        Returns:
            Formatted summary string
        """
        summary_parts = []

        if profile.name:
            summary_parts.append(f"Name: {profile.name}")

        if profile.title:
            summary_parts.append(f"Title: {profile.title}")

        if profile.years_of_experience:
            summary_parts.append(f"Experience: {profile.years_of_experience} years")

        if profile.technical_skills:
            skills = ", ".join(profile.technical_skills[:10])
            summary_parts.append(f"Key Skills: {skills}")

        if profile.languages:
            langs = ", ".join([f"{l['language']} ({l['proficiency']})" for l in profile.languages])
            summary_parts.append(f"Languages: {langs}")

        return "\n".join(summary_parts)
