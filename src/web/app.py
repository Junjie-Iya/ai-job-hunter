"""Flask web application"""
import asyncio
import json
import queue
import threading
import io
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory, Response, stream_with_context, send_file
from werkzeug.utils import secure_filename
from loguru import logger

from src.config import Config
from src.resume import ResumeAnalyzer
from src.scrapers import LinkedInScraper
from src.utils import sanitize_filename


def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['UPLOAD_FOLDER'] = Config.RESUME_DIR

    # Initialize components
    resume_analyzer = ResumeAnalyzer()

    @app.route('/')
    def index():
        """Main dashboard page"""
        return render_template('index.html')

    @app.route('/api/upload-resume', methods=['POST'])
    def upload_resume():
        """Upload and analyze resume"""
        try:
            # Check if file is present
            if 'resume' not in request.files:
                return jsonify({'error': 'No file provided'}), 400

            file = request.files['resume']

            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400

            # Validate file type
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400

            # Save file
            filename = secure_filename(file.filename)
            filename = sanitize_filename(filename)
            filepath = Config.RESUME_DIR / filename
            file.save(filepath)

            logger.info(f"Resume uploaded: {filename}")

            # Analyze resume
            profile = resume_analyzer.analyze_resume(filepath, save_profile=True)

            # Return profile summary
            return jsonify({
                'success': True,
                'profile': profile.model_dump(),
                'summary': resume_analyzer.get_profile_summary(profile),
            })

        except Exception as e:
            logger.error(f"Resume upload failed: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/profiles', methods=['GET'])
    def get_profiles():
        """Get list of all analyzed profiles"""
        try:
            profiles = []
            for profile_file in Config.PROFILE_DIR.glob('*.json'):
                try:
                    profile = resume_analyzer.load_profile(profile_file)
                    profiles.append({
                        'filename': profile_file.name,
                        'name': profile.name,
                        'title': profile.title,
                        'analyzed_at': profile.analyzed_at,
                    })
                except Exception as e:
                    logger.warning(f"Failed to load profile {profile_file}: {e}")

            # Sort by analyzed_at (most recent first)
            profiles.sort(key=lambda p: p.get('analyzed_at', ''), reverse=True)

            return jsonify({'profiles': profiles})

        except Exception as e:
            logger.error(f"Failed to get profiles: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/profile/<filename>', methods=['GET'])
    def get_profile(filename):
        """Get specific profile by filename"""
        try:
            profile_path = Config.PROFILE_DIR / filename
            if not profile_path.exists():
                return jsonify({'error': 'Profile not found'}), 404

            profile = resume_analyzer.load_profile(profile_path)
            return jsonify({
                'profile': profile.model_dump(),
                'summary': resume_analyzer.get_profile_summary(profile),
            })

        except Exception as e:
            logger.error(f"Failed to get profile: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/search-jobs', methods=['POST'])
    def search_jobs():
        """Search and scrape jobs from LinkedIn"""
        try:
            data = request.json

            # Extract parameters
            job_title = data.get('job_title')
            exp_levels = data.get('exp_levels', [])  # Changed to list
            posted_in = data.get('posted_in', 'week')
            max_jobs = int(data.get('max_jobs', 10))
            location = data.get('location')
            profile_filename = data.get('profile_filename')

            if not job_title:
                return jsonify({'error': 'Job title is required'}), 400

            logger.info(f"Starting job search: {job_title}, exp_levels: {exp_levels}")

            # Load profile for matching (if provided)
            profile = None
            profile_dict = None
            if profile_filename:
                profile_path = Config.PROFILE_DIR / profile_filename
                if profile_path.exists():
                    profile = resume_analyzer.load_profile(profile_path)
                    # Convert to dict for scraper
                    profile_dict = profile.model_dump()

            # Initialize form filler if enabled
            form_filler = None
            if Config.ENABLE_FORM_FILL and Config.FORM_CONFIG_PATH:
                from src.forms import LarkFormFiller
                from pathlib import Path

                config_path = Path(Config.FORM_CONFIG_PATH)
                if config_path.exists():
                    logger.info(f"Form filling enabled: {config_path}")
                else:
                    logger.warning(f"Form config not found: {config_path}")

            # Run async scraping in sync context (with optional matching)
            async def scrape():
                # Create form filler instance if enabled
                filler = None
                if Config.ENABLE_FORM_FILL and Config.FORM_CONFIG_PATH:
                    from src.forms import LarkFormFiller
                    from pathlib import Path

                    config_path = Path(Config.FORM_CONFIG_PATH)
                    if config_path.exists():
                        filler = LarkFormFiller.from_config_file(str(config_path))
                        # Reuse the same browser as scraper by passing page
                        # Note: We'll need to pass the page after scraper starts

                async with LinkedInScraper(headless=Config.LINKEDIN_HEADLESS) as scraper:
                    # Set up form filler to use scraper's page if enabled
                    if filler:
                        filler.page = scraper.page

                    return await scraper.scrape_jobs(
                        job_title=job_title,
                        exp_levels=exp_levels,
                        posted_in=posted_in,
                        max_jobs=max_jobs,
                        location=location,
                        save_results=True,
                        candidate_profile=profile_dict,
                        form_filler=filler,  # Pass form filler
                    )

            jobs = asyncio.run(scrape())

            # Sort by match score if profile was provided
            if profile_dict:
                jobs.sort(key=lambda j: j.match_score or 0, reverse=True)
                logger.info(f"Jobs sorted by match score. Best match: {jobs[0].match_score}/5" if jobs else "No jobs found")

            # Return results
            return jsonify({
                'success': True,
                'jobs': [job.model_dump() for job in jobs],
                'count': len(jobs),
            })

        except Exception as e:
            logger.error(f"Job search failed: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/search-jobs-stream', methods=['POST'])
    def search_jobs_stream():
        """Search and scrape jobs from LinkedIn with streaming updates"""
        try:
            data = request.json

            # Extract parameters
            job_title = data.get('job_title')
            exp_levels = data.get('exp_levels', [])
            posted_in = data.get('posted_in', 'week')
            max_jobs = int(data.get('max_jobs', 10))
            location = data.get('location')
            profile_filename = data.get('profile_filename')

            if not job_title:
                return jsonify({'error': 'Job title is required'}), 400

            logger.info(f"Starting streaming job search: {job_title}, exp_levels: {exp_levels}")

            # Load profile for matching (if provided)
            profile_dict = None
            if profile_filename:
                profile_path = Config.PROFILE_DIR / profile_filename
                if profile_path.exists():
                    profile = resume_analyzer.load_profile(profile_path)
                    profile_dict = profile.model_dump()

            # Create a queue for communication between scraper and generator
            job_queue = queue.Queue()

            def scrape_in_thread():
                """Run scraping in background thread"""
                async def scrape_with_callback():
                    # Create callback to queue jobs as they're processed
                    def job_callback(job):
                        job_queue.put(('job', job))

                    # Create form filler instance if enabled
                    filler = None
                    if Config.ENABLE_FORM_FILL and Config.FORM_CONFIG_PATH:
                        from src.forms import LarkFormFiller
                        from pathlib import Path

                        config_path = Path(Config.FORM_CONFIG_PATH)
                        if config_path.exists():
                            filler = LarkFormFiller.from_config_file(str(config_path))

                    async with LinkedInScraper(headless=Config.LINKEDIN_HEADLESS) as scraper:
                        # Set up form filler to use scraper's page if enabled
                        if filler:
                            filler.page = scraper.page

                        jobs = await scraper.scrape_jobs(
                            job_title=job_title,
                            exp_levels=exp_levels,
                            posted_in=posted_in,
                            max_jobs=max_jobs,
                            location=location,
                            save_results=True,
                            candidate_profile=profile_dict,
                            form_filler=filler,
                            job_callback=job_callback,  # Pass callback
                        )

                    # Signal completion
                    job_queue.put(('complete', len(jobs)))

                try:
                    asyncio.run(scrape_with_callback())
                except Exception as e:
                    logger.error(f"Streaming job search failed: {e}")
                    job_queue.put(('error', str(e)))

            # Start scraping in background thread
            thread = threading.Thread(target=scrape_in_thread, daemon=True)
            thread.start()

            def generate():
                """Generator for SSE stream"""
                try:
                    while True:
                        # Get next item from queue (with timeout)
                        try:
                            msg_type, data = job_queue.get(timeout=60)

                            if msg_type == 'job':
                                # Send job as SSE event
                                event_data = json.dumps({
                                    'type': 'job',
                                    'data': data.model_dump()
                                })
                                yield f"data: {event_data}\n\n"

                            elif msg_type == 'complete':
                                # Send completion event
                                yield f"data: {json.dumps({'type': 'complete', 'count': data})}\n\n"
                                break

                            elif msg_type == 'error':
                                # Send error event
                                yield f"data: {json.dumps({'type': 'error', 'message': data})}\n\n"
                                break

                        except queue.Empty:
                            # Send keepalive
                            yield f": keepalive\n\n"
                            continue

                except GeneratorExit:
                    logger.info("Client disconnected from stream")

            return Response(stream_with_context(generate()), mimetype='text/event-stream')

        except Exception as e:
            logger.error(f"Failed to start streaming search: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/job-card-view')
    def job_card_view():
        """Render job card for screenshot (temporary storage in session/query)"""
        try:
            # Get job data from query parameters (base64 encoded JSON)
            import base64
            job_json = request.args.get('data')
            language = request.args.get('lang', 'en')
            show_match = request.args.get('match', '1') == '1'

            if not job_json:
                return "No job data provided", 400

            # Decode job data
            job_data = json.loads(base64.b64decode(job_json).decode('utf-8'))

            # Get language-specific content
            responsibilities = job_data.get(f'job_responsibilities_{language}' if language == 'zh' else 'job_responsibilities') or job_data.get('job_responsibilities')
            qualifications = job_data.get(f'job_qualifications_{language}' if language == 'zh' else 'job_qualifications') or job_data.get('job_qualifications')
            match_reason = job_data.get(f'match_reason_{language}' if language == 'zh' else 'match_reason') or job_data.get('match_reason')
            recommendation_reason = job_data.get(f'recommendation_reason_{language}' if language == 'zh' else 'recommendation_reason') or job_data.get('recommendation_reason')

            return render_template('job_card_screenshot.html',
                                 job=job_data,
                                 language=language,
                                 show_match_score=show_match,
                                 responsibilities=responsibilities,
                                 qualifications=qualifications,
                                 match_reason=match_reason,
                                 recommendation_reason=recommendation_reason)
        except Exception as e:
            logger.error(f"Failed to render job card: {e}")
            return str(e), 500

    @app.route('/api/screenshot-job-card', methods=['POST'])
    def screenshot_job_card():
        """Generate job card screenshot using Playwright"""
        try:
            data = request.json
            job_data = data.get('job')
            language = data.get('language', 'en')
            show_match = data.get('show_match_score', True)

            if not job_data:
                return jsonify({'error': 'Job data is required'}), 400

            # Encode job data for URL
            import base64
            job_json = base64.b64encode(json.dumps(job_data).encode('utf-8')).decode('utf-8')

            # Build URL for the job card view
            from urllib.parse import urlencode
            params = urlencode({
                'data': job_json,
                'lang': language,
                'match': '1' if show_match else '0'
            })
            card_url = f"http://localhost:{Config.WEB_PORT}/api/job-card-view?{params}"

            logger.info(f"Taking screenshot of: {card_url}")

            # Take screenshot using Playwright
            async def take_screenshot():
                from playwright.async_api import async_playwright

                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=True)
                    # Set viewport to exact dimensions
                    page = await browser.new_page(viewport={'width': 1000, 'height': 2000})

                    # Navigate to job card view
                    await page.goto(card_url, wait_until='networkidle')
                    await page.wait_for_timeout(1000)  # Wait for rendering

                    # Find the screenshot container element
                    container = await page.query_selector('.screenshot-container')
                    if not container:
                        raise Exception("Screenshot container not found")

                    # Take screenshot of the container (fixed 1000x2000)
                    screenshot_bytes = await container.screenshot(type='jpeg', quality=95)

                    await browser.close()
                    return screenshot_bytes

            # Run async screenshot
            screenshot = asyncio.run(take_screenshot())

            # Save to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = Path('data') / f'job_cards_{timestamp}'
            output_dir.mkdir(parents=True, exist_ok=True)

            # Generate filename
            company = job_data.get('company_name', 'company')
            title = job_data.get('job_title', 'job')
            sanitize = lambda s: ''.join(c if c.isalnum() else '_' for c in s).lower()
            filename = f"{sanitize(company)}_{sanitize(title)}.jpg"
            filepath = output_dir / filename

            # Save screenshot
            filepath.write_bytes(screenshot)
            logger.info(f"Screenshot saved to: {filepath}")

            # Return the file
            return send_file(
                io.BytesIO(screenshot),
                mimetype='image/jpeg',
                as_attachment=True,
                download_name=filename
            )

        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': str(e)}), 500

    @app.route('/api/jobs', methods=['GET'])
    def get_jobs():
        """Get list of all scraped job files"""
        try:
            job_files = []
            for job_file in Config.JOBS_DIR.glob('*.json'):
                job_files.append({
                    'filename': job_file.name,
                    'modified_at': job_file.stat().st_mtime,
                })

            # Sort by modification time (most recent first)
            job_files.sort(key=lambda f: f['modified_at'], reverse=True)

            return jsonify({'job_files': job_files})

        except Exception as e:
            logger.error(f"Failed to get jobs: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/health', methods=['GET'])
    def health():
        """Health check endpoint"""
        return jsonify({'status': 'healthy'})

    return app


def run_app():
    """Run the Flask application"""
    app = create_app()
    logger.info(f"Starting web server on {Config.WEB_HOST}:{Config.WEB_PORT}")
    app.run(
        host=Config.WEB_HOST,
        port=Config.WEB_PORT,
        debug=Config.DEBUG,
    )


if __name__ == '__main__':
    run_app()
