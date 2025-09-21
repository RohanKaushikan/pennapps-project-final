#!/usr/bin/env python3
"""
Manual Travel Advisory Scraping Test Script

This script manually triggers scraping for testing purposes. It imports sources
from data/sources/government_sources.json, runs scrapers for all sources, and
prints detailed results including the number of new alerts added.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / 'app'))

from services.advisory_scraping_service import (
    AdvisoryScrapingService,
    ScrapingSource,
    scrape_travel_advisories
)


def setup_logging(verbose: bool = False) -> logging.Logger:
    """Set up logging configuration."""
    log_level = logging.DEBUG if verbose else logging.INFO
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Set up console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # Set up file handler
    file_handler = logging.FileHandler(
        f'scraping_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger


def load_sources(sources_file: str) -> List[Dict[str, Any]]:
    """
    Load sources from JSON file.
    
    Args:
        sources_file: Path to sources JSON file
        
    Returns:
        List of source dictionaries
        
    Raises:
        FileNotFoundError: If sources file doesn't exist
        json.JSONDecodeError: If JSON is invalid
    """
    sources_path = Path(sources_file)
    
    if not sources_path.exists():
        raise FileNotFoundError(f"Sources file not found: {sources_file}")
    
    try:
        with open(sources_path, 'r') as f:
            sources = json.load(f)
        
        if not isinstance(sources, list):
            raise ValueError("Sources file must contain a JSON array")
        
        return sources
    
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Invalid JSON in sources file: {e}")


def print_banner():
    """Print script banner."""
    print("=" * 80)
    print("🌍 MANUAL TRAVEL ADVISORY SCRAPING TEST")
    print("=" * 80)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()


def print_sources_summary(sources: List[Dict[str, Any]]):
    """Print summary of sources to be scraped."""
    print("📋 Sources to be scraped:")
    print("-" * 80)
    
    government_count = sum(1 for s in sources if s.get('source_type') == 'government')
    generic_count = sum(1 for s in sources if s.get('source_type') == 'generic')
    
    for i, source in enumerate(sources, 1):
        source_type = source.get('source_type', 'generic')
        type_icon = "🏛️" if source_type == 'government' else "🌐"
        
        print(f"{i:2d}. {type_icon} {source['name']}")
        print(f"    URL: {source['url']}")
        print(f"    Country: {source['country_code']}")
        print(f"    Type: {source_type}")
        print()
    
    print(f"📊 Summary: {len(sources)} total sources ({government_count} government, {generic_count} generic)")
    print()


def print_results_summary(results: List[Any]):
    """Print detailed results summary."""
    print("📊 SCRAPING RESULTS SUMMARY")
    print("=" * 80)
    
    # Calculate totals
    total_sources = len(results)
    successful_sources = sum(1 for r in results if r.success)
    failed_sources = total_sources - successful_sources
    
    total_scraped = sum(r.advisories_scraped for r in results)
    total_stored = sum(r.advisories_stored for r in results)
    total_duplicates = sum(r.duplicates_skipped for r in results)
    total_errors = sum(len(r.errors) for r in results)
    
    avg_duration = sum(r.duration_seconds for r in results) / total_sources if total_sources > 0 else 0
    
    # Print overall summary
    print(f"🎯 Overall Results:")
    print(f"  Total sources processed: {total_sources}")
    print(f"  Successful sources: {successful_sources} ✅")
    print(f"  Failed sources: {failed_sources} ❌")
    print(f"  Success rate: {(successful_sources/total_sources*100):.1f}%")
    print()
    
    print(f"📈 Content Statistics:")
    print(f"  Total advisories scraped: {total_scraped}")
    print(f"  New advisories stored: {total_stored}")
    print(f"  Duplicates skipped: {total_duplicates}")
    print(f"  Total errors encountered: {total_errors}")
    print()
    
    print(f"⏱️  Performance:")
    print(f"  Average processing time: {avg_duration:.2f} seconds per source")
    print(f"  Total processing time: {sum(r.duration_seconds for r in results):.2f} seconds")
    print()
    
    # Print individual results
    print("📋 Individual Source Results:")
    print("-" * 80)
    
    for result in results:
        status_icon = "✅" if result.success else "❌"
        print(f"{status_icon} {result.source_name}")
        print(f"    Status: {'Success' if result.success else 'Failed'}")
        print(f"    Advisories scraped: {result.advisories_scraped}")
        print(f"    New advisories stored: {result.advisories_stored}")
        print(f"    Duplicates skipped: {result.duplicates_skipped}")
        print(f"    Processing time: {result.duration_seconds:.2f}s")
        
        if result.errors:
            print(f"    Errors:")
            for error in result.errors:
                print(f"      - {error}")
        
        print()


async def run_scraping_test(sources_file: str, verbose: bool = False) -> int:
    """
    Run the scraping test.
    
    Args:
        sources_file: Path to sources JSON file
        verbose: Enable verbose logging
        
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = setup_logging(verbose)
    
    try:
        print_banner()
        
        # Load sources
        logger.info(f"Loading sources from: {sources_file}")
        sources = load_sources(sources_file)
        logger.info(f"Loaded {len(sources)} sources")
        
        print_sources_summary(sources)
        
        # Confirm before proceeding
        if not verbose:  # Skip confirmation in verbose mode for automation
            response = input("🚀 Proceed with scraping? (y/N): ").strip().lower()
            if response not in ['y', 'yes']:
                print("❌ Scraping cancelled by user")
                return 0
        
        # Run scraping
        logger.info("Starting advisory scraping process")
        print("🚀 Starting scraping process...")
        print()
        
        start_time = datetime.now()
        results = await scrape_travel_advisories(sources)
        end_time = datetime.now()
        
        total_duration = (end_time - start_time).total_seconds()
        
        # Print results
        print_results_summary(results)
        
        # Print final summary
        print("🎉 SCRAPING COMPLETED!")
        print("=" * 80)
        print(f"⏰ Completed at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Total duration: {total_duration:.2f} seconds")
        
        total_stored = sum(r.advisories_stored for r in results)
        total_duplicates = sum(r.duplicates_skipped for r in results)
        successful_sources = sum(1 for r in results if r.success)
        
        print(f"📊 Final Results:")
        print(f"  ✅ Successful sources: {successful_sources}/{len(sources)}")
        print(f"  📝 New alerts added: {total_stored}")
        print(f"  🔄 Duplicates skipped: {total_duplicates}")
        
        # Determine exit code
        if successful_sources == len(sources):
            print("🎯 All sources processed successfully!")
            return 0
        elif successful_sources > 0:
            print("⚠️  Some sources failed, but partial success achieved")
            return 0
        else:
            print("❌ All sources failed")
            return 1
        
    except FileNotFoundError as e:
        logger.error(f"Sources file not found: {e}")
        print(f"❌ Error: {e}")
        return 1
    
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in sources file: {e}")
        print(f"❌ Error: Invalid JSON in sources file: {e}")
        return 1
    
    except Exception as e:
        logger.error(f"Unexpected error during scraping: {e}", exc_info=True)
        print(f"❌ Unexpected error: {e}")
        return 1


async def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Manual Travel Advisory Scraping Test Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python manual_scraping_test.py
  python manual_scraping_test.py --sources-file custom_sources.json
  python manual_scraping_test.py --verbose
  python manual_scraping_test.py --sources-file test_sources.json --verbose
        """
    )
    
    parser.add_argument(
        '--sources-file', '-f',
        default='data/sources/government_sources.json',
        help='Path to sources JSON file (default: data/sources/government_sources.json)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    return await run_scraping_test(args.sources_file, args.verbose)


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n❌ Scraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)
