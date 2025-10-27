"""Test script for form filling functionality"""
import asyncio
import json
from pathlib import Path
from loguru import logger

from src.forms import LarkFormFiller
from src.config import Config


async def test_form_filler():
    """Test form filling with saved job data"""

    # Find a saved job JSON file
    jobs_dir = Config.JOBS_DIR
    job_files = list(jobs_dir.glob("*.json"))

    if not job_files:
        logger.error(f"No job files found in {jobs_dir}")
        logger.info("Please run a job search first to generate test data")
        return

    # Use the most recent job file
    job_file = max(job_files, key=lambda f: f.stat().st_mtime)
    logger.info(f"Using job file: {job_file.name}")

    # Load job data
    with open(job_file, 'r', encoding='utf-8') as f:
        jobs_data = json.load(f)

    if not jobs_data:
        logger.error("Job file is empty")
        return

    # Use first job for testing
    test_job = jobs_data[0]
    logger.info(f"Testing with job: {test_job.get('job_title', 'Unknown')}")
    logger.info(f"Company: {test_job.get('company_name', 'Unknown')}")

    # Print job data for debugging
    logger.info("\n=== Job Data ===")
    for key, value in test_job.items():
        if isinstance(value, (list, dict)):
            logger.info(f"{key}: {json.dumps(value, indent=2)}")
        else:
            logger.info(f"{key}: {value}")

    # Load form configuration
    if not Config.FORM_CONFIG_PATH:
        logger.error("FORM_CONFIG_PATH not set in .env")
        return

    config_path = Path(Config.FORM_CONFIG_PATH)
    if not config_path.exists():
        logger.error(f"Form config not found: {config_path}")
        return

    logger.info(f"\n=== Using form config: {config_path} ===")

    # Create form filler (non-headless to see what happens)
    logger.info("\n=== Creating form filler ===")
    filler = LarkFormFiller.from_config_file(str(config_path))

    # Print form fields configuration
    logger.info("\n=== Form Fields Configuration ===")
    for field in filler.config.fields:
        logger.info(f"Field: {field.name}")
        logger.info(f"  Type: {field.field_type}")
        logger.info(f"  Source: {field.source_field}")
        logger.info(f"  Required: {field.required}")
        logger.info(f"  Transform: {field.transform}")
        if field.options:
            logger.info(f"  Options: {field.options}")

        # Try to extract value
        value = filler.extract_value(test_job, field)
        logger.info(f"  Extracted value: {value}")
        logger.info("")

    try:
        async with filler:
            logger.info("\n=== Starting form filling ===")
            logger.info("Browser window should open now...")
            await asyncio.sleep(2)

            # Fill form but don't submit (for manual inspection)
            logger.info("\n=== Filling form (without submission) ===")
            success = await filler.fill_form(test_job, submit=False)

            if success:
                logger.info("\n✅ Form filling completed!")
                logger.info("Please inspect the form in the browser window.")
                logger.info("Waiting 30 seconds for you to review...")

                # Ask if user wants to test submission
                await asyncio.sleep(5)
                logger.info("\n=== Testing submission ===")

                if Config.AUTO_SUBMIT_FORM:
                    logger.info("AUTO_SUBMIT_FORM is enabled, will submit in 5 seconds...")
                    await asyncio.sleep(5)
                    await filler._submit_form()
                    logger.info("Form submitted! Waiting 5 seconds to see result...")
                    await asyncio.sleep(5)
                else:
                    logger.info("AUTO_SUBMIT_FORM is disabled, skipping submission test")
                    logger.info("Set AUTO_SUBMIT_FORM=true in .env to test submission")
                    logger.info("Keeping browser open for 25 more seconds for inspection...")
                    await asyncio.sleep(25)
            else:
                logger.error("\n❌ Form filling failed!")
                logger.info("Check the logs above for details")
                logger.info("Keeping browser open for 30 seconds for inspection...")
                await asyncio.sleep(30)

    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        logger.info("Waiting 30 seconds before closing...")
        await asyncio.sleep(30)


async def test_field_detection():
    """Test field detection on the form without filling"""

    if not Config.FORM_CONFIG_PATH:
        logger.error("FORM_CONFIG_PATH not set in .env")
        return

    config_path = Path(Config.FORM_CONFIG_PATH)
    if not config_path.exists():
        logger.error(f"Form config not found: {config_path}")
        return

    logger.info(f"=== Testing field detection ===")
    logger.info(f"Config: {config_path}")

    filler = LarkFormFiller.from_config_file(str(config_path))

    try:
        async with filler:
            logger.info("\nNavigating to form...")
            await filler.page.goto(filler.config.url)
            await filler.page.wait_for_timeout(3000)

            logger.info("\n=== Detecting fields on page ===")

            # Get all span elements with text (potential field names)
            all_spans = await filler.page.query_selector_all('span')
            logger.info(f"\nFound {len(all_spans)} span elements on page")

            span_texts = []
            for span in all_spans[:50]:  # Limit to first 50
                text = await span.text_content()
                if text and text.strip():
                    span_texts.append(f"'{text}'")

            logger.info("\nFirst 50 span texts found:")
            for text in span_texts:
                logger.info(f"  {text}")

            logger.info("\n=== Testing each configured field ===")
            for field in filler.config.fields:
                logger.info(f"\nTesting field: '{field.name}'")

                # Try different XPath strategies
                strategies = [
                    f'//span[normalize-space(text())="{field.name}"]',
                    f'//span[contains(text(), "{field.name}")]',
                    f'//span[text()="{field.name}"]',
                    f'//span[text()=" {field.name} "]',
                ]

                for i, xpath in enumerate(strategies, 1):
                    logger.info(f"  Strategy {i}: {xpath}")
                    element = await filler.page.query_selector(xpath)
                    if element:
                        logger.info(f"    ✅ FOUND!")
                        text = await element.text_content()
                        logger.info(f"    Actual text: '{text}'")

                        # Try to find the parent card
                        card = await element.evaluate('''
                            (el) => {
                                let parent = el;
                                while (parent && !parent.className.includes('base-form-container_card_item')) {
                                    parent = parent.parentElement;
                                }
                                return parent ? parent.className : null;
                            }
                        ''')
                        logger.info(f"    Parent card found: {card}")
                        break
                    else:
                        logger.info(f"    ❌ Not found")

            logger.info("\n\nKeeping browser open for 60 seconds for inspection...")
            await asyncio.sleep(60)

    except Exception as e:
        logger.error(f"Detection test failed: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main test function"""
    import sys

    logger.info("=== Form Filler Test Script ===\n")

    # Check configuration
    logger.info("Configuration:")
    logger.info(f"  ENABLE_FORM_FILL: {Config.ENABLE_FORM_FILL}")
    logger.info(f"  FORM_CONFIG_PATH: {Config.FORM_CONFIG_PATH}")
    logger.info(f"  AUTO_SUBMIT_FORM: {Config.AUTO_SUBMIT_FORM}")
    logger.info(f"  JOBS_DIR: {Config.JOBS_DIR}")
    logger.info("")

    if len(sys.argv) > 1 and sys.argv[1] == "detect":
        logger.info("Running field detection test...\n")
        asyncio.run(test_field_detection())
    else:
        logger.info("Running full form filling test...\n")
        logger.info("Tip: Run 'python test_form_filler.py detect' to only test field detection\n")
        asyncio.run(test_form_filler())


if __name__ == "__main__":
    main()
