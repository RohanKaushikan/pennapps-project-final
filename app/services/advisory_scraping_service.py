"""
Travel Advisory Scraping Service

This service integrates the travel advisory scraper with the PostgreSQL database
using SQLAlchemy models. It handles source management, duplicate prevention,
and alert storage.
"""

import hashlib
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import db_manager
from app.models.alert import Alert
from app.models.source import Source
from app.models.country import Country
from app.scrapers.travel_advisory_scraper import TravelAdvisoryScraper, TravelAdvisory, ScrapingError
from app.scrapers.government_advisory_scraper import GovernmentAdvisoryScraper


@dataclass
class ScrapingSource:
    """Data class for scraping source configuration."""
    name: str
    url: str
    country_code: str
    source_type: str = "generic"  # "generic" or "government"


@dataclass
class ScrapingResult:
    """Data class for scraping operation results."""
    source_name: str
    success: bool
    advisories_scraped: int
    advisories_stored: int
    duplicates_skipped: int
    errors: List[str]
    duration_seconds: float


class AdvisoryScrapingService:
    """
    Service for scraping travel advisories and storing them in the database.
    
    This service handles:
    - Source management (creating sources if they don't exist)
    - Duplicate prevention using content hashing
    - Alert storage with proper relationships
    - Error handling and logging
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize the scraping service."""
        self.logger = logger or logging.getLogger(self.__class__.__name__)
        
        # Risk level mapping from advisory levels to numeric values
        self.risk_level_mapping = {
            "Level 1": 1,
            "Exercise Normal Precautions": 1,
            "Normal Precautions": 1,
            "Level 2": 2,
            "Exercise Increased Caution": 2,
            "Increased Caution": 2,
            "Level 3": 3,
            "Reconsider Travel": 3,
            "Level 4": 4,
            "Do Not Travel": 4,
            "Do Not Travel": 5,  # Critical level
        }
    
    async def scrape_and_store_advisories(
        self, 
        sources: List[ScrapingSource]
    ) -> List[ScrapingResult]:
        """
        Scrape travel advisories from multiple sources and store them in the database.
        
        Args:
            sources: List of sources to scrape
            
        Returns:
            List of scraping results for each source
        """
        results = []
        
        self.logger.info(f"Starting advisory scraping for {len(sources)} sources")
        
        for source in sources:
            start_time = datetime.now()
            result = ScrapingResult(
                source_name=source.name,
                success=False,
                advisories_scraped=0,
                advisories_stored=0,
                duplicates_skipped=0,
                errors=[],
                duration_seconds=0.0
            )
            
            try:
                self.logger.info(f"Scraping source: {source.name} ({source.url})")
                
                # Create or get source record
                source_record = await self._get_or_create_source(source)
                
                # Create appropriate scraper
                scraper = self._create_scraper(source)
                
                # Scrape advisories
                advisories = scraper.scrape()
                result.advisories_scraped = len(advisories)
                
                self.logger.info(f"Scraped {len(advisories)} advisories from {source.name}")
                
                # Store advisories in database
                stored_count, duplicate_count = await self._store_advisories(
                    advisories, source_record
                )
                
                result.advisories_stored = stored_count
                result.duplicates_skipped = duplicate_count
                result.success = True
                
                self.logger.info(
                    f"Stored {stored_count} new advisories, skipped {duplicate_count} duplicates"
                )
                
            except Exception as e:
                error_msg = f"Failed to scrape {source.name}: {str(e)}"
                self.logger.error(error_msg)
                result.errors.append(error_msg)
                result.success = False
            
            finally:
                result.duration_seconds = (datetime.now() - start_time).total_seconds()
                results.append(result)
        
        total_stored = sum(r.advisories_stored for r in results)
        total_duplicates = sum(r.duplicates_skipped for r in results)
        
        self.logger.info(
            f"Scraping completed. Total stored: {total_stored}, "
            f"Total duplicates skipped: {total_duplicates}"
        )
        
        return results
    
    def _create_scraper(self, source: ScrapingSource) -> TravelAdvisoryScraper:
        """
        Create appropriate scraper based on source type.
        
        Args:
            source: Source configuration
            
        Returns:
            Configured scraper instance
        """
        if source.source_type == "government":
            return GovernmentAdvisoryScraper(
                source_url=source.url,
                source_name=source.name,
                timeout=30,
                max_retries=3
            )
        else:
            return TravelAdvisoryScraper(
                source_url=source.url,
                source_name=source.name,
                timeout=30,
                max_retries=3
            )
    
    async def _get_or_create_source(self, source: ScrapingSource) -> Source:
        """
        Get existing source or create new one if it doesn't exist.
        
        Args:
            source: Source configuration
            
        Returns:
            Source database record
        """
        async with db_manager.get_session() as session:
            # Try to find existing source by name and URL
            stmt = select(Source).where(
                and_(
                    Source.name == source.name,
                    Source.url == source.url
                )
            )
            result = await session.execute(stmt)
            existing_source = result.scalar_one_or_none()
            
            if existing_source:
                self.logger.debug(f"Found existing source: {existing_source.name}")
                return existing_source
            
            # Get or create country
            country = await self._get_or_create_country(source.country_code)
            
            # Create new source
            new_source = Source(
                name=source.name,
                url=source.url,
                country_id=country.id,
                source_type=source.source_type,
                is_active=True,
                last_scraped=datetime.now(timezone.utc)
            )
            
            session.add(new_source)
            await session.commit()
            await session.refresh(new_source)
            
            self.logger.info(f"Created new source: {new_source.name}")
            return new_source
    
    async def _get_or_create_country(self, country_code: str) -> Country:
        """
        Get existing country or create new one if it doesn't exist.
        
        Args:
            country_code: ISO country code
            
        Returns:
            Country database record
        """
        async with db_manager.get_session() as session:
            # Try to find existing country
            stmt = select(Country).where(Country.code == country_code.upper())
            result = await session.execute(stmt)
            existing_country = result.scalar_one_or_none()
            
            if existing_country:
                return existing_country
            
            # Create new country (you might want to populate this with a country database)
            new_country = Country(
                code=country_code.upper(),
                name=self._get_country_name_from_code(country_code),
                region=self._get_region_from_country_code(country_code)
            )
            
            session.add(new_country)
            await session.commit()
            await session.refresh(new_country)
            
            self.logger.info(f"Created new country: {new_country.name} ({new_country.code})")
            return new_country
    
    def _get_country_name_from_code(self, country_code: str) -> str:
        """
        Get country name from country code.
        
        Args:
            country_code: ISO country code
            
        Returns:
            Country name
        """
        # You might want to use a proper country database here
        country_names = {
            'US': 'United States',
            'NP': 'Nepal',
            'IT': 'Italy',
            'RU': 'Russia',
            'GB': 'United Kingdom',
            'CA': 'Canada',
            'AU': 'Australia',
            'DE': 'Germany',
            'FR': 'France',
            'ES': 'Spain',
            'JP': 'Japan',
            'CN': 'China',
            'IN': 'India',
            'BR': 'Brazil',
            'MX': 'Mexico',
            'AR': 'Argentina',
            'TH': 'Thailand',
            'KR': 'South Korea',
        }
        
        return country_names.get(country_code.upper(), country_code.upper())
    
    def _get_region_from_country_code(self, country_code: str) -> str:
        """
        Get region from country code.
        
        Args:
            country_code: ISO country code
            
        Returns:
            Geographic region
        """
        # You might want to use a proper country database here
        regions = {
            'US': 'North America',
            'CA': 'North America',
            'MX': 'North America',
            'BR': 'South America',
            'AR': 'South America',
            'GB': 'Europe',
            'IT': 'Europe',
            'RU': 'Europe',
            'DE': 'Europe',
            'FR': 'Europe',
            'ES': 'Europe',
            'AU': 'Oceania',
            'JP': 'Asia',
            'CN': 'Asia',
            'IN': 'Asia',
            'TH': 'Asia',
            'KR': 'Asia',
            'NP': 'Asia',
        }
        
        return regions.get(country_code.upper(), 'Unknown')
    
    async def _store_advisories(
        self, 
        advisories: List[TravelAdvisory], 
        source_record: Source
    ) -> Tuple[int, int]:
        """
        Store advisories in the database, skipping duplicates.
        
        Args:
            advisories: List of scraped advisories
            source_record: Source database record
            
        Returns:
            Tuple of (stored_count, duplicate_count)
        """
        stored_count = 0
        duplicate_count = 0
        
        async with db_manager.get_session() as session:
            for advisory in advisories:
                try:
                    # Create content hash for duplicate detection
                    content_hash = self._create_content_hash(advisory)
                    
                    # Check for existing alert with same hash
                    stmt = select(Alert).where(Alert.raw_content == content_hash)
                    result = await session.execute(stmt)
                    existing_alert = result.scalar_one_or_none()
                    
                    if existing_alert:
                        duplicate_count += 1
                        self.logger.debug(f"Skipping duplicate alert: {advisory.title[:50]}...")
                        continue
                    
                    # Get country record
                    country = await self._get_or_create_country(advisory.country_code)
                    
                    # Determine risk level
                    risk_level = self._determine_risk_level(advisory.advisory_level)
                    
                    # Create new alert
                    new_alert = Alert(
                        title=advisory.title,
                        description=advisory.description,
                        country_id=country.id,
                        source_id=source_record.id,
                        risk_level=risk_level,
                        expires_at=None,  # You might want to set this based on advisory type
                        categories=self._determine_categories(advisory),
                        raw_content=content_hash
                    )
                    
                    session.add(new_alert)
                    stored_count += 1
                    
                    self.logger.debug(f"Storing new alert: {advisory.title[:50]}...")
                    
                except Exception as e:
                    self.logger.error(f"Failed to store advisory '{advisory.title}': {e}")
                    continue
            
            # Update source last_scraped timestamp
            source_record.last_scraped = datetime.now(timezone.utc)
            await session.commit()
        
        return stored_count, duplicate_count
    
    def _create_content_hash(self, advisory: TravelAdvisory) -> str:
        """
        Create a hash of the advisory content for duplicate detection.
        
        Args:
            advisory: Travel advisory to hash
            
        Returns:
            Content hash string
        """
        # Create hash from title, description, and country
        content = f"{advisory.title}|{advisory.description}|{advisory.country_code}|{advisory.advisory_level}"
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def _determine_risk_level(self, advisory_level: Optional[str]) -> int:
        """
        Determine numeric risk level from advisory level string.
        
        Args:
            advisory_level: Advisory level string
            
        Returns:
            Numeric risk level (1-5)
        """
        if not advisory_level:
            return 1  # Default to low risk
        
        # Normalize the level string
        level_lower = advisory_level.lower().strip()
        
        # Check for exact matches
        for level_text, risk_value in self.risk_level_mapping.items():
            if level_text.lower() in level_lower:
                return risk_value
        
        # Default to low risk if no match found
        return 1
    
    def _determine_categories(self, advisory: TravelAdvisory) -> List[str]:
        """
        Determine categories for the advisory based on content.
        
        Args:
            advisory: Travel advisory
            
        Returns:
            List of category strings
        """
        categories = []
        content_lower = f"{advisory.title} {advisory.description}".lower()
        
        # Define category keywords
        category_keywords = {
            'safety': ['safety', 'security', 'crime', 'violence', 'terrorism', 'attack'],
            'health': ['health', 'medical', 'disease', 'vaccination', 'covid', 'pandemic'],
            'legal': ['legal', 'law', 'arrest', 'detention', 'court', 'judicial'],
            'visa': ['visa', 'immigration', 'entry', 'border', 'passport', 'document'],
            'travel': ['travel', 'flight', 'transportation', 'airport', 'border crossing'],
            'political': ['political', 'demonstration', 'protest', 'election', 'government']
        }
        
        # Check for category keywords
        for category, keywords in category_keywords.items():
            if any(keyword in content_lower for keyword in keywords):
                categories.append(category)
        
        # Default category if none found
        if not categories:
            categories.append('general')
        
        return categories
    
    async def get_scraping_summary(self) -> Dict[str, Any]:
        """
        Get a summary of recent scraping activity.
        
        Returns:
            Dictionary with scraping summary
        """
        async with db_manager.get_session() as session:
            # Get total counts
            total_alerts_stmt = select(Alert)
            total_alerts_result = await session.execute(total_alerts_stmt)
            total_alerts = len(total_alerts_result.scalars().all())
            
            total_sources_stmt = select(Source)
            total_sources_result = await session.execute(total_sources_stmt)
            total_sources = len(total_sources_result.scalars().all())
            
            # Get recent alerts (last 24 hours)
            recent_time = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            recent_alerts_stmt = select(Alert).where(Alert.raw_content.isnot(None))
            # Note: You might want to add a created_at field to Alert model for better tracking
            
            # Get sources by type
            sources_by_type_stmt = select(Source.source_type, Source.id).group_by(Source.source_type)
            sources_by_type_result = await session.execute(sources_by_type_stmt)
            sources_by_type = {}
            for source_type, source_id in sources_by_type_result:
                if source_type not in sources_by_type:
                    sources_by_type[source_type] = 0
                sources_by_type[source_type] += 1
            
            return {
                'total_alerts': total_alerts,
                'total_sources': total_sources,
                'sources_by_type': sources_by_type,
                'last_updated': datetime.now(timezone.utc).isoformat()
            }


# Convenience function for easy usage
async def scrape_travel_advisories(sources: List[Dict[str, str]]) -> List[ScrapingResult]:
    """
    Convenience function to scrape travel advisories from multiple sources.
    
    Args:
        sources: List of source dictionaries with keys: name, url, country_code, source_type (optional)
        
    Returns:
        List of scraping results
        
    Example:
        sources = [
            {
                "name": "US State Department",
                "url": "https://travel.state.gov",
                "country_code": "US",
                "source_type": "government"
            },
            {
                "name": "Travel Advisory Site",
                "url": "https://travel-advisory-site.com",
                "country_code": "US",
                "source_type": "generic"
            }
        ]
        
        results = await scrape_travel_advisories(sources)
    """
    # Convert dictionaries to ScrapingSource objects
    scraping_sources = [
        ScrapingSource(
            name=source['name'],
            url=source['url'],
            country_code=source['country_code'],
            source_type=source.get('source_type', 'generic')
        )
        for source in sources
    ]
    
    # Create service and run scraping
    service = AdvisoryScrapingService()
    return await service.scrape_and_store_advisories(scraping_sources)
