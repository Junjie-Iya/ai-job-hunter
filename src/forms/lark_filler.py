"""Lark/Feishu form filler implementation"""
from typing import Dict, Any, Optional
from playwright.async_api import Page, async_playwright, Browser
from loguru import logger

from .base import FormFiller, FormField


class LarkFormFiller(FormFiller):
    """Form filler for Lark/Feishu forms"""

    def __init__(self, config, page: Optional[Page] = None, headless: bool = True):
        """
        Args:
            config: Form configuration
            page: Optional existing Playwright page (for reusing browser)
            headless: Run browser in headless mode (only if page not provided)
        """
        super().__init__(config)
        self.page = page
        self.headless = headless
        self.browser: Optional[Browser] = None
        self._owns_browser = page is None  # Track if we created the browser

    async def __aenter__(self):
        """Async context manager entry"""
        if self._owns_browser:
            await self._start_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._owns_browser:
            await self._close_browser()

    async def _start_browser(self):
        """Start browser if not provided"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=self.headless)
        self.page = await self.browser.new_page()
        logger.info("Browser started for form filling")

    async def _close_browser(self):
        """Close browser if we own it"""
        if self.browser:
            await self.browser.close()
            logger.info("Browser closed")

    async def fill_form(self, data: Dict[str, Any], submit: bool = False) -> bool:
        """Fill the Lark form with provided data

        Args:
            data: Data dictionary (typically JobPosting.model_dump())
            submit: Whether to submit the form after filling

        Returns:
            True if successful, False otherwise
        """
        # Save current URL to return to LinkedIn after filling
        original_url = self.page.url
        logger.debug(f"Saving original URL: {original_url}")

        try:
            # Navigate to form
            logger.info(f"Navigating to form: {self.config.url}")
            await self.page.goto(self.config.url)
            await self.page.wait_for_timeout(2000)

            # Fill each field
            filled_count = 0
            for field in self.config.fields:
                value = self.extract_value(data, field)

                if value is None or value == "":
                    if field.required:
                        logger.warning(f"Required field '{field.name}' is missing")
                    continue

                success = await self.fill_field(field, value)
                if success:
                    filled_count += 1
                    # logger.debug(f"Filled field: {field.name} = {value}")
                else:
                    logger.warning(f"Failed to fill field: {field.name}")

                # Wait after each field
                await self.page.wait_for_timeout(self.config.wait_after_fill)

            logger.info(f"Filled {filled_count}/{len(self.config.fields)} fields")
            logger.debug("submit ?" + str(submit))
            logger.debug("submit selector ?" + str(self.config.submit_selector))

            # Submit if requested
            if submit and self.config.submit_selector:
                await self._submit_form()

            return True

        except Exception as e:
            logger.error(f"Form filling failed: {e}")
            return False

        finally:
            # Always return to LinkedIn page
            # This is critical for scraping workflow to continue
            if original_url and original_url != self.config.url:
                logger.info(f"Returning to LinkedIn: {original_url}")
                try:
                    await self.page.goto(original_url)
                    await self.page.wait_for_timeout(1500)
                    logger.debug("Successfully returned to LinkedIn")
                except Exception as e:
                    logger.error(f"Failed to return to LinkedIn: {e}")
                    # Don't raise - form filling was successful, just log the error

    async def fill_field(self, field: FormField, value: Any) -> bool:
        """Fill a single Lark form field

        Args:
            field: Field configuration
            value: Value to fill

        Returns:
            True if successful, False otherwise
        """
        try:
            if field.field_type == "text":
                return await self._fill_text_field(field, value)
            elif field.field_type == "select":
                return await self._fill_select_field(field, value)
            elif field.field_type == "multi_select":
                return await self._fill_multi_select_field(field, value)
            else:
                logger.warning(f"Unsupported field type: {field.field_type}")
                return False

        except Exception as e:
            logger.error(f"Error filling field '{field.name}': {e}")
            return False

    async def _find_field_card(self, field_name: str, selector: Optional[str] = None):
        """Find field card using multiple strategies

        Lark forms have field names with leading/trailing spaces in HTML.
        Strategy priority is based on reliability and specificity.
        """
        if selector:
            return await self.page.query_selector(selector)

        # Try multiple XPath strategies to find the field
        # Priority order: most specific to most general
        strategies = [
            # Strategy 1: Exact match with spaces (Lark forms have " Field Name " format)
            # This is the most reliable for Lark forms
            f'//span[text()=" {field_name} "]/ancestor::div[contains(@class, "base-form-container_card_item")]',

            # Strategy 2: Contains match (fallback for edge cases)
            f'//span[contains(text(), "{field_name}")]/ancestor::div[contains(@class, "base-form-container_card_item")]',

            # Strategy 3: Search in title wrapper specifically
            f'//div[contains(@class, "base-form-container_title_wrapper")]//span[contains(text(), "{field_name}")]/ancestor::div[contains(@class, "base-form-container_card_item")]',

            # Strategy 4: Exact match without spaces (for other form types)
            f'//span[text()="{field_name}"]/ancestor::div[contains(@class, "base-form-container_card_item")]',
        ]

        for i, xpath in enumerate(strategies, 1):
            field_card = await self.page.query_selector(xpath)
            if field_card:
                # logger.debug(f"Found field '{field_name}' using strategy {i}")
                return field_card

        logger.warning(f"Field '{field_name}' not found with any strategy")
        return None

    async def _fill_text_field(self, field: FormField, value: str) -> bool:
        """Fill a text field in Lark form

        Lark text fields use contenteditable divs with specific structure
        """
        try:
            # Find the field card using multiple strategies
            field_card = await self._find_field_card(field.name, field.selector)

            if not field_card:
                logger.warning(f"Text field not found: {field.name}")
                return False

            # Find the contenteditable div within the field card
            editor = await field_card.query_selector('div[contenteditable="true"]')
            if not editor:
                logger.warning(f"Editor not found for field: {field.name}")
                return False

            # Clear existing content and type new value
            await editor.click()
            await editor.fill("")  # Clear
            await editor.type(str(value))

            return True

        except Exception as e:
            logger.error(f"Error filling text field '{field.name}': {e}")
            return False

    async def _fill_select_field(self, field: FormField, value: str) -> bool:
        """Fill a single-select field in Lark form

        Lark uses radio buttons styled as options
        """
        try:
            # Map value to option if mapping exists
            option_value = field.options.get(value, value) if field.options else value

            # Find the field card using multiple strategies
            field_card = await self._find_field_card(field.name, field.selector)

            if not field_card:
                logger.warning(f"Select field not found: {field.name}")
                return False

            # Find and click the option
            option = await field_card.query_selector(
                f'//div[contains(@class, "base-component-select-list-editor-text") and text()="{option_value}"]'
            )

            if not option:
                logger.warning(f"Option '{option_value}' not found for field: {field.name}")
                return False

            await option.click()
            return True

        except Exception as e:
            logger.error(f"Error filling select field '{field.name}': {e}")
            return False

    async def _fill_multi_select_field(self, field: FormField, values: list) -> bool:
        """Fill a multi-select field in Lark form

        Lark uses checkboxes for multi-select
        """
        try:
            if not isinstance(values, list):
                values = [values]

            # Find the field card using multiple strategies
            field_card = await self._find_field_card(field.name, field.selector)

            if not field_card:
                logger.warning(f"Multi-select field not found: {field.name}")
                return False

            # Click each option
            success_count = 0
            for value in values:
                # Map value to option if mapping exists
                option_value = field.options.get(value, value) if field.options else value

                option = await field_card.query_selector(
                    f'//div[contains(@class, "base-component-select-list-editor-text") and text()="{option_value}"]'
                )

                if option:
                    await option.click()
                    success_count += 1
                    await self.page.wait_for_timeout(500)

            return success_count > 0

        except Exception as e:
            logger.error(f"Error filling multi-select field '{field.name}': {e}")
            return False

    async def _submit_form(self):
        """Submit the form"""
        try:
            logger.info(f"Looking for submit button: {self.config.submit_selector}")
            submit_button = await self.page.query_selector(self.config.submit_selector)

            if not submit_button:
                logger.warning(f"Submit button not found with selector: {self.config.submit_selector}")
                return

            # Check if button is disabled
            is_disabled = await submit_button.get_attribute('disabled')
            if is_disabled:
                logger.warning("Submit button is disabled")
                return

            logger.info("Clicking submit button...")
            await submit_button.click()

            # Wait for submission to process
            await self.page.wait_for_timeout(3000)

            # Check for success message or confirmation (optional)
            # Different forms may have different success indicators
            logger.info("Form submitted successfully")

        except Exception as e:
            logger.error(f"Error submitting form: {e}")
            raise
