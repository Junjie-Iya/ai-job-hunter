"""LinkedIn job scraper with browser automation"""
import asyncio
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout
from loguru import logger

from src.config import Config
from src.llm import get_llm_provider
from src.utils import save_json, generate_timestamp
from src.utils.screenshot import take_job_card_screenshot_async
from .models import JobPosting
from .bbox_utils import BBoxVisualizer
from .html_cleaner import clean_linkedin_job_html


class LinkedInScraper:
    """Scrape job postings from LinkedIn with authentication and bbox visualization"""

    BASE_URL = "https://www.linkedin.com"
    JOBS_SEARCH_URL = f"{BASE_URL}/jobs/search"

    # Experience level mapping (based on LinkedIn's actual filters)
    EXP_LEVELS = {
        "internship": "1",
        "entry": "2",
        "associate": "3",
        "mid-senior": "4",  # LinkedIn combines mid and senior into one level
        "director": "5",
        "executive": "6",
    }

    # Time posted filter mapping
    TIME_POSTED = {
        "24h": "r86400",
        "week": "r604800",
        "month": "r2592000",
    }

    def __init__(self, headless: bool = False, slow_mo: int = 100):
        """Initialize LinkedIn scraper

        Args:
            headless: Run browser in headless mode
            slow_mo: Slow down operations by milliseconds (for visualization)
        """
        self.headless = headless
        self.slow_mo = slow_mo
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.bbox = BBoxVisualizer()

        # Initialize LLM for job description analysis
        self.llm = get_llm_provider(
            provider=Config.LLM_PROVIDER,
            api_key=Config.LLM_API_KEY,
            base_url=Config.LLM_BASE_URL,
            model=Config.LLM_MODEL,
        )

    async def __aenter__(self):
        """Async context manager entry"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()

    async def start(self):
        """Start browser instance"""
        logger.info("Starting browser...")
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
        )
        self.page = await self.browser.new_page()

        # Set viewport
        await self.page.set_viewport_size({"width": 1920, "height": 1080})

        logger.info("Browser started")

    async def close(self):
        """Close browser instance"""
        if self.browser:
            await self.browser.close()
            logger.info("Browser closed")

    async def authenticate(self, cookie_file: Optional[str] = None, cookie_li_at: Optional[str] = None):
        """Authenticate with LinkedIn using cookie file or single cookie

        Args:
            cookie_file: Path to cookie.json file exported from browser
            cookie_li_at: Single li_at cookie value (fallback method)
        """
        logger.info("Authenticating with LinkedIn...")

        # Method 1: Load cookies from JSON file (preferred)
        cookie_json_path = cookie_file or Config.LINKEDIN_COOKIE_FILE
        if cookie_json_path and Path(cookie_json_path).exists():
            logger.info(f"Loading cookies from file: {cookie_json_path}")
            await self._load_cookies_from_file(cookie_json_path)

        # Method 2: Use single li_at cookie (fallback)
        elif cookie_li_at or Config.LINKEDIN_COOKIE:
            cookie = cookie_li_at or Config.LINKEDIN_COOKIE
            logger.info("Using single li_at cookie")
            await self.page.context.add_cookies([
                {
                    "name": "li_at",
                    "value": cookie,
                    "domain": ".linkedin.com",
                    "path": "/",
                }
            ])
        else:
            raise ValueError("No LinkedIn authentication provided. Please set LINKEDIN_COOKIE_FILE or LINKEDIN_COOKIE")

        # Navigate to LinkedIn to verify authentication
        await self.page.goto(self.BASE_URL)
        await self.page.wait_for_timeout(2000)

        # Check if logged in
        try:
            # Look for profile icon or other logged-in indicators
            await self.page.wait_for_selector('img[alt*="Photo"]', timeout=5000)
            logger.info("Successfully authenticated")
        except PlaywrightTimeout:
            logger.warning("Authentication may have failed, continuing anyway...")

    async def _load_cookies_from_file(self, cookie_file_path: str):
        """Load cookies from JSON file exported by browser extension

        Args:
            cookie_file_path: Path to cookie.json file

        Supports formats from:
        - Cookie Editor (Chrome/Firefox extension)
        - EditThisCookie
        - Standard Playwright cookie format
        """
        import json

        try:
            with open(cookie_file_path, 'r', encoding='utf-8') as f:
                cookies_data = json.load(f)

            # Handle different cookie formats
            if isinstance(cookies_data, list):
                # Already in list format (most extensions)
                cookies = cookies_data
            elif isinstance(cookies_data, dict) and 'cookies' in cookies_data:
                # Wrapped in a cookies key
                cookies = cookies_data['cookies']
            else:
                raise ValueError("Unsupported cookie file format")

            # Convert to Playwright format and filter for linkedin.com
            playwright_cookies = []
            for cookie in cookies:
                # Filter: only keep LinkedIn cookies
                domain = cookie.get('domain', '')
                if 'linkedin.com' not in domain:
                    continue

                # Convert to Playwright format
                pw_cookie = {
                    "name": cookie.get('name'),
                    "value": cookie.get('value'),
                    "domain": cookie.get('domain', '.linkedin.com'),
                    "path": cookie.get('path', '/'),
                }

                # Optional fields
                if 'expires' in cookie and cookie['expires'] != -1:
                    pw_cookie['expires'] = cookie['expires']
                if 'httpOnly' in cookie:
                    pw_cookie['httpOnly'] = cookie['httpOnly']
                if 'secure' in cookie:
                    pw_cookie['secure'] = cookie['secure']
                if 'sameSite' in cookie:
                    pw_cookie['sameSite'] = cookie['sameSite']

                playwright_cookies.append(pw_cookie)

            if not playwright_cookies:
                raise ValueError("No LinkedIn cookies found in the file")

            # Add all cookies to the browser context
            await self.page.context.add_cookies(playwright_cookies)
            logger.info(f"Loaded {len(playwright_cookies)} LinkedIn cookies from file")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON format in cookie file: {e}")
            raise ValueError(f"Cookie file is not valid JSON: {e}")
        except Exception as e:
            logger.error(f"Failed to load cookies from file: {e}")
            raise

    async def search_jobs(
        self,
        job_title: str,
        exp_levels: Optional[List[str]] = None,
        posted_in: Optional[str] = None,
        location: Optional[str] = None,
    ) -> str:
        """Navigate to job search page with filters

        Args:
            job_title: Job title keyword
            exp_levels: List of experience levels (internship, entry, mid, senior, etc.)
            posted_in: Time posted filter (24h, week, month)
            location: Location filter

        Returns:
            Final search URL
        """
        logger.info(f"Searching jobs: title='{job_title}', exp_levels={exp_levels}, posted={posted_in}")

        # Build search URL
        params = {"keywords": job_title}

        if location:
            params["location"] = location

        # Add experience level filter (support multiple levels)
        if exp_levels and len(exp_levels) > 0:
            # Convert experience level names to LinkedIn IDs and join with comma
            level_ids = []
            for level in exp_levels:
                if level and level.lower() in self.EXP_LEVELS:
                    level_ids.append(self.EXP_LEVELS[level.lower()])

            if level_ids:
                # LinkedIn supports comma-separated experience level IDs
                params["f_E"] = ",".join(level_ids)

        # Add time posted filter
        if posted_in and posted_in.lower() in self.TIME_POSTED:
            params["f_TPR"] = self.TIME_POSTED[posted_in.lower()]

        # Build URL
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        search_url = f"{self.JOBS_SEARCH_URL}?{query_string}"

        # Navigate to search page
        await self.page.goto(search_url)
        await self.page.wait_for_timeout(3000)

        logger.info(f"Navigated to search page: {search_url}")
        return search_url

    async def get_job_cards(self) -> List:
        """Get all job card elements on current page

        Returns:
            List of job card element handles
        """
        # Wait for job listings to load
        # Use more robust selector: wait for any job card with data-occludable-job-id
        try:
            await self.page.wait_for_selector('li[data-occludable-job-id]', timeout=10000)
        except PlaywrightTimeout:
            await self.page.screenshot(path="debug_job_listings.png")
            logger.warning("Job listings not found")
            return []

        # Get all job cards using data attribute selector (more stable than dynamic class names)
        job_cards = await self.page.query_selector_all(
            'li.scaffold-layout__list-item[data-occludable-job-id]'
        )

        logger.info(f"Found {len(job_cards)} job cards on page")
        return job_cards

    async def extract_job_details(self, job_card_index: int) -> Optional[Dict]:
        """Click job card and extract detailed information

        Args:
            job_card_index: Index of job card to click (0-based)

        Returns:
            Raw job details dictionary or None if extraction fails
        """
        try:
            # Get job cards
            job_cards = await self.get_job_cards()
            if job_card_index >= len(job_cards):
                logger.warning(f"Job card index {job_card_index} out of range")
                return None

            job_card = job_cards[job_card_index]

            # Highlight and click job card
            await self.bbox.add_bbox(
                self.page,
                job_card,
                f"Job Card {job_card_index + 1}",
                "#00FF00",
                2000
            )
            await self.page.wait_for_timeout(1000)
            await job_card.click()

            # Wait for job details panel to load
            await self.page.wait_for_timeout(2000)

            # Extract details from right panel
            details_html = await self.page.inner_html('.jobs-search__job-details')

            # Extract job ID from URL
            current_url = self.page.url
            job_id = current_url.split('/view/')[-1].split('?')[0] if '/view/' in current_url else None

            # Try to extract real apply URL for external applications
            external_apply_url = await self._extract_external_apply_url()

            logger.info(f"Extracted HTML for job {job_id}")
            if external_apply_url:
                logger.info(f"Found external apply URL: {external_apply_url}")

            return {
                "html_content": details_html,
                "job_id": job_id,
                "apply_url": external_apply_url or current_url,  # Use external URL if found, otherwise fallback
            }

        except Exception as e:
            logger.error(f"Failed to extract job details: {e}")
            return None

    async def _extract_external_apply_url(self) -> Optional[str]:
        """Extract external apply URL by clicking the apply button.

        For Easy Apply jobs, returns None.
        For external apply jobs, clicks button to open new tab, captures URL from new tab, and closes it.

        Returns:
            External apply URL if available, None otherwise
        """
        try:
            # Find apply button
            apply_btn = await self.page.query_selector('button.jobs-apply-button')
            if not apply_btn:
                logger.debug("No apply button found")
                return None

            # Check aria-label to determine type
            aria_label = await apply_btn.get_attribute('aria-label') or ''
            logger.debug(f"Apply button aria-label: {aria_label}")

            # If Easy Apply, don't click
            if 'easy apply' in aria_label.lower():
                logger.debug("Easy Apply detected, skipping URL extraction")
                return None

            # If external apply, click and capture URL from new tab
            if 'on company website' in aria_label.lower() or 'apply to' in aria_label.lower():
                logger.info("External apply detected, clicking to get URL from new tab...")

                try:
                    # Listen for new page (tab) opening
                    async with self.page.context.expect_page(timeout=10000) as new_page_info:
                        await apply_btn.click()

                    # Get the new page
                    new_page = await new_page_info.value

                    # Wait a bit for the page to start loading
                    await new_page.wait_for_load_state('domcontentloaded', timeout=8000)

                    # Get the external URL
                    external_url = new_page.url
                    logger.info(f"Captured external apply URL from new tab: {external_url}")

                    # Close the new tab
                    await new_page.close()
                    logger.debug("Closed external apply tab")

                    # Wait a moment to ensure LinkedIn tab is still active
                    await self.page.wait_for_timeout(500)

                    return external_url

                except Exception as tab_error:
                    logger.warning(f"Failed to capture URL from new tab: {tab_error}")
                    # Try to close any new tabs that might have opened
                    try:
                        context_pages = self.page.context.pages
                        if len(context_pages) > 1:
                            # Close all pages except the original LinkedIn page
                            for p in context_pages:
                                if p != self.page:
                                    await p.close()
                                    logger.debug("Closed stray tab")
                    except Exception as cleanup_error:
                        logger.debug(f"Error during tab cleanup: {cleanup_error}")
                    return None

            logger.debug("Apply button found but type not recognized")
            return None

        except Exception as e:
            logger.warning(f"Failed to extract external apply URL: {e}")
            return None

    async def analyze_job_with_llm(
        self,
        raw_details: Dict,
        candidate_profile: Optional[Dict] = None
    ) -> Optional[JobPosting]:
        """Use LLM to extract structured information from job HTML and optionally match with candidate

        Args:
            raw_details: Raw job details with HTML content
            candidate_profile: Optional candidate profile dict for matching

        Returns:
            Structured JobPosting or None if analysis fails
        """
        html_content = raw_details.get("html_content", "")

        # Clean HTML to reduce token usage
        cleaned_text = clean_linkedin_job_html(html_content)

        # If we have a Playwright-captured apply URL, inject it into the cleaned text
        # This takes precedence over anything the HTML cleaner found
        playwright_apply_url = raw_details.get("apply_url")
        if playwright_apply_url and playwright_apply_url != raw_details.get("job_id", ""):
            # Check if it's a LinkedIn URL (Easy Apply) or external URL
            if "linkedin.com" not in playwright_apply_url:
                # External URL captured by clicking the button
                cleaned_text = f"Apply URL (External): {playwright_apply_url}\n\n{cleaned_text}"
                logger.debug(f"Injected Playwright-captured external URL into cleaned text: {playwright_apply_url}")

        # Build JSON schema based on whether we have a candidate profile
        if candidate_profile:
            json_schema = """{
  "company_name": "company name",
  "company_logo_url": "logo URL or null",
  "job_title": "job title",
  "job_type": "On-site or Hybrid or Remote or null",
  "location": "location or null",
  "contract_type": "CDI or CDD or Intern or Contract or null",
  "salary": "salary information (e.g., '$100k-$150k', '€60k/year') or 'unknown' if not mentioned",
  "technical_skills": ["skill1", "skill2"],
  "language_skills": [{"language": "English", "level": "Professional"}],
  "job_responsibilities": "brief 2-3 sentence summary in English",
  "job_responsibilities_zh": "简短的2-3句话总结（中文）",
  "job_qualifications": "brief 2-3 sentence summary in English",
  "job_qualifications_zh": "简短的2-3句话总结（中文）",
  "company_description": "brief 1-2 sentence summary in English or null",
  "company_description_zh": "简短的1-2句话总结（中文）或null",
  "apply_url": "external apply URL if available, or 'Easy Apply' if LinkedIn Easy Apply, or null",
  "match_score": 3.5,
  "match_reason": "Brief explanation of match score in English",
  "match_reason_zh": "简短的匹配分数说明（中文）",
  "recommendation_score": 4.0,
  "recommendation_reason": "• Competitive salary • Good location • Stable industry",
  "recommendation_reason_zh": "• 薪资具有竞争力 • 地理位置佳 • 行业稳定"
}

