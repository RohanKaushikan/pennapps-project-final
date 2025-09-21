# Travel Advisory Scraper

A clean, reusable Python scraper class for travel advisories that can handle various government and travel advisory sources. Includes comprehensive error handling, retries, logging, and type hints.

## Features

- ✅ **Generic Scraping**: Works with any travel advisory website
- ✅ **Government-Specific**: Specialized parsing for government sites
- ✅ **Error Handling**: Comprehensive error handling with retries
- ✅ **Logging**: Built-in logging for debugging and monitoring
- ✅ **Type Hints**: Complete type annotations throughout
- ✅ **Flexible**: Customizable selectors and parsing logic
- ✅ **Robust**: Handles network issues, parsing errors, and edge cases

## Quick Start

### Basic Usage

```python
from app.scrapers.travel_advisory_scraper import TravelAdvisoryScraper

# Create a scraper for any travel advisory site
scraper = TravelAdvisoryScraper(
    source_url="https://travel-advisory-site.com",
    source_name="Travel Advisory Site",
    timeout=30,
    max_retries=3
)

# Scrape advisories
advisories = scraper.scrape()

# Process results
for advisory in advisories:
    print(f"Alert: {advisory.title} for {advisory.country_code}")
    print(f"Level: {advisory.advisory_level}")
    print(f"Description: {advisory.description}")
```

### Government Sites

```python
from app.scrapers.government_advisory_scraper import GovernmentAdvisoryScraper

# Create a government-specific scraper
gov_scraper = GovernmentAdvisoryScraper(
    source_url="https://travel.state.gov",
    source_name="US State Department",
    timeout=30,
    max_retries=3
)

# Scrape government advisories
advisories = gov_scraper.scrape()
```

### Multiple URLs

```python
# Scrape multiple URLs at once
urls = [
    "https://site1.com/advisories",
    "https://site2.com/alerts",
    "https://site3.com/warnings"
]
all_advisories = scraper.scrape_multiple_urls(urls)
```

### Error Handling

```python
from app.scrapers.travel_advisory_scraper import ScrapingError

try:
    advisories = scraper.scrape()
    print(f"Successfully scraped {len(advisories)} advisories")
except ScrapingError as e:
    print(f"Scraping failed: {e}")
    # Handle the error appropriately
```

## Data Structure

The scraper returns `TravelAdvisory` objects with the following structure:

```python
@dataclass
class TravelAdvisory:
    title: str                    # Advisory title
    description: str              # Advisory description
    country_code: str             # ISO country code (e.g., "US", "NP")
    source_name: str              # Source name
    source_url: str               # Source URL
    created_at: datetime          # Creation timestamp
    advisory_level: Optional[str] # Advisory level (e.g., "Level 2")
    region: Optional[str]         # Geographic region
    url: Optional[str]            # Advisory URL
```

## Configuration Options

### TravelAdvisoryScraper Parameters

- `source_url`: Base URL of the travel advisory source
- `source_name`: Human-readable name of the source
- `timeout`: Request timeout in seconds (default: 30)
- `max_retries`: Maximum number of retry attempts (default: 3)
- `retry_delay`: Delay between retries in seconds (default: 1.0)
- `user_agent`: Custom user agent string
- `logger`: Custom logger instance

### GovernmentAdvisoryScraper

Extends `TravelAdvisoryScraper` with:
- Enhanced country code extraction
- Government-specific advisory level normalization
- Specialized parsing for government site structures

## Customization

### Custom Selectors

You can customize the CSS selectors used for parsing:

```python
scraper = TravelAdvisoryScraper(
    source_url="https://example.com",
    source_name="Example Site"
)

# Customize selectors
scraper.selectors['title'] = ['h1', 'h2', '.custom-title']
scraper.selectors['description'] = ['.custom-description', 'p']
```

### Custom Parsing

Override parsing methods for specific sites:

```python
class CustomScraper(TravelAdvisoryScraper):
    def _extract_advisories_from_soup(self, soup, base_url):
        # Custom parsing logic
        advisories = []
        # ... your custom logic here
        return advisories
```

## Logging

The scraper includes comprehensive logging:

```python
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('MyScraper')

# Use custom logger
scraper = TravelAdvisoryScraper(
    source_url="https://example.com",
    source_name="Example Site",
    logger=logger
)
```

## Error Handling

The scraper handles various error conditions:

- **Network errors**: Automatic retries with exponential backoff
- **HTTP errors**: Proper status code handling
- **Parsing errors**: Graceful fallbacks and error logging
- **Invalid HTML**: Robust parsing with BeautifulSoup
- **Missing data**: Default values and optional fields

## Performance

- **Session reuse**: HTTP session for connection pooling
- **Retry strategy**: Configurable retry with exponential backoff
- **Timeout handling**: Prevents hanging requests
- **Memory efficient**: Processes data incrementally

## Examples

### Filter High-Risk Advisories

```python
advisories = scraper.scrape()
high_risk = [adv for adv in advisories 
             if adv.advisory_level in ["Level 3", "Level 4"]]
```

### Group by Country

```python
country_groups = {}
for advisory in advisories:
    country = advisory.country_code
    if country not in country_groups:
        country_groups[country] = []
    country_groups[country].append(advisory)
```

### Export to JSON

```python
import json
from datetime import datetime

def advisory_to_dict(advisory):
    return {
        'title': advisory.title,
        'description': advisory.description,
        'country_code': advisory.country_code,
        'advisory_level': advisory.advisory_level,
        'created_at': advisory.created_at.isoformat(),
        'source': advisory.source_name
    }

advisories = scraper.scrape()
data = [advisory_to_dict(adv) for adv in advisories]
json.dump(data, open('advisories.json', 'w'), indent=2)
```

## Dependencies

- `requests`: HTTP requests
- `beautifulsoup4`: HTML parsing
- `urllib3`: HTTP utilities
- Standard library modules: `datetime`, `logging`, `typing`, `re`

## License

This scraper is part of the Travel Alert System project.
