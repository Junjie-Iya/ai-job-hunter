"""PDF resume parser"""
from pathlib import Path
from typing import Optional
import pdfplumber
from loguru import logger


class PDFParser:
    """Extract text content from PDF resumes"""

    @staticmethod
    def extract_text(pdf_path: Path) -> str:
        """Extract text content from PDF file

        Args:
            pdf_path: Path to PDF file

        Returns:
            Extracted text content

        Raises:
            FileNotFoundError: If PDF file doesn't exist
            Exception: If PDF parsing fails
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        try:
            logger.info(f"Extracting text from PDF: {pdf_path.name}")
            text_content = []

            with pdfplumber.open(pdf_path) as pdf:
                logger.debug(f"PDF has {len(pdf.pages)} pages")

                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_content.append(page_text)
                        logger.debug(f"Extracted {len(page_text)} chars from page {page_num}")

            full_text = "\n\n".join(text_content)
            logger.info(f"Successfully extracted {len(full_text)} total characters")

            return full_text

        except Exception as e:
            logger.error(f"Failed to extract text from PDF: {e}")
            raise

    @staticmethod
    def validate_pdf(pdf_path: Path) -> bool:
        """Validate if file is a readable PDF

        Args:
            pdf_path: Path to PDF file

        Returns:
            True if valid PDF, False otherwise
        """
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Try to access first page
                if len(pdf.pages) > 0:
                    _ = pdf.pages[0].extract_text()
                    return True
            return False
        except Exception as e:
            logger.warning(f"PDF validation failed: {e}")
            return False