Match scoring guidelines (based on candidate profile):
- 0.0-1.0: Poor match (major skill gaps, wrong level)
- 1.5-2.5: Below average (some skills match but significant gaps)
- 3.0-3.5: Average match (decent skill overlap, acceptable level)
- 4.0-4.5: Good match (strong skill alignment, right level)
- 5.0: Excellent match (exceptional alignment across all dimensions)

Recommendation scoring guidelines (based on job market factors):
- Evaluate salary competitiveness, location desirability, company size/reputation, industry outlook
- 0.0-1.0: Not recommended (low salary, bad location, declining industry)
- 1.5-2.5: Below average opportunity (some concerns)
- 3.0-3.5: Decent opportunity (acceptable on most factors)
- 4.0-4.5: Good opportunity (strong compensation/location/company)
- 5.0: Excellent opportunity (top-tier in all aspects)
- Use bullet points (•) for recommendation_reason, 2-4 key points"""
        else:
            json_schema = """{
  "company_name": "company name",
  "company_logo_url": "logo URL or null",
  "job_title": "job title",
  "job_type": "On-site or Hybrid or Remote or null",
  "location": "location or null",
  "contract_type": "CDI or CDD or Intern or Contract or null",
  "salary": "salary information (e.g., '$100k-$150k', '€60k/year') or 'unknown' if not mentioned",
  "technical_skills": ["skill1", "skill2"],
  "language_skills": [{"language": "English", "level": "Professional"}],
  "job_responsibilities": "brief 2-3 sentence summary in English",
  "job_responsibilities_zh": "简短的2-3句话总结（中文）",
  "job_qualifications": "brief 2-3 sentence summary in English",
  "job_qualifications_zh": "简短的2-3句话总结（中文）",
  "company_description": "brief 1-2 sentence summary in English or null",
  "company_description_zh": "简短的1-2句话总结（中文）或null",
  "apply_url": "external apply URL if available, or 'Easy Apply' if LinkedIn Easy Apply, or null",
  "recommendation_score": 4.0,
  "recommendation_reason": "• Competitive salary • Good location • Stable industry",
  "recommendation_reason_zh": "• 薪资具有竞争力 • 地理位置佳 • 行业稳定"
}

