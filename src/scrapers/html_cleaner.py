"""HTML cleaning utilities for scraping"""
import re
from bs4 import BeautifulSoup
from loguru import logger


def clean_linkedin_job_html(html_content: str) -> str:
    """Clean LinkedIn job HTML to reduce token usage while preserving essential information

    Args:
        html_content: Raw HTML from LinkedIn job details page

    Returns:
        Cleaned text with essential job information
    """
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # STEP 1: Extract important info BEFORE removing elements
        extracted_info = []

        # Extract company logo URL (from img tag before deleting it)
        logo_img = soup.find('img', alt=lambda x: x and 'logo' in x.lower())
        if logo_img and logo_img.get('src'):
            extracted_info.append(f"Company Logo URL: {logo_img['src']}")

        # Extract apply URL (before removing buttons/links)
        # Priority: External apply link > Easy Apply button
        apply_url = None

        # Look for external apply links (company website)
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            text = link.get_text(strip=True).lower()
            # Check if it's an apply link to external site
            if ('apply' in text or 'application' in text) and href.startswith('http') and 'linkedin.com' not in href:
                apply_url = href
                extracted_info.append(f"Apply URL (External): {apply_url}")
                break

        # If no external apply, check for Easy Apply
        if not apply_url:
            easy_apply_btn = soup.find('button', class_=lambda x: x and 'jobs-apply-button' in x)
            if easy_apply_btn:
                extracted_info.append("Apply Method: Easy Apply (on LinkedIn)")

        # Extract job type info (from buttons before deleting them)
        job_types = set()  # Use set to avoid duplicates
        seniority_levels = set()

        for button in soup.find_all('button'):
            text = button.get_text(strip=True)

            # Extract work type (Remote/Hybrid/On-site)
            for keyword in ['Remote', 'Hybrid', 'On-site']:
                if keyword in text:
                    job_types.add(keyword)

            # Extract employment type (Full-time/Part-time/Contract)
            for keyword in ['Full-time', 'Part-time', 'Contract', 'Temporary', 'Internship']:
                if keyword in text:
                    job_types.add(keyword)

            # Extract seniority level
            for keyword in ['Internship', 'Entry level', 'Associate', 'Mid-Senior level', 'Director', 'Executive']:
                if keyword in text:
                    seniority_levels.add(keyword)

        # Add extracted info
        if job_types:
            extracted_info.append(f"Employment Type: {', '.join(sorted(job_types))}")
        if seniority_levels:
            extracted_info.append(f"Seniority Level: {', '.join(sorted(seniority_levels))}")

        # STEP 2: Now remove unnecessary elements
        for element in soup.find_all(['script', 'style', 'svg', 'img', 'button', 'nav', 'footer']):
            element.decompose()

        # Remove elements with specific classes (navigation, ads, marketing, etc.)
        remove_classes = [
            'artdeco-button',
            'artdeco-dropdown',
            'jobs-search__job-details--header',
            'jobs-company__box',
            'jobs-unified-top-card__container-header',
            'jobs-unified-top-card__top-buttons',
            'share-box',
            'jobs-premium-applicant-insights',
            'jobs-apply-button',
            'jobs-details__smp-promo',  # AI tools promo
            'job-details-premium-upsell',
            'jobs-premium-upsell',
            'jobs-details-top-card__job-insight',
            'job-details-jobs-unified-top-card__job-insight',
            'artdeco-inline-feedback',
            'hiring-applicant-insights',
            'meet-the-hiring-team',
            'org-interest-pipeline',  # "Interested in working with us"
        ]

        for cls in remove_classes:
            for element in soup.find_all(class_=lambda x: x and cls in x):
                element.decompose()

        # Remove specific marketing/noise sections by text content
        noise_keywords = [
            'Try Premium',
            'Meet the hiring team',
            'See how you compare',
            'curated AI tools',
            'Interested in working with us',
            'Access exclusive applicant insights',
            'applicants have',
            'Job poster',
            'Show more',
            'show more',
            'Show less',
            'Promoted by hirer',
            'No response insights',
        ]

        for element in soup.find_all(text=lambda x: x and any(keyword in x for keyword in noise_keywords)):
            parent = element.find_parent()
            if parent:
                parent.decompose()

        # Remove elements by data attributes (tracking, analytics)
        for element in soup.find_all(attrs={'data-tracking': True}):
            element.decompose()

        for element in soup.find_all(attrs={'data-control-name': True}):
            element.decompose()

        # Extract text and clean up
        text = soup.get_text(separator='\n', strip=True)

        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n+', '\n\n', text)  # Multiple newlines to double newline
        text = re.sub(r' +', ' ', text)  # Multiple spaces to single space

        # Remove empty lines and special separators
        lines = [line.strip() for line in text.split('\n') if line.strip() and line.strip() != '·']

        # Remove lines that are just timestamps or metadata
        lines = [line for line in lines if not re.match(r'^\d+\s+(hour|day|week|month)s?\s+ago$', line)]
        lines = [line for line in lines if not re.match(r'^Over \d+ applicants?$', line)]
        lines = [line for line in lines if line not in ['3rd', '2nd', '1st']]  # LinkedIn connection degree

        text = '\n'.join(lines)

        # STEP 3: Prepend extracted info at the beginning
        if extracted_info:
            text = '\n'.join(extracted_info) + '\n\n' + text

        logger.info(f"Cleaned HTML: {len(html_content)} chars -> {len(text)} chars ({len(text)/len(html_content)*100:.1f}%)")

        return text

    except Exception as e:
        logger.error(f"Failed to clean HTML: {e}")
        # Fallback: return truncated original HTML
        return html_content[:8000]


