"""
Integration Example: Travel Advisory Scraper with Existing System

This example shows how to integrate the new travel advisory scraper
with your existing travel alert system.
"""

import asyncio
from typing import List, Dict, Any
from datetime import datetime
import logging

from travel_advisory_scraper import TravelAdvisoryScraper, TravelAdvisory
from government_advisory_scraper import GovernmentAdvisoryScraper


class TravelAdvisoryService:
    """
    Service class that integrates the scraper with your existing system.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Define your travel advisory sources
        self.sources = [
            {
                'url': 'https://travel.state.gov',
                'name': 'US State Department',
                'type': 'government'
            },
            {
                'url': 'https://travel.gc.ca',
                'name': 'Government of Canada',
                'type': 'government'
            },
            {
                'url': 'https://www.gov.uk/foreign-travel-advice',
                'name': 'UK Foreign Office',
                'type': 'government'
            },
            {
                'url': 'https://travel-advisory-site.com',
                'name': 'Travel Advisory Site',
                'type': 'generic'
            }
        ]
        
        # Initialize scrapers
        self.scrapers = self._initialize_scrapers()
    
    def _initialize_scrapers(self) -> List[TravelAdvisoryScraper]:
        """Initialize scrapers for all sources."""
        scrapers = []
        
        for source in self.sources:
            if source['type'] == 'government':
                scraper = GovernmentAdvisoryScraper(
                    source_url=source['url'],
                    source_name=source['name'],
                    timeout=30,
                    max_retries=3
                )
            else:
                scraper = TravelAdvisoryScraper(
                    source_url=source['url'],
                    source_name=source['name'],
                    timeout=30,
                    max_retries=3
                )
            
            scrapers.append(scraper)
        
        return scrapers
    
    async def collect_all_advisories(self) -> List[TravelAdvisory]:
        """
        Collect advisories from all sources.
        
        Returns:
            List of all collected advisories
        """
        all_advisories = []
        
        for scraper in self.scrapers:
            try:
                self.logger.info(f"Collecting advisories from {scraper.source_name}")
                advisories = scraper.scrape()
                all_advisories.extend(advisories)
                self.logger.info(f"Collected {len(advisories)} advisories from {scraper.source_name}")
                
            except Exception as e:
                self.logger.error(f"Failed to collect from {scraper.source_name}: {e}")
                continue
        
        self.logger.info(f"Total advisories collected: {len(all_advisories)}")
        return all_advisories
    
    def filter_high_risk_advisories(self, advisories: List[TravelAdvisory]) -> List[TravelAdvisory]:
        """
        Filter for high-risk advisories (Level 3 and 4).
        
        Args:
            advisories: List of advisories to filter
            
        Returns:
            List of high-risk advisories
        """
        high_risk = [
            adv for adv in advisories 
            if adv.advisory_level in ["Level 3", "Level 4", "Do Not Travel", "Reconsider Travel"]
        ]
        
        self.logger.info(f"Found {len(high_risk)} high-risk advisories")
        return high_risk
    
    def group_advisories_by_country(self, advisories: List[TravelAdvisory]) -> Dict[str, List[TravelAdvisory]]:
        """
        Group advisories by country code.
        
        Args:
            advisories: List of advisories to group
            
        Returns:
            Dictionary mapping country codes to advisory lists
        """
        country_groups = {}
        
        for advisory in advisories:
            country = advisory.country_code
            if country not in country_groups:
                country_groups[country] = []
            country_groups[country].append(advisory)
        
        return country_groups
    
    def get_advisory_summary(self, advisories: List[TravelAdvisory]) -> Dict[str, Any]:
        """
        Generate a summary of collected advisories.
        
        Args:
            advisories: List of advisories to summarize
            
        Returns:
            Summary dictionary
        """
        if not advisories:
            return {
                'total_advisories': 0,
                'countries_affected': 0,
                'high_risk_count': 0,
                'sources': [],
                'latest_update': None
            }
        
        # Count by level
        level_counts = {}
        countries = set()
        sources = set()
        latest_update = None
        
        for advisory in advisories:
            # Count levels
            level = advisory.advisory_level or "Unknown"
            level_counts[level] = level_counts.get(level, 0) + 1
            
            # Collect countries and sources
            countries.add(advisory.country_code)
            sources.add(advisory.source_name)
            
            # Track latest update
            if latest_update is None or advisory.created_at > latest_update:
                latest_update = advisory.created_at
        
        # Count high-risk advisories
        high_risk_count = sum(
            count for level, count in level_counts.items()
            if level in ["Level 3", "Level 4", "Do Not Travel", "Reconsider Travel"]
        )
        
        return {
            'total_advisories': len(advisories),
            'countries_affected': len(countries),
            'high_risk_count': high_risk_count,
            'level_breakdown': level_counts,
            'sources': list(sources),
            'latest_update': latest_update.isoformat() if latest_update else None
        }
    
    async def run_advisory_collection(self) -> Dict[str, Any]:
        """
        Run the complete advisory collection process.
        
        Returns:
            Dictionary with collection results and summary
        """
        try:
            # Collect all advisories
            all_advisories = await self.collect_all_advisories()
            
            # Filter high-risk advisories
            high_risk_advisories = self.filter_high_risk_advisories(all_advisories)
            
            # Group by country
            country_groups = self.group_advisories_by_country(all_advisories)
            
            # Generate summary
            summary = self.get_advisory_summary(all_advisories)
            
            return {
                'success': True,
                'all_advisories': all_advisories,
                'high_risk_advisories': high_risk_advisories,
                'country_groups': country_groups,
                'summary': summary,
                'collected_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Advisory collection failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'collected_at': datetime.now().isoformat()
            }


# Example usage
async def main():
    """Example of how to use the integrated service."""
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create the service
    service = TravelAdvisoryService()
    
    # Run advisory collection
    result = await service.run_advisory_collection()
    
    if result['success']:
        print("✅ Advisory collection completed successfully!")
        
        summary = result['summary']
        print(f"📊 Summary:")
        print(f"  Total advisories: {summary['total_advisories']}")
        print(f"  Countries affected: {summary['countries_affected']}")
        print(f"  High-risk advisories: {summary['high_risk_count']}")
        print(f"  Sources: {', '.join(summary['sources'])}")
        print(f"  Latest update: {summary['latest_update']}")
        
        # Show high-risk advisories
        high_risk = result['high_risk_advisories']
        if high_risk:
            print(f"\n🚨 High-Risk Advisories ({len(high_risk)}):")
            for advisory in high_risk:
                print(f"  - {advisory.country_code}: {advisory.title}")
                print(f"    Level: {advisory.advisory_level}")
                print(f"    Source: {advisory.source_name}")
        
        # Show country breakdown
        country_groups = result['country_groups']
        print(f"\n🗺️  Countries with advisories:")
        for country, advisories in country_groups.items():
            print(f"  {country}: {len(advisories)} advisories")
    
    else:
        print(f"❌ Advisory collection failed: {result['error']}")


if __name__ == "__main__":
    asyncio.run(main())