Recommendation scoring guidelines (based on job market factors):
- Evaluate salary competitiveness, location desirability, company size/reputation, industry outlook
- 0.0-1.0: Not recommended (low salary, bad location, declining industry)
- 1.5-2.5: Below average opportunity (some concerns)
- 3.0-3.5: Decent opportunity (acceptable on most factors)
- 4.0-4.5: Good opportunity (strong compensation/location/company)
- 5.0: Excellent opportunity (top-tier in all aspects)
- Use bullet points (•) for recommendation_reason, 2-4 key points"""

        system_message = f"""You are an expert job posting analyzer. Extract information from the LinkedIn job text and return valid JSON.

Follow this exact JSON schema:
{json_schema}

Important notes:
- For salary: Extract any mentioned compensation, salary range, or pay information
  * Include currency symbols and periods (e.g., "$100k-$150k/year", "€60k", "£50-70k per annum")
  * If no salary mentioned, set to "unknown"
  * Common formats: annual salary, hourly rate, monthly pay, salary range
- For apply_url: Look for "Apply URL (External): <url>" in the text, or "Apply Method: Easy Apply" indicator
  * If external URL found, use that exact URL
  * If only Easy Apply is mentioned, set apply_url to "Easy Apply"
- Be concise. Extract only what's clearly stated."""

        # Build user message
        user_message_parts = ["Extract job information from this LinkedIn job posting:\n"]
        user_message_parts.append(cleaned_text)

        # Add candidate profile if provided
        if candidate_profile:
            user_message_parts.append("\n\n---\nCandidate Profile for Matching:\n")
            if candidate_profile.get('title'):
                user_message_parts.append(f"Title: {candidate_profile['title']}")
            if candidate_profile.get('years_of_experience'):
                user_message_parts.append(f"Experience: {candidate_profile['years_of_experience']} years")
            if candidate_profile.get('technical_skills'):
                skills = ", ".join(candidate_profile['technical_skills'][:15])
                user_message_parts.append(f"Technical Skills: {skills}")
            if candidate_profile.get('languages'):
                langs = ", ".join([f"{l['language']} ({l['proficiency']})" for l in candidate_profile['languages'][:5]])
                user_message_parts.append(f"Languages: {langs}")
            if candidate_profile.get('summary'):
                user_message_parts.append(f"Summary: {candidate_profile['summary']}")

            user_message_parts.append("\nAnalyze how well this job matches the candidate profile and include match_score and match_reason in your response.")

        user_message = "\n".join(user_message_parts)

        try:
            logger.debug(f"user_message: {user_message}")
            response = self.llm.simple_chat(
                user_message=user_message,
                system_message=system_message,
                temperature=0.2,
                json_mode=True,
            )
            logger.debug(f"response: {response}")

            # Parse JSON
            job_data = json.loads(response)

            # Add metadata
            job_data["job_id"] = raw_details.get("job_id")
            job_data["source"] = "linkedin"
            job_data["scraped_at"] = datetime.now().isoformat()

            # Handle apply_url: if LLM returned "Easy Apply" or null, use LinkedIn view URL as fallback
            extracted_apply_url = job_data.get("apply_url")
            if not extracted_apply_url or extracted_apply_url == "Easy Apply":
                job_data["apply_url"] = raw_details.get("apply_url", "")
                logger.info(f"Using LinkedIn view URL as apply_url (Easy Apply)")
            else:
                logger.info(f"Using extracted external apply_url: {extracted_apply_url}")

            # If no candidate profile, set default match values
            if not candidate_profile:
                job_data["match_score"] = 0.0
                job_data["match_reason"] = ""
                job_data["match_reason_zh"] = ""

            job_posting = JobPosting(**job_data)

            if candidate_profile:
                logger.info(f"Successfully analyzed job: {job_posting.job_title} at {job_posting.company_name} - Match: {job_posting.match_score}/5")
            else:
                logger.info(f"Successfully analyzed job: {job_posting.job_title} at {job_posting.company_name}")

            return job_posting

        except json.JSONDecodeError as e:
            # logger.debug(f"LLM Response: {response}")
            logger.error(f"Failed to parse LLM response: {e}")
            return None
        except Exception as e:
            logger.error(f"Job analysis failed: {e}")
            return None

    async def scrape_jobs(
        self,
        job_title: str,
        exp_levels: Optional[List[str]] = None,
        posted_in: Optional[str] = "week",
        max_jobs: int = 10,
        location: Optional[str] = None,
        save_results: bool = True,
        candidate_profile: Optional[Dict] = None,
        form_filler: Optional[Any] = None,
        job_callback: Optional[Any] = None,
    ) -> List[JobPosting]:
        """Main function to scrape jobs from LinkedIn

        Args:
            job_title: Job title keyword to search
            exp_levels: List of experience level filters
            posted_in: Time posted filter
            max_jobs: Maximum number of jobs to scrape
            location: Location filter
            save_results: Whether to save results to JSON
            candidate_profile: Optional candidate profile dict for job matching
            form_filler: Optional FormFiller instance to auto-fill forms
            job_callback: Optional callback function called after each job is processed

        Returns:
            List of job postings (with match scores if profile provided)
        """
        logger.info(f"Starting job scrape: {max_jobs} jobs max")

        # Authenticate
        await self.authenticate()

        # Search jobs
        await self.search_jobs(job_title, exp_levels, posted_in, location)

        # Scrape jobs
        jobs = []
        job_index = 0

        while len(jobs) < max_jobs:
            # Get job cards on current page
            job_cards = await self.get_job_cards()

            if not job_cards:
                logger.warning("No more job cards found")
                break

            # Process each job card
            while job_index < len(job_cards) and len(jobs) < max_jobs:
                logger.info(f"Processing job {job_index + 1}/{len(job_cards)}")

                # Extract raw details
                raw_details = await self.extract_job_details(job_index)

                if raw_details:
                    # Analyze with LLM (and match if profile provided)
                    job_posting = await self.analyze_job_with_llm(raw_details, candidate_profile)

                    if job_posting:
                        jobs.append(job_posting)
                        if candidate_profile:
                            logger.info(f"Scraped job {len(jobs)}/{max_jobs}: {job_posting.job_title} - Match: {job_posting.match_score}/5")
                        else:
                            logger.info(f"Scraped job {len(jobs)}/{max_jobs}: {job_posting.job_title}")

                        # Call callback if provided (for streaming to frontend)
                        if job_callback:
                            try:
                                job_callback(job_posting)
                            except Exception as e:
                                logger.error(f"Job callback failed: {e}")

                        # Auto-fill form if form_filler provided
                        if form_filler:
                            try:
                                await form_filler.fill_form(job_posting.model_dump(), submit=Config.AUTO_SUBMIT_FORM)
                                if Config.AUTO_SUBMIT_FORM:
                                    logger.info(f"Form filled and submitted for job: {job_posting.job_title}")
                                else:
                                    logger.info(f"Form filled for job: {job_posting.job_title}")
                            except Exception as e:
                                logger.error(f"Form filling failed for {job_posting.job_title}: {e}")

                        # Auto-save screenshot if enabled
                        if Config.AUTO_SAVE_SCREENSHOTS:
                            try:
                                # Sanitize function for filenames
                                def sanitize(s):
                                    return ''.join(c if c.isalnum() else '_' for c in s).lower()

                                # Build directory path: data/img_{location}_{job_title}/
                                location_str = sanitize(location) if location else 'unknown_location'
                                job_title_str = sanitize(job_title)
                                dir_name = f"img_{location_str}_{job_title_str}"
                                screenshot_dir = Config.DATA_DIR / dir_name

                                # Build filename: {recommendation_score}_{company_name}_{job_title}.jpg
                                rec_score = job_posting.recommendation_score or 0.0
                                company_str = sanitize(job_posting.company_name)
                                job_str = sanitize(job_posting.job_title)
                                screenshot_filename = f"{rec_score:.1f}_{company_str}_{job_str}.jpg"

                                # Save screenshot using Playwright (async)
                                screenshot_path = screenshot_dir / screenshot_filename
                                await take_job_card_screenshot_async(
                                    job_posting.model_dump(),
                                    language=Config.SCREENSHOT_LANGUAGE,
                                    show_match_score=True,
                                    save_path=str(screenshot_path),
                                    web_port=Config.WEB_PORT
                                )
                            except Exception as e:
                                logger.error(f"Screenshot save failed for {job_posting.job_title}: {e}")

                job_index += 1
                await self.page.wait_for_timeout(1000)

            # Try to go to next page if needed
            if len(jobs) < max_jobs:
                try:
                    # Find "View next page" button (not individual page numbers)
                    next_button = await self.page.query_selector(
                        'button[aria-label="View next page"], '
                        'button.jobs-search-pagination__button--next'
                    )
                    if next_button:
                        # Check if button is not disabled
                        is_disabled = await next_button.get_attribute('disabled')
                        if is_disabled:
                            logger.info("Reached last page")
                            break

                        await next_button.click()
                        await self.page.wait_for_timeout(3000)
                        job_index = 0  # Reset for new page
                        logger.info("Navigated to next page")
                    else:
                        logger.info("No more pages available")
                        break
                except Exception as e:
                    logger.info(f"Could not navigate to next page: {e}")
                    break

        logger.info(f"Scraping completed: {len(jobs)} jobs scraped")

        # Save results
        if save_results and jobs:
            self._save_jobs(jobs, job_title)

        return jobs

    def _save_jobs(self, jobs: List[JobPosting], job_title: str):
        """Save job postings to JSON file

        Args:
            jobs: List of job postings
            job_title: Job title for filename
        """
        timestamp = generate_timestamp()
        filename = f"linkedin_{job_title.replace(' ', '_')}_{timestamp}.json"
        filepath = Config.JOBS_DIR / filename

        jobs_data = [job.model_dump() for job in jobs]
        save_json({"jobs": jobs_data, "count": len(jobs)}, filepath)

        logger.info(f"Saved {len(jobs)} jobs to {filepath}")


