"""Job card screenshot utilities using Playwright"""
import asyncio
import base64
import json
from pathlib import Path
from urllib.parse import urlencode
from loguru import logger
from playwright.async_api import async_playwright


async def _take_screenshot_async(job_data, language='en', show_match_score=True, web_port=5555):
    """Take screenshot of job card using Playwright (async)

    Args:
        job_data: Job posting data dict
        language: 'en' or 'zh'
        show_match_score: Show match score badge
        web_port: Web server port

    Returns:
        bytes: Screenshot image data
    """
    # Encode job data for URL
    job_json = base64.b64encode(json.dumps(job_data).encode('utf-8')).decode('utf-8')

    # Build URL for the job card view
    params = urlencode({
        'data': job_json,
        'lang': language,
        'match': '1' if show_match_score else '0'
    })
    card_url = f"http://localhost:{web_port}/api/job-card-view?{params}"

    logger.debug(f"Taking screenshot of: {card_url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Set viewport to exact dimensions
        page = await browser.new_page(viewport={'width': 1000, 'height': 2000})

        # Navigate to job card view
        await page.goto(card_url, wait_until='networkidle', timeout=30000)
        await page.wait_for_timeout(1000)  # Wait for rendering

        # Find the screenshot container element
        container = await page.query_selector('.screenshot-container')
        if not container:
            await browser.close()
            raise Exception("Screenshot container not found")

        # Take screenshot of the container (fixed 1000x2000)
        screenshot_bytes = await container.screenshot(type='jpeg', quality=95)

        await browser.close()
        return screenshot_bytes


async def take_job_card_screenshot_async(job_data, language='en', show_match_score=True,
                                         save_path=None, web_port=5555):
    """Take screenshot of job card asynchronously (for use in async context)

    Args:
        job_data: Job posting data dict
        language: 'en' or 'zh'
        show_match_score: Show match score badge
        save_path: Path to save screenshot (str or Path), if None returns bytes
        web_port: Web server port

    Returns:
        bytes or Path: Screenshot bytes if save_path is None, otherwise Path to saved file
    """
    try:
        # Take screenshot (already async)
        screenshot_bytes = await _take_screenshot_async(
            job_data, language, show_match_score, web_port
        )

        if save_path:
            # Save to file
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            save_path.write_bytes(screenshot_bytes)
            logger.info(f"Screenshot saved to: {save_path}")
            return save_path
        else:
            return screenshot_bytes

    except Exception as e:
        logger.error(f"Failed to take screenshot: {e}")
        raise


def take_job_card_screenshot(job_data, language='en', show_match_score=True,
                             save_path=None, web_port=5555):
    """Take screenshot of job card and optionally save to file (sync version)

    Args:
        job_data: Job posting data dict
        language: 'en' or 'zh'
        show_match_score: Show match score badge
        save_path: Path to save screenshot (str or Path), if None returns bytes
        web_port: Web server port

    Returns:
        bytes or Path: Screenshot bytes if save_path is None, otherwise Path to saved file
    """
    try:
        # Run async screenshot
        screenshot_bytes = asyncio.run(_take_screenshot_async(
            job_data, language, show_match_score, web_port
        ))

        if save_path:
            # Save to file
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            save_path.write_bytes(screenshot_bytes)
            logger.info(f"Screenshot saved to: {save_path}")
            return save_path
        else:
            return screenshot_bytes

    except Exception as e:
        logger.error(f"Failed to take screenshot: {e}")
        raise
