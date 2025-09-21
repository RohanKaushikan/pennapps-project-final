"""
Travel Advisory Scraper

A clean, reusable Python scraper class for travel advisories that can handle
various government and travel advisory sources. Includes comprehensive error
handling, retries, logging, and type hints.
"""

import logging
import requests
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup, Tag
import re
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass
class TravelAdvisory:
    """Data class representing a travel advisory."""
    title: str
    description: str
    country_code: str
    source_name: str
    source_url: str
    created_at: datetime
    advisory_level: Optional[str] = None
    region: Optional[str] = None
    url: Optional[str] = None


class ScrapingError(Exception):
    """Custom exception for scraping-related errors."""
    pass


class TravelAdvisoryScraper:
    """
    A reusable scraper for travel advisories from various sources.
    
    This class provides a flexible framework for scraping travel advisory
    information from government websites and other official sources.
    """
    
    def __init__(
        self,
        source_url: str,
        source_name: str,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        user_agent: Optional[str] = None,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize the travel advisory scraper.
        
        Args:
            source_url: Base URL of the travel advisory source
            source_name: Human-readable name of the source
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            user_agent: Custom user agent string
            logger: Custom logger instance
        """
        self.source_url = source_url
        self.source_name = source_name
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        
        # Set up logger
        self.logger = logger or self._setup_logger()
        
        # Set up session with retry strategy
        self.session = self._create_session()
        
        # Common selectors for different sources (can be overridden)
        self.selectors = {
            'title': ['h1', 'h2', 'h3', '.title', '.headline', '[class*="title"]'],
            'description': ['p', '.description', '.content', '.summary', '[class*="desc"]'],
            'date': ['.date', '.published', '.created', '[class*="date"]', 'time'],
            'country': ['.country', '.location', '[class*="country"]', '[class*="location"]'],
            'advisory_level': ['.level', '.alert-level', '[class*="level"]', '[class*="alert"]']
        }
    
    def _setup_logger(self) -> logging.Logger:
        """Set up logger for the scraper."""
        logger = logging.getLogger(f"{self.__class__.__name__}_{self.source_name}")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry strategy."""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set headers
        session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        return session
    
    def _make_request(self, url: str) -> requests.Response:
        """
        Make an HTTP request with error handling and retries.
        
        Args:
            url: URL to request
            
        Returns:
            Response object
            
        Raises:
            ScrapingError: If request fails after all retries
        """
        for attempt in range(self.max_retries + 1):
            try:
                self.logger.debug(f"Making request to {url} (attempt {attempt + 1})")
                
                response = self.session.get(
                    url,
                    timeout=self.timeout,
                    allow_redirects=True
                )
                response.raise_for_status()
                
                self.logger.debug(f"Successfully fetched {url}")
                return response
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                
                if attempt < self.max_retries:
                    delay = self.retry_delay * (2 ** attempt)  # Exponential backoff
                    self.logger.debug(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    raise ScrapingError(f"Failed to fetch {url} after {self.max_retries + 1} attempts: {e}")
    
    def _parse_html(self, html_content: str) -> BeautifulSoup:
        """
        Parse HTML content with BeautifulSoup.
        
        Args:
            html_content: Raw HTML content
            
        Returns:
            BeautifulSoup object
        """
        try:
            return BeautifulSoup(html_content, 'html.parser')
        except Exception as e:
            raise ScrapingError(f"Failed to parse HTML: {e}")
    
    def _extract_text(self, element: Optional[Tag], default: str = "") -> str:
        """
        Extract text from a BeautifulSoup element.
        
        Args:
            element: BeautifulSoup element
            default: Default value if element is None or empty
            
        Returns:
            Cleaned text content
        """
        if not element:
            return default
        
        text = element.get_text(strip=True)
        return text if text else default
    
    def _extract_attribute(self, element: Optional[Tag], attribute: str, default: str = "") -> str:
        """
        Extract attribute value from a BeautifulSoup element.
        
        Args:
            element: BeautifulSoup element
            attribute: Attribute name to extract
            default: Default value if attribute not found
            
        Returns:
            Attribute value or default
        """
        if not element:
            return default
        
        return element.get(attribute, default)
    
    def _find_element_by_selectors(self, soup: BeautifulSoup, selectors: List[str]) -> Optional[Tag]:
        """
        Find an element using multiple CSS selectors.
        
        Args:
            soup: BeautifulSoup object
            selectors: List of CSS selectors to try
            
        Returns:
            First matching element or None
        """
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    return element
            except Exception as e:
                self.logger.debug(f"Selector '{selector}' failed: {e}")
                continue
        
        return None
    
    def _extract_country_code(self, text: str) -> str:
        """
        Extract country code from text using various methods.
        
        Args:
            text: Text that may contain country information
            
        Returns:
            Country code (ISO format preferred)
        """
        if not text:
            return "UNKNOWN"
        
        # Common country name to code mappings
        country_mappings = {
            'nepal': 'NP', 'italy': 'IT', 'russia': 'RU', 'china': 'CN',
            'japan': 'JP', 'india': 'IN', 'united states': 'US', 'usa': 'US',
            'united kingdom': 'GB', 'uk': 'GB', 'canada': 'CA', 'australia': 'AU',
            'germany': 'DE', 'france': 'FR', 'spain': 'ES', 'brazil': 'BR',
            'mexico': 'MX', 'argentina': 'AR', 'south korea': 'KR', 'thailand': 'TH'
        }
        
        text_lower = text.lower()
        
        # Look for exact country name matches
        for country_name, code in country_mappings.items():
            if country_name in text_lower:
                return code
        
        # Look for ISO country codes (2-letter)
        iso_pattern = r'\b([A-Z]{2})\b'
        matches = re.findall(iso_pattern, text.upper())
        if matches:
            return matches[0]
        
        return "UNKNOWN"
    
    def _extract_date(self, text: str) -> datetime:
        """
        Extract date from text using various date formats.
        
        Args:
            text: Text that may contain date information
            
        Returns:
            Parsed datetime object
        """
        if not text:
            return datetime.now(timezone.utc)
        
        # Common date patterns
        date_patterns = [
            r'(\d{4}-\d{2}-\d{2})',  # YYYY-MM-DD
            r'(\d{2}/\d{2}/\d{4})',  # MM/DD/YYYY
            r'(\d{1,2}/\d{1,2}/\d{4})',  # M/D/YYYY
            r'(\w+ \d{1,2}, \d{4})',  # Month DD, YYYY
            r'(\d{1,2} \w+ \d{4})',  # DD Month YYYY
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1)
                try:
                    # Try different date parsing methods
                    for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%B %d, %Y', '%d %B %Y']:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            return parsed_date.replace(tzinfo=timezone.utc)
                        except ValueError:
                            continue
                except Exception:
                    continue
        
        # If no date found, return current time
        return datetime.now(timezone.utc)
    
    def _scrape_page(self, url: str) -> List[TravelAdvisory]:
        """
        Scrape a single page for travel advisories.
        
        Args:
            url: URL to scrape
            
        Returns:
            List of TravelAdvisory objects
        """
        self.logger.info(f"Scraping page: {url}")
        
        try:
            # Fetch the page
            response = self._make_request(url)
            soup = self._parse_html(response.text)
            
            # Extract advisories using generic selectors
            advisories = self._extract_advisories_from_soup(soup, url)
            
            self.logger.info(f"Found {len(advisories)} advisories on {url}")
            return advisories
            
        except Exception as e:
            self.logger.error(f"Failed to scrape {url}: {e}")
            raise ScrapingError(f"Failed to scrape {url}: {e}")
    
    def _extract_advisories_from_soup(self, soup: BeautifulSoup, base_url: str) -> List[TravelAdvisory]:
        """
        Extract travel advisories from a BeautifulSoup object.
        
        This method should be overridden by subclasses for specific sources.
        
        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of TravelAdvisory objects
        """
        advisories = []
        
        # Generic approach: look for article-like elements
        article_selectors = [
            'article', '.article', '.post', '.entry', '.item',
            '[class*="article"]', '[class*="post"]', '[class*="advisory"]',
            '.news-item', '.alert', '[class*="alert"]'
        ]
        
        articles = []
        for selector in article_selectors:
            articles.extend(soup.select(selector))
        
        # Remove duplicates while preserving order
        seen = set()
        unique_articles = []
        for article in articles:
            article_id = id(article)
            if article_id not in seen:
                seen.add(article_id)
                unique_articles.append(article)
        
        for article in unique_articles:
            try:
                advisory = self._parse_article_element(article, base_url)
                if advisory:
                    advisories.append(advisory)
            except Exception as e:
                self.logger.warning(f"Failed to parse article element: {e}")
                continue
        
        return advisories
    
    def _parse_article_element(self, element: Tag, base_url: str) -> Optional[TravelAdvisory]:
        """
        Parse a single article element into a TravelAdvisory object.
        
        Args:
            element: BeautifulSoup element representing an article
            base_url: Base URL for resolving relative links
            
        Returns:
            TravelAdvisory object or None if parsing fails
        """
        try:
            # Extract title
            title_element = self._find_element_by_selectors(element, self.selectors['title'])
            title = self._extract_text(title_element, "Untitled Advisory")
            
            if not title or title == "Untitled Advisory":
                return None
            
            # Extract description
            desc_element = self._find_element_by_selectors(element, self.selectors['description'])
            description = self._extract_text(desc_element, "")
            
            # If no description found, use title as description
            if not description:
                description = title
            
            # Extract country information
            country_element = self._find_element_by_selectors(element, self.selectors['country'])
            country_text = self._extract_text(country_element, "")
            country_code = self._extract_country_code(country_text)
            
            # Extract date
            date_element = self._find_element_by_selectors(element, self.selectors['date'])
            date_text = self._extract_text(date_element, "")
            created_at = self._extract_date(date_text)
            
            # Extract advisory level
            level_element = self._find_element_by_selectors(element, self.selectors['advisory_level'])
            advisory_level = self._extract_text(level_element)
            
            # Extract URL if available
            url = None
            link_element = element.find('a', href=True)
            if link_element:
                url = urljoin(base_url, link_element['href'])
            
            return TravelAdvisory(
                title=title,
                description=description,
                country_code=country_code,
                source_name=self.source_name,
                source_url=self.source_url,
                created_at=created_at,
                advisory_level=advisory_level if advisory_level else None,
                url=url
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to parse article element: {e}")
            return None
    
    def scrape(self, url: Optional[str] = None) -> List[TravelAdvisory]:
        """
        Main method to scrape travel advisories.
        
        Args:
            url: Specific URL to scrape (defaults to source_url)
            
        Returns:
            List of TravelAdvisory objects
            
        Raises:
            ScrapingError: If scraping fails
        """
        target_url = url or self.source_url
        
        try:
            self.logger.info(f"Starting scrape of {target_url}")
            
            advisories = self._scrape_page(target_url)
            
            self.logger.info(f"Successfully scraped {len(advisories)} advisories from {self.source_name}")
            return advisories
            
        except Exception as e:
            self.logger.error(f"Scraping failed for {self.source_name}: {e}")
            raise ScrapingError(f"Scraping failed for {self.source_name}: {e}")
    
    def scrape_multiple_urls(self, urls: List[str]) -> List[TravelAdvisory]:
        """
        Scrape multiple URLs and combine results.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            Combined list of TravelAdvisory objects
        """
        all_advisories = []
        
        for url in urls:
            try:
                advisories = self._scrape_page(url)
                all_advisories.extend(advisories)
            except Exception as e:
                self.logger.warning(f"Failed to scrape {url}: {e}")
                continue
        
        return all_advisories
    
    def get_source_info(self) -> Dict[str, str]:
        """
        Get information about the scraper source.
        
        Returns:
            Dictionary with source information
        """
        return {
            'source_name': self.source_name,
            'source_url': self.source_url,
            'scraper_class': self.__class__.__name__
        }
    
    def __str__(self) -> str:
        """String representation of the scraper."""
        return f"TravelAdvisoryScraper(source={self.source_name}, url={self.source_url})"
    
    def __repr__(self) -> str:
        """Detailed string representation of the scraper."""
        return (
            f"TravelAdvisoryScraper("
            f"source_url='{self.source_url}', "
            f"source_name='{self.source_name}', "
            f"timeout={self.timeout}, "
            f"max_retries={self.max_retries})"
        )
