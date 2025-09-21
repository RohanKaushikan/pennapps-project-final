"""
Government Travel Advisory Scraper

Specialized scraper for government travel advisory websites with specific
parsing logic for common government site structures.
"""

from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin, urlparse
import re
from datetime import datetime, timezone

from .travel_advisory_scraper import TravelAdvisoryScraper, TravelAdvisory, ScrapingError


class GovernmentAdvisoryScraper(TravelAdvisoryScraper):
    """
    Specialized scraper for government travel advisory websites.
    
    This class extends the base TravelAdvisoryScraper with specific logic
    for parsing government travel advisory sites.
    """
    
    def __init__(self, *args, **kwargs):
        """Initialize the government advisory scraper."""
        super().__init__(*args, **kwargs)
        
        # Government-specific selectors
        self.government_selectors = {
            'advisory_list': [
                '.travel-advisory', '.advisory-list', '.alert-list',
                '.travel-alert', '.country-advisory', '.travel-warning',
                '[class*="advisory"]', '[class*="alert"]', '[class*="warning"]'
            ],
            'advisory_item': [
                '.advisory-item', '.alert-item', '.country-item',
                '.travel-advisory-item', 'li', '.item', 'article'
            ],
            'country_name': [
                '.country-name', '.location', '.destination',
                'h1', 'h2', 'h3', 'h4', '.title'
            ],
            'advisory_level': [
                '.advisory-level', '.alert-level', '.warning-level',
                '.level', '.status', '[class*="level"]', '[class*="status"]'
            ],
            'advisory_text': [
                '.advisory-text', '.alert-text', '.warning-text',
                '.content', '.description', 'p', '.summary'
            ],
            'last_updated': [
                '.last-updated', '.updated', '.published',
                '.date', 'time', '[class*="date"]', '[class*="updated"]'
            ]
        }
        
        # Common government advisory level mappings
        self.level_mappings = {
            'exercise normal precautions': 'Level 1',
            'exercise increased caution': 'Level 2', 
            'reconsider travel': 'Level 3',
            'do not travel': 'Level 4',
            'level 1': 'Level 1',
            'level 2': 'Level 2',
            'level 3': 'Level 3',
            'level 4': 'Level 4',
            'green': 'Level 1',
            'yellow': 'Level 2',
            'orange': 'Level 3',
            'red': 'Level 4'
        }
    
    def _extract_advisories_from_soup(self, soup: BeautifulSoup, base_url: str) -> List[TravelAdvisory]:
        """
        Extract travel advisories from government website structure.
        
        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of TravelAdvisory objects
        """
        advisories = []
        
        # First try to find advisory lists
        advisory_lists = []
        for selector in self.government_selectors['advisory_list']:
            advisory_lists.extend(soup.select(selector))
        
        if advisory_lists:
            # Parse advisory lists
            for advisory_list in advisory_lists:
                advisories.extend(self._parse_advisory_list(advisory_list, base_url))
        else:
            # Fall back to generic parsing
            advisories.extend(super()._extract_advisories_from_soup(soup, base_url))
        
        # Also look for individual advisory pages
        advisories.extend(self._extract_individual_advisories(soup, base_url))
        
        return advisories
    
    def _parse_advisory_list(self, list_element: Tag, base_url: str) -> List[TravelAdvisory]:
        """
        Parse a list of travel advisories.
        
        Args:
            list_element: BeautifulSoup element containing advisory list
            base_url: Base URL for resolving relative links
            
        Returns:
            List of TravelAdvisory objects
        """
        advisories = []
        
        # Find individual advisory items
        advisory_items = []
        for selector in self.government_selectors['advisory_item']:
            advisory_items.extend(list_element.select(selector))
        
        for item in advisory_items:
            try:
                advisory = self._parse_government_advisory_item(item, base_url)
                if advisory:
                    advisories.append(advisory)
            except Exception as e:
                self.logger.warning(f"Failed to parse advisory item: {e}")
                continue
        
        return advisories
    
    def _parse_government_advisory_item(self, item: Tag, base_url: str) -> Optional[TravelAdvisory]:
        """
        Parse a single government advisory item.
        
        Args:
            item: BeautifulSoup element representing an advisory item
            base_url: Base URL for resolving relative links
            
        Returns:
            TravelAdvisory object or None if parsing fails
        """
        try:
            # Extract country name
            country_element = self._find_element_by_selectors(item, self.government_selectors['country_name'])
            country_text = self._extract_text(country_element, "")
            
            if not country_text:
                return None
            
            country_code = self._extract_country_code(country_text)
            
            # Extract advisory level
            level_element = self._find_element_by_selectors(item, self.government_selectors['advisory_level'])
            level_text = self._extract_text(level_element, "").lower()
            advisory_level = self._normalize_advisory_level(level_text)
            
            # Extract advisory text
            text_element = self._find_element_by_selectors(item, self.government_selectors['advisory_text'])
            description = self._extract_text(text_element, "")
            
            # Use country name as title if no other title found
            title = country_text if country_text else f"Travel Advisory - {country_code}"
            
            # Extract date
            date_element = self._find_element_by_selectors(item, self.government_selectors['last_updated'])
            date_text = self._extract_text(date_element, "")
            created_at = self._extract_date(date_text)
            
            # Extract URL
            url = None
            link_element = item.find('a', href=True)
            if link_element:
                url = urljoin(base_url, link_element['href'])
            
            return TravelAdvisory(
                title=title,
                description=description,
                country_code=country_code,
                source_name=self.source_name,
                source_url=self.source_url,
                created_at=created_at,
                advisory_level=advisory_level,
                url=url
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to parse government advisory item: {e}")
            return None
    
    def _extract_individual_advisories(self, soup: BeautifulSoup, base_url: str) -> List[TravelAdvisory]:
        """
        Extract individual advisory pages from the main page.
        
        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of TravelAdvisory objects
        """
        advisories = []
        
        # Look for links to individual country advisory pages
        country_links = soup.find_all('a', href=True)
        
        for link in country_links:
            href = link.get('href', '')
            link_text = self._extract_text(link, '')
            
            # Check if this looks like a country advisory link
            if self._is_country_advisory_link(href, link_text):
                try:
                    # Follow the link and scrape the individual page
                    full_url = urljoin(base_url, href)
                    page_advisories = self._scrape_page(full_url)
                    advisories.extend(page_advisories)
                except Exception as e:
                    self.logger.warning(f"Failed to scrape individual advisory page {href}: {e}")
                    continue
        
        return advisories
    
    def _is_country_advisory_link(self, href: str, link_text: str) -> bool:
        """
        Determine if a link likely points to a country-specific advisory page.
        
        Args:
            href: Link URL
            link_text: Link text content
            
        Returns:
            True if this looks like a country advisory link
        """
        # Look for country-related patterns in URL and text
        country_patterns = [
            r'/travel-advisory/',
            r'/travel-alert/',
            r'/country/',
            r'/travel/',
            r'/advisory/',
            r'/alert/'
        ]
        
        # Check URL patterns
        for pattern in country_patterns:
            if re.search(pattern, href.lower()):
                return True
        
        # Check if link text contains country names or advisory-related terms
        advisory_terms = ['advisory', 'alert', 'warning', 'travel', 'country']
        link_lower = link_text.lower()
        
        for term in advisory_terms:
            if term in link_lower:
                return True
        
        return False
    
    def _normalize_advisory_level(self, level_text: str) -> Optional[str]:
        """
        Normalize advisory level text to standard format.
        
        Args:
            level_text: Raw advisory level text
            
        Returns:
            Normalized advisory level or None
        """
        if not level_text:
            return None
        
        level_lower = level_text.lower().strip()
        
        # Check for exact matches
        for key, value in self.level_mappings.items():
            if key in level_lower:
                return value
        
        # Check for numeric levels
        level_match = re.search(r'level\s*(\d+)', level_lower)
        if level_match:
            level_num = int(level_match.group(1))
            if 1 <= level_num <= 4:
                return f"Level {level_num}"
        
        return level_text.title()  # Return original text if no match found
    
    def _extract_country_code(self, text: str) -> str:
        """
        Enhanced country code extraction for government sites.
        
        Args:
            text: Text that may contain country information
            
        Returns:
            Country code
        """
        if not text:
            return "UNKNOWN"
        
        # Enhanced country mappings for government sites
        enhanced_mappings = {
            # Full country names
            'afghanistan': 'AF', 'albania': 'AL', 'algeria': 'DZ', 'andorra': 'AD',
            'angola': 'AO', 'argentina': 'AR', 'armenia': 'AM', 'australia': 'AU',
            'austria': 'AT', 'azerbaijan': 'AZ', 'bahamas': 'BS', 'bahrain': 'BH',
            'bangladesh': 'BD', 'barbados': 'BB', 'belarus': 'BY', 'belgium': 'BE',
            'belize': 'BZ', 'benin': 'BJ', 'bhutan': 'BT', 'bolivia': 'BO',
            'bosnia and herzegovina': 'BA', 'botswana': 'BW', 'brazil': 'BR',
            'brunei': 'BN', 'bulgaria': 'BG', 'burkina faso': 'BF', 'burundi': 'BI',
            'cambodia': 'KH', 'cameroon': 'CM', 'canada': 'CA', 'cape verde': 'CV',
            'central african republic': 'CF', 'chad': 'TD', 'chile': 'CL', 'china': 'CN',
            'colombia': 'CO', 'comoros': 'KM', 'congo': 'CG', 'costa rica': 'CR',
            'croatia': 'HR', 'cuba': 'CU', 'cyprus': 'CY', 'czech republic': 'CZ',
            'denmark': 'DK', 'djibouti': 'DJ', 'dominica': 'DM', 'dominican republic': 'DO',
            'ecuador': 'EC', 'egypt': 'EG', 'el salvador': 'SV', 'equatorial guinea': 'GQ',
            'eritrea': 'ER', 'estonia': 'EE', 'ethiopia': 'ET', 'fiji': 'FJ',
            'finland': 'FI', 'france': 'FR', 'gabon': 'GA', 'gambia': 'GM',
            'georgia': 'GE', 'germany': 'DE', 'ghana': 'GH', 'greece': 'GR',
            'grenada': 'GD', 'guatemala': 'GT', 'guinea': 'GN', 'guinea-bissau': 'GW',
            'guyana': 'GY', 'haiti': 'HT', 'honduras': 'HN', 'hungary': 'HU',
            'iceland': 'IS', 'india': 'IN', 'indonesia': 'ID', 'iran': 'IR',
            'iraq': 'IQ', 'ireland': 'IE', 'israel': 'IL', 'italy': 'IT',
            'jamaica': 'JM', 'japan': 'JP', 'jordan': 'JO', 'kazakhstan': 'KZ',
            'kenya': 'KE', 'kiribati': 'KI', 'korea, north': 'KP', 'korea, south': 'KR',
            'kuwait': 'KW', 'kyrgyzstan': 'KG', 'laos': 'LA', 'latvia': 'LV',
            'lebanon': 'LB', 'lesotho': 'LS', 'liberia': 'LR', 'libya': 'LY',
            'liechtenstein': 'LI', 'lithuania': 'LT', 'luxembourg': 'LU',
            'macedonia': 'MK', 'madagascar': 'MG', 'malawi': 'MW', 'malaysia': 'MY',
            'maldives': 'MV', 'mali': 'ML', 'malta': 'MT', 'marshall islands': 'MH',
            'mauritania': 'MR', 'mauritius': 'MU', 'mexico': 'MX', 'micronesia': 'FM',
            'moldova': 'MD', 'monaco': 'MC', 'mongolia': 'MN', 'montenegro': 'ME',
            'morocco': 'MA', 'mozambique': 'MZ', 'myanmar': 'MM', 'namibia': 'NA',
            'nauru': 'NR', 'nepal': 'NP', 'netherlands': 'NL', 'new zealand': 'NZ',
            'nicaragua': 'NI', 'niger': 'NE', 'nigeria': 'NG', 'north korea': 'KP',
            'norway': 'NO', 'oman': 'OM', 'pakistan': 'PK', 'palau': 'PW',
            'palestine': 'PS', 'panama': 'PA', 'papua new guinea': 'PG', 'paraguay': 'PY',
            'peru': 'PE', 'philippines': 'PH', 'poland': 'PL', 'portugal': 'PT',
            'qatar': 'QA', 'romania': 'RO', 'russia': 'RU', 'rwanda': 'RW',
            'saint kitts and nevis': 'KN', 'saint lucia': 'LC', 'saint vincent and the grenadines': 'VC',
            'samoa': 'WS', 'san marino': 'SM', 'sao tome and principe': 'ST',
            'saudi arabia': 'SA', 'senegal': 'SN', 'serbia': 'RS', 'seychelles': 'SC',
            'sierra leone': 'SL', 'singapore': 'SG', 'slovakia': 'SK', 'slovenia': 'SI',
            'solomon islands': 'SB', 'somalia': 'SO', 'south africa': 'ZA',
            'south korea': 'KR', 'south sudan': 'SS', 'spain': 'ES', 'sri lanka': 'LK',
            'sudan': 'SD', 'suriname': 'SR', 'swaziland': 'SZ', 'sweden': 'SE',
            'switzerland': 'CH', 'syria': 'SY', 'taiwan': 'TW', 'tajikistan': 'TJ',
            'tanzania': 'TZ', 'thailand': 'TH', 'timor-leste': 'TL', 'togo': 'TG',
            'tonga': 'TO', 'trinidad and tobago': 'TT', 'tunisia': 'TN', 'turkey': 'TR',
            'turkmenistan': 'TM', 'tuvalu': 'TV', 'uganda': 'UG', 'ukraine': 'UA',
            'united arab emirates': 'AE', 'united kingdom': 'GB', 'united states': 'US',
            'uruguay': 'UY', 'uzbekistan': 'UZ', 'vanuatu': 'VU', 'vatican city': 'VA',
            'venezuela': 'VE', 'vietnam': 'VN', 'yemen': 'YE', 'zambia': 'ZM',
            'zimbabwe': 'ZW'
        }
        
        text_lower = text.lower().strip()
        
        # Look for exact country name matches
        for country_name, code in enhanced_mappings.items():
            if country_name in text_lower:
                return code
        
        # Fall back to parent class method
        return super()._extract_country_code(text)