def extract_job_sections(html_content: str) -> dict:
    """Extract specific sections from LinkedIn job HTML

    Args:
        html_content: Raw HTML from LinkedIn job details page

    Returns:
        Dictionary with extracted sections (title, company, description, etc.)
    """
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        sections = {}

        # Job title
        title_elem = soup.find('h1', class_=lambda x: x and 'job-title' in x)
        if not title_elem:
            title_elem = soup.find('h2', class_=lambda x: x and 'job-title' in x)
        sections['title'] = title_elem.get_text(strip=True) if title_elem else None

        # Company name
        company_elem = soup.find('a', class_=lambda x: x and 'company-name' in x)
        if not company_elem:
            company_elem = soup.find('span', class_=lambda x: x and 'company-name' in x)
        sections['company'] = company_elem.get_text(strip=True) if company_elem else None

        # Location
        location_elem = soup.find('span', class_=lambda x: x and 'location' in x)
        sections['location'] = location_elem.get_text(strip=True) if location_elem else None

        # Job description
        desc_elem = soup.find('div', class_=lambda x: x and 'description' in x)
        if desc_elem:
            # Remove nested unnecessary elements
            for element in desc_elem.find_all(['svg', 'img', 'button']):
                element.decompose()
            sections['description'] = desc_elem.get_text(separator='\n', strip=True)
        else:
            sections['description'] = None

        # Job criteria (employment type, seniority level, etc.)
        criteria_items = soup.find_all('li', class_=lambda x: x and 'criteria' in x)
        criteria = {}
        for item in criteria_items:
            label = item.find('h3', class_=lambda x: x and 'criteria' in x)
            value = item.find('span', class_=lambda x: x and 'criteria' in x)
            if label and value:
                criteria[label.get_text(strip=True)] = value.get_text(strip=True)
        sections['criteria'] = criteria if criteria else None

        logger.info(f"Extracted sections: {list(sections.keys())}")

        return sections

    except Exception as e:
        logger.error(f"Failed to extract job sections: {e}")
        return {}


def build_structured_prompt(sections: dict) -> str:
    """Build a structured prompt from extracted sections

    Args:
        sections: Dictionary with extracted job sections

    Returns:
        Formatted text prompt for LLM
    """
    parts = []

    if sections.get('title'):
        parts.append(f"Job Title: {sections['title']}")

    if sections.get('company'):
        parts.append(f"Company: {sections['company']}")

    if sections.get('location'):
        parts.append(f"Location: {sections['location']}")

    if sections.get('criteria'):
        parts.append("\nJob Criteria:")
        for key, value in sections['criteria'].items():
            parts.append(f"  {key}: {value}")

    if sections.get('description'):
        parts.append(f"\nJob Description:\n{sections['description']}")

    return '\n'.join(parts)
