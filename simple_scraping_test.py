#!/usr/bin/env python3
"""
Simple Travel Advisory Scraping Test Script

This script tests the scraping functionality without requiring database setup.
It focuses on testing the scraper classes directly.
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

from scrapers.travel_advisory_scraper import TravelAdvisoryScraper
from scrapers.government_advisory_scraper import GovernmentAdvisoryScraper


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
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    logger.addHandler(console_handler)
    
    return logger


def load_sources(sources_file: str) -> List[Dict[str, Any]]:
    """Load sources from JSON file."""
    sources_path = Path(sources_file)
    
    if not sources_path.exists():
        raise FileNotFoundError(f"Sources file not found: {sources_file}")
    
    with open(sources_path, 'r') as f:
        sources = json.load(f)
    
    if not isinstance(sources, list):
        raise ValueError("Sources file must contain a JSON array")
    
    return sources


async def test_scraper(source: Dict[str, Any]) -> Dict[str, Any]:
    """
    Test a single scraper source.
    
    Args:
        source: Source configuration dictionary
        
    Returns:
        Test results dictionary
    """
    result = {
        'source_name': source['name'],
        'source_type': source.get('source_type', 'generic'),
        'success': False,
        'advisories_found': 0,
        'error': None,
        'duration': 0.0
    }
    
    start_time = datetime.now()
    
    try:
        # Create appropriate scraper
        if source.get('source_type') == 'government':
            scraper = GovernmentAdvisoryScraper(
                source_url=source['url'],
                source_name=source['name'],
                timeout=10,
                max_retries=2
            )
        else:
            scraper = TravelAdvisoryScraper(
                source_url=source['url'],
                source_name=source['name'],
                timeout=10,
                max_retries=2
            )
        
        # Test scraping
        advisories = scraper.scrape()
        
        result['success'] = True
        result['advisories_found'] = len(advisories)
        
        # Print sample advisories
        if advisories:
            print(f"    📝 Sample advisories from {source['name']}:")
            for i, advisory in enumerate(advisories[:3], 1):  # Show first 3
                print(f"      {i}. {advisory.title[:60]}...")
                print(f"         Country: {advisory.country_code}")
                if advisory.advisory_level:
                    print(f"         Level: {advisory.advisory_level}")
        
    except Exception as e:
        result['error'] = str(e)
        result['success'] = False
    
    finally:
        result['duration'] = (datetime.now() - start_time).total_seconds()
    
    return result


async def run_simple_test(sources_file: str, verbose: bool = False) -> int:
    """Run the simple scraping test."""
    logger = setup_logging(verbose)
    
    print("🧪 SIMPLE TRAVEL ADVISORY SCRAPING TEST")
    print("=" * 60)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    try:
        # Load sources
        logger.info(f"Loading sources from: {sources_file}")
        sources = load_sources(sources_file)
        logger.info(f"Loaded {len(sources)} sources")
        
        print("📋 Sources to test:")
        print("-" * 60)
        
        government_count = sum(1 for s in sources if s.get('source_type') == 'government')
        generic_count = sum(1 for s in sources if s.get('source_type') == 'generic')
        
        for i, source in enumerate(sources, 1):
            source_type = source.get('source_type', 'generic')
            type_icon = "🏛️" if source_type == 'government' else "🌐"
            
            print(f"{i:2d}. {type_icon} {source['name']}")
            print(f"    URL: {source['url']}")
            print(f"    Type: {source_type}")
        
        print()
        print(f"📊 Summary: {len(sources)} total sources ({government_count} government, {generic_count} generic)")
        print()
        
        # Test each source
        print("🚀 Testing scrapers...")
        print("-" * 60)
        
        results = []
        for source in sources:
            print(f"\n🔍 Testing {source['name']}...")
            result = await test_scraper(source)
            results.append(result)
            
            if result['success']:
                print(f"  ✅ Success: Found {result['advisories_found']} advisories")
            else:
                print(f"  ❌ Failed: {result['error']}")
            
            print(f"  ⏱️  Duration: {result['duration']:.2f}s")
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        successful = sum(1 for r in results if r['success'])
        total_advisories = sum(r['advisories_found'] for r in results)
        avg_duration = sum(r['duration'] for r in results) / len(results)
        
        print(f"🎯 Overall Results:")
        print(f"  Sources tested: {len(sources)}")
        print(f"  Successful tests: {successful}")
        print(f"  Failed tests: {len(sources) - successful}")
        print(f"  Success rate: {(successful/len(sources)*100):.1f}%")
        print()
        
        print(f"📈 Content Results:")
        print(f"  Total advisories found: {total_advisories}")
        print(f"  Average per source: {total_advisories/len(sources):.1f}")
        print()
        
        print(f"⏱️  Performance:")
        print(f"  Average test time: {avg_duration:.2f}s")
        print(f"  Total test time: {sum(r['duration'] for r in results):.2f}s")
        print()
        
        print("📋 Individual Results:")
        print("-" * 60)
        for result in results:
            status = "✅" if result['success'] else "❌"
            print(f"{status} {result['source_name']}")
            print(f"    Type: {result['source_type']}")
            print(f"    Advisories found: {result['advisories_found']}")
            print(f"    Duration: {result['duration']:.2f}s")
            if result['error']:
                print(f"    Error: {result['error']}")
        
        print("\n🎉 Test completed!")
        
        # Return appropriate exit code
        if successful == len(sources):
            print("✅ All tests passed!")
            return 0
        elif successful > 0:
            print("⚠️  Some tests failed, but partial success achieved")
            return 0
        else:
            print("❌ All tests failed")
            return 1
        
    except FileNotFoundError as e:
        logger.error(f"Sources file not found: {e}")
        print(f"❌ Error: {e}")
        return 1
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"❌ Unexpected error: {e}")
        return 1


async def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Simple Travel Advisory Scraping Test",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python simple_scraping_test.py
  python simple_scraping_test.py --sources-file data/sources/test_sources.json
  python simple_scraping_test.py --verbose
        """
    )
    
    parser.add_argument(
        '--sources-file', '-f',
        default='data/sources/test_sources.json',
        help='Path to sources JSON file (default: data/sources/test_sources.json)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    return await run_simple_test(args.sources_file, args.verbose)


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)
