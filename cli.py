#!/usr/bin/env python3
"""
Command-line interface for AgentJobHunt

Usage:
    python cli.py scrape "Software Engineer" --max-jobs 10 --location "San Francisco"
    python cli.py scrape "Backend Developer" --exp-levels mid-senior --with-profile resume.pdf
    python cli.py analyze resume.pdf
    python cli.py match resume.pdf jobs.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from loguru import logger

from src.config import Config
from src.resume import ResumeAnalyzer
from src.scrapers.linkedin import scrape_linkedin_jobs


def setup_logging(verbose: bool = False):
    """Configure logging"""
    logger.remove()
    level = "DEBUG" if verbose else "INFO"
    logger.add(sys.stderr, level=level, format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>")


def cmd_scrape(args):
    """Scrape LinkedIn jobs"""
    logger.info(f"Scraping jobs: {args.job_title}")

    # Load profile if provided
    profile_dict = None
    if args.with_profile:
        profile_path = Path(args.with_profile)
        if not profile_path.exists():
            logger.error(f"Profile file not found: {profile_path}")
            return 1

        analyzer = ResumeAnalyzer()
        if profile_path.suffix == '.pdf':
            logger.info(f"Analyzing resume: {profile_path}")
            profile = analyzer.analyze_resume(profile_path, save_profile=True)
            profile_dict = profile.model_dump()
            logger.info(f"Profile loaded: {profile.name} - {profile.title}")
        elif profile_path.suffix == '.json':
            logger.info(f"Loading profile: {profile_path}")
            profile = analyzer.load_profile(profile_path)
            profile_dict = profile.model_dump()
            logger.info(f"Profile loaded: {profile.name} - {profile.title}")
        else:
            logger.error("Profile must be .pdf or .json file")
            return 1

    # Parse experience levels
    exp_levels = None
    if args.exp_levels:
        exp_levels = [level.strip() for level in args.exp_levels.split(',')]

    # Scrape jobs
    try:
        jobs = scrape_linkedin_jobs(
            job_title=args.job_title,
            exp_levels=exp_levels,
            posted_in=args.posted_in,
            max_jobs=args.max_jobs,
            location=args.location,
            headless=not args.show_browser,
            candidate_profile=profile_dict,
            enable_form_fill=args.enable_form_fill,
        )

        logger.info(f"✅ Scraped {len(jobs)} jobs")

        # Display results
        if profile_dict:
            # Sort by match score
            jobs.sort(key=lambda j: j.match_score or 0, reverse=True)
            logger.info("\n" + "="*80)
            logger.info("TOP MATCHES")
            logger.info("="*80)

            for i, job in enumerate(jobs[:10], 1):
                score_emoji = "⭐" * int(job.match_score or 0)
                logger.info(f"\n{i}. {job.job_title} at {job.company_name}")
                logger.info(f"   Match: {score_emoji} {job.match_score}/5")
                logger.info(f"   Location: {job.location or 'N/A'}")
                logger.info(f"   Salary: {job.salary or 'Unknown'}")
                logger.info(f"   Reason: {job.match_reason}")
        else:
            logger.info("\n" + "="*80)
            logger.info("SCRAPED JOBS")
            logger.info("="*80)

            for i, job in enumerate(jobs, 1):
                logger.info(f"\n{i}. {job.job_title} at {job.company_name}")
                logger.info(f"   Location: {job.location or 'N/A'}")
                logger.info(f"   Salary: {job.salary or 'Unknown'}")
                logger.info(f"   Type: {job.job_type or 'N/A'}")

        # Save to file if requested
        if args.output:
            output_path = Path(args.output)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump([job.model_dump() for job in jobs], f, indent=2, ensure_ascii=False)
            logger.info(f"\n💾 Saved to: {output_path}")

        return 0

    except Exception as e:
        logger.error(f"❌ Scraping failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def cmd_analyze(args):
    """Analyze resume"""
    resume_path = Path(args.resume)

    if not resume_path.exists():
        logger.error(f"Resume not found: {resume_path}")
        return 1

    logger.info(f"Analyzing resume: {resume_path}")

    analyzer = ResumeAnalyzer()
    profile = analyzer.analyze_resume(resume_path, save_profile=True)

    # Display summary
    summary = analyzer.get_profile_summary(profile)
    logger.info("\n" + "="*80)
    logger.info("RESUME ANALYSIS")
    logger.info("="*80)
    print(summary)

    # Show profile location
    profile_file = Config.PROFILE_DIR / f"{profile.name.replace(' ', '_')}.json"
    logger.info(f"\n💾 Profile saved: {profile_file}")

    return 0


def cmd_match(args):
    """Match jobs to resume"""
    resume_path = Path(args.resume)
    jobs_path = Path(args.jobs)

    if not resume_path.exists():
        logger.error(f"Resume not found: {resume_path}")
        return 1

    if not jobs_path.exists():
        logger.error(f"Jobs file not found: {jobs_path}")
        return 1

    # Load profile
    logger.info(f"Loading resume: {resume_path}")
    analyzer = ResumeAnalyzer()

    if resume_path.suffix == '.pdf':
        profile = analyzer.analyze_resume(resume_path)
    else:
        profile = analyzer.load_profile(resume_path)

    # Load jobs
    logger.info(f"Loading jobs: {jobs_path}")
    with open(jobs_path, 'r', encoding='utf-8') as f:
        jobs_data = json.load(f)

    # Note: Matching is done during scraping via LLM
    # This command just displays jobs sorted by existing match scores

    jobs_with_scores = [j for j in jobs_data if j.get('match_score')]
    jobs_without_scores = [j for j in jobs_data if not j.get('match_score')]

    if not jobs_with_scores:
        logger.warning("No match scores found in jobs file. Scrape jobs with --with-profile to get match scores.")
        return 1

    # Sort by match score
    jobs_with_scores.sort(key=lambda j: j['match_score'], reverse=True)

    logger.info("\n" + "="*80)
    logger.info(f"MATCHING RESULTS: {len(jobs_with_scores)} jobs")
    logger.info("="*80)

    for i, job in enumerate(jobs_with_scores[:20], 1):
        score = job['match_score']
        score_emoji = "⭐" * int(score)

        logger.info(f"\n{i}. {job['job_title']} at {job['company_name']}")
        logger.info(f"   Match: {score_emoji} {score}/5")
        logger.info(f"   Location: {job.get('location', 'N/A')}")
        logger.info(f"   Salary: {job.get('salary', 'Unknown')}")
        logger.info(f"   Reason: {job.get('match_reason', 'N/A')}")

    if jobs_without_scores:
        logger.info(f"\nℹ️  {len(jobs_without_scores)} jobs without match scores (scraped without profile)")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="AgentJobHunt CLI - AI-powered job hunting assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze resume first
  python cli.py analyze resume.pdf

  # Scrape jobs (basic)
  python cli.py scrape "Software Engineer" --max-jobs 10 --location "Paris, France"

  # Scrape with resume matching
  python cli.py scrape "Backend Developer" --with-profile data/profiles/john_doe.json --max-jobs 20

  # Scrape with all options
  python cli.py scrape "Full Stack Developer" \\
    --with-profile resume.pdf \\
    --location "San Francisco" \\
    --exp-levels entry,mid-senior \\
    --posted-in 24h \\
    --max-jobs 50 \\
    --output jobs.json

  # Enable form auto-fill (requires .env config)
  python cli.py scrape "Data Scientist" --enable-form-fill --show-browser

  # Match existing jobs to resume
  python cli.py match resume.pdf data/jobs/software_engineer_*.json

Note:
  - Auto-screenshot: Controlled via .env (AUTO_SAVE_SCREENSHOTS=true)
  - Screenshots require web server running: python -m src.web.app
        """
    )

    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose logging')

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape LinkedIn jobs')
    scrape_parser.add_argument('job_title', help='Job title to search for')
    scrape_parser.add_argument('--exp-levels', help='Experience levels (comma-separated): internship,entry,mid-senior,director,executive')
    scrape_parser.add_argument('--posted-in', default='week', choices=['24h', 'week', 'month'], help='Posted time filter')
    scrape_parser.add_argument('--max-jobs', type=int, default=10, help='Maximum jobs to scrape (default: 10)')
    scrape_parser.add_argument('--location', help='Location filter (e.g., "San Francisco, CA")')
    scrape_parser.add_argument('--with-profile', help='Resume PDF or profile JSON for matching')
    scrape_parser.add_argument('--show-browser', action='store_true', help='Show browser window (not headless)')
    scrape_parser.add_argument('--enable-form-fill', action='store_true', help='Enable form auto-fill')
    scrape_parser.add_argument('--output', '-o', help='Output JSON file path')
    scrape_parser.set_defaults(func=cmd_scrape)

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze resume')
    analyze_parser.add_argument('resume', help='Resume PDF file path')
    analyze_parser.set_defaults(func=cmd_analyze)

    # Match command
    match_parser = subparsers.add_parser('match', help='Match jobs to resume')
    match_parser.add_argument('resume', help='Resume PDF or profile JSON')
    match_parser.add_argument('jobs', help='Jobs JSON file')
    match_parser.set_defaults(func=cmd_match)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    setup_logging(args.verbose)

    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