# Sync wrapper function for easier usage
def scrape_linkedin_jobs(
    job_title: str,
    exp_levels: Optional[List[str]] = None,
    posted_in: Optional[str] = "week",
    max_jobs: int = 10,
    location: Optional[str] = None,
    headless: bool = False,
    candidate_profile: Optional[Dict] = None,
    enable_form_fill: Optional[bool] = None,
) -> List[JobPosting]:
    """Synchronous wrapper for LinkedIn job scraping

    Args:
        job_title: Job title keyword
        exp_levels: List of experience levels (internship, entry, mid, senior, etc.)
        posted_in: Time filter (24h, week, month)
        max_jobs: Maximum jobs to scrape
        location: Location filter
        headless: Run browser in headless mode
        candidate_profile: Optional candidate profile dict for job matching
        enable_form_fill: Enable form filling (defaults to Config.ENABLE_FORM_FILL)

    Returns:
        List of job postings (with match scores if profile provided)
    """
    async def _scrape():
        # Initialize form filler if enabled
        filler = None
        if (enable_form_fill is True or (enable_form_fill is None and Config.ENABLE_FORM_FILL)) and Config.FORM_CONFIG_PATH:
            from src.forms import LarkFormFiller
            from pathlib import Path

            config_path = Path(Config.FORM_CONFIG_PATH)
            if config_path.exists():
                filler = LarkFormFiller.from_config_file(str(config_path))
                logger.info(f"Form filling enabled: {config_path}")

        async with LinkedInScraper(headless=headless) as scraper:
            # Set up form filler to use scraper's page
            if filler:
                filler.page = scraper.page

            return await scraper.scrape_jobs(
                job_title=job_title,
                exp_levels=exp_levels,
                posted_in=posted_in,
                max_jobs=max_jobs,
                location=location,
                candidate_profile=candidate_profile,
                form_filler=filler,
            )

    return asyncio.run(_scrape())
