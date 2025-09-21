# Travel Advisory Scraping Service

A comprehensive service for scraping travel advisories from multiple sources and storing them in a PostgreSQL database using SQLAlchemy models.

## Features

- ✅ **Multi-source scraping**: Support for government and generic travel advisory sources
- ✅ **Database integration**: Seamless integration with PostgreSQL using SQLAlchemy
- ✅ **Duplicate prevention**: Content hashing to prevent duplicate alerts
- ✅ **Source management**: Automatic creation of sources and countries
- ✅ **Error handling**: Comprehensive error handling and logging
- ✅ **Risk level mapping**: Automatic mapping of advisory levels to numeric risk levels
- ✅ **Category detection**: Automatic categorization of advisories
- ✅ **CLI interface**: Command-line interface for easy usage

## Quick Start

### Basic Usage

```python
from app.services.advisory_scraping_service import scrape_travel_advisories

# Define sources to scrape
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

# Scrape and store advisories
results = await scrape_travel_advisories(sources)

# Process results
for result in results:
    print(f"{result.source_name}: {result.advisories_stored} stored, {result.duplicates_skipped} duplicates")
```

### Advanced Usage

```python
from app.services.advisory_scraping_service import AdvisoryScrapingService, ScrapingSource

# Create service instance
service = AdvisoryScrapingService()

# Define sources using ScrapingSource objects
sources = [
    ScrapingSource(
        name="US State Department",
        url="https://travel.state.gov",
        country_code="US",
        source_type="government"
    )
]

# Run scraping
results = await service.scrape_and_store_advisories(sources)

# Get summary
summary = await service.get_scraping_summary()
print(f"Total alerts: {summary['total_alerts']}")
```

## CLI Usage

### Initialize Sources Configuration

```bash
# Create a template sources file
python -m app.cli.advisory_scraper_cli init-sources --template

# Edit the sources.json file with your sources
# Then run scraping
python -m app.cli.advisory_scraper_cli scrape --sources-file sources.json
```

### Basic Commands

```bash
# Scrape with default sources
python -m app.cli.advisory_scraper_cli scrape

# Get database summary
python -m app.cli.advisory_scraper_cli summary

# List recent alerts
python -m app.cli.advisory_scraper_cli list-alerts

# Add a new source
python -m app.cli.advisory_scraper_cli add-source --name "My Source" --url "https://example.com" --country-code "US"
```

## Data Models

### Alert Model
- `id`: Primary key
- `title`: Advisory title
- `description`: Advisory description
- `country_id`: Foreign key to Country
- `source_id`: Foreign key to Source
- `risk_level`: Numeric risk level (1-5)
- `categories`: Array of categories (safety, health, legal, visa, etc.)
- `raw_content`: Content hash for duplicate detection

### Source Model
- `id`: Primary key
- `name`: Source name
- `url`: Source URL
- `country_id`: Foreign key to Country
- `source_type`: Type (government, generic, etc.)
- `is_active`: Whether source is active
- `last_scraped`: Last scraping timestamp

### Country Model
- `id`: Primary key
- `code`: ISO country code (e.g., "US", "NP")
- `name`: Country name
- `region`: Geographic region

## Configuration

### Source Types

- `government`: Uses GovernmentAdvisoryScraper with enhanced parsing
- `generic`: Uses basic TravelAdvisoryScraper

### Risk Level Mapping

The service automatically maps advisory levels to numeric risk levels:

- Level 1 / Exercise Normal Precautions → 1
- Level 2 / Exercise Increased Caution → 2
- Level 3 / Reconsider Travel → 3
- Level 4 / Do Not Travel → 4
- Do Not Travel (critical) → 5

### Category Detection

The service automatically categorizes advisories based on content:

- `safety`: Safety, security, crime, violence, terrorism
- `health`: Health, medical, disease, vaccination, COVID
- `legal`: Legal, law, arrest, detention, court
- `visa`: Visa, immigration, entry, border, passport
- `travel`: Travel, flight, transportation, airport
- `political`: Political, demonstration, protest, election

## Error Handling

The service includes comprehensive error handling:

- Network timeouts and connection errors
- Parsing errors and malformed HTML
- Database connection issues
- Duplicate detection failures

All errors are logged and included in the results for debugging.

## Database Integration

The service integrates with your existing database structure:

1. **Source Management**: Automatically creates sources if they don't exist
2. **Country Management**: Creates countries with proper ISO codes and regions
3. **Duplicate Prevention**: Uses content hashing to prevent duplicate alerts
4. **Relationship Management**: Properly links alerts to sources and countries

## Performance

- **Async Operations**: All database operations are asynchronous
- **Connection Pooling**: Uses SQLAlchemy connection pooling
- **Batch Processing**: Processes multiple sources efficiently
- **Duplicate Skipping**: Fast duplicate detection using content hashes

## Monitoring

The service provides comprehensive monitoring:

- Detailed logging of all operations
- Performance metrics (duration, success rates)
- Error tracking and reporting
- Database health monitoring

## Examples

See the following files for complete examples:

- `example_usage.py`: Basic usage example
- `app/cli/advisory_scraper_cli.py`: CLI usage examples
- `app/scrapers/integration_example.py`: Integration examples

## Dependencies

- SQLAlchemy (async)
- PostgreSQL driver (asyncpg)
- BeautifulSoup4
- Requests
- Click (for CLI)
- Standard library modules

## License

Part of the Travel Alert System project.
