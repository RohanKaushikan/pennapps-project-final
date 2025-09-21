#!/usr/bin/env python3
"""
CLI for Travel Advisory Scraping Service

Command-line interface for running the travel advisory scraping service.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

import click
from sqlalchemy.ext.asyncio import AsyncSession

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.database import db_manager
from services.advisory_scraping_service import (
    AdvisoryScrapingService, 
    ScrapingSource, 
    scrape_travel_advisories
)


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def cli(verbose: bool):
    """Travel Advisory Scraping CLI"""
    # Set up logging
    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


@cli.command()
@click.option('--sources-file', '-f', type=click.Path(exists=True), 
              help='JSON file containing sources to scrape')
@click.option('--output-format', '-o', type=click.Choice(['json', 'table', 'summary']), 
              default='summary', help='Output format')
def scrape(sources_file: str, output_format: str):
    """Scrape travel advisories from configured sources"""
    
    # Load sources from file or use default
    if sources_file:
        with open(sources_file, 'r') as f:
            sources = json.load(f)
    else:
        # Default sources for testing
        sources = [
            {
                "name": "US State Department",
                "url": "https://travel.state.gov",
                "country_code": "US",
                "source_type": "government"
            },
            {
                "name": "Test Source",
                "url": "https://httpbin.org/html",
                "country_code": "US",
                "source_type": "generic"
            }
        ]
    
    click.echo(f"🚀 Starting scraping of {len(sources)} sources...")
    
    async def run_scraping():
        try:
            results = await scrape_travel_advisories(sources)
            
            if output_format == 'json':
                # Output as JSON
                output_data = []
                for result in results:
                    output_data.append({
                        'source_name': result.source_name,
                        'success': result.success,
                        'advisories_scraped': result.advisories_scraped,
                        'advisories_stored': result.advisories_stored,
                        'duplicates_skipped': result.duplicates_skipped,
                        'errors': result.errors,
                        'duration_seconds': result.duration_seconds
                    })
                click.echo(json.dumps(output_data, indent=2))
            
            elif output_format == 'table':
                # Output as table
                click.echo("\n📊 Scraping Results:")
                click.echo("-" * 80)
                click.echo(f"{'Source':<25} {'Status':<10} {'Scraped':<8} {'Stored':<8} {'Duplicates':<10}")
                click.echo("-" * 80)
                
                for result in results:
                    status = "✅ Success" if result.success else "❌ Failed"
                    click.echo(
                        f"{result.source_name:<25} {status:<10} "
                        f"{result.advisories_scraped:<8} {result.advisories_stored:<8} "
                        f"{result.duplicates_skipped:<10}"
                    )
            
            else:  # summary
                # Output as summary
                total_stored = sum(r.advisories_stored for r in results)
                total_duplicates = sum(r.duplicates_skipped for r in results)
                successful_sources = sum(1 for r in results if r.success)
                
                click.echo(f"\n✅ Scraping completed!")
                click.echo(f"📊 Summary:")
                click.echo(f"  Successful sources: {successful_sources}/{len(sources)}")
                click.echo(f"  Total advisories stored: {total_stored}")
                click.echo(f"  Total duplicates skipped: {total_duplicates}")
                
                # Show individual results
                for result in results:
                    status = "✅" if result.success else "❌"
                    click.echo(f"  {status} {result.source_name}: {result.advisories_stored} stored, {result.duplicates_skipped} duplicates")
        
        except Exception as e:
            click.echo(f"❌ Scraping failed: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(run_scraping())


@cli.command()
def summary():
    """Get summary of current database state"""
    
    async def get_summary():
        try:
            service = AdvisoryScrapingService()
            summary_data = await service.get_scraping_summary()
            
            click.echo("📊 Database Summary:")
            click.echo(f"  Total alerts: {summary_data['total_alerts']}")
            click.echo(f"  Total sources: {summary_data['total_sources']}")
            click.echo(f"  Sources by type:")
            for source_type, count in summary_data['sources_by_type'].items():
                click.echo(f"    {source_type}: {count}")
            click.echo(f"  Last updated: {summary_data['last_updated']}")
        
        except Exception as e:
            click.echo(f"❌ Failed to get summary: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(get_summary())


@cli.command()
@click.option('--country-code', '-c', help='Filter by country code')
@click.option('--limit', '-l', type=int, default=10, help='Limit number of results')
def list_alerts(country_code: str, limit: int):
    """List recent alerts from the database"""
    
    async def list_recent_alerts():
        try:
            async with db_manager.get_session() as session:
                from models.alert import Alert
                from models.source import Source
                from models.country import Country
                from sqlalchemy import select
                
                # Build query
                stmt = select(Alert).join(Source).join(Country)
                
                if country_code:
                    stmt = stmt.where(Country.code == country_code.upper())
                
                stmt = stmt.order_by(Alert.id.desc()).limit(limit)
                
                result = await session.execute(stmt)
                alerts = result.scalars().all()
                
                if not alerts:
                    click.echo("No alerts found.")
                    return
                
                click.echo(f"📋 Recent Alerts (limit: {limit}):")
                click.echo("-" * 100)
                
                for alert in alerts:
                    click.echo(f"ID: {alert.id}")
                    click.echo(f"Title: {alert.title}")
                    click.echo(f"Country: {alert.country.code}")
                    click.echo(f"Source: {alert.source.name}")
                    click.echo(f"Risk Level: {alert.risk_level}")
                    click.echo(f"Categories: {', '.join(alert.categories)}")
                    click.echo("-" * 100)
        
        except Exception as e:
            click.echo(f"❌ Failed to list alerts: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(list_recent_alerts())


@cli.command()
@click.option('--name', required=True, help='Source name')
@click.option('--url', required=True, help='Source URL')
@click.option('--country-code', '-c', required=True, help='Country code')
@click.option('--source-type', '-t', default='generic', 
              type=click.Choice(['generic', 'government']), help='Source type')
def add_source(name: str, url: str, country_code: str, source_type: str):
    """Add a new source to the database"""
    
    async def add_new_source():
        try:
            service = AdvisoryScrapingService()
            source = ScrapingSource(
                name=name,
                url=url,
                country_code=country_code,
                source_type=source_type
            )
            
            source_record = await service._get_or_create_source(source)
            
            click.echo(f"✅ Source added successfully!")
            click.echo(f"  ID: {source_record.id}")
            click.echo(f"  Name: {source_record.name}")
            click.echo(f"  URL: {source_record.url}")
            click.echo(f"  Type: {source_record.source_type}")
        
        except Exception as e:
            click.echo(f"❌ Failed to add source: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(add_new_source())


@cli.command()
@click.option('--template', '-t', is_flag=True, help='Create a template sources file')
@click.option('--output', '-o', default='sources.json', help='Output file name')
def init_sources(template: bool, output: str):
    """Initialize sources configuration"""
    
    if template:
        # Create template sources file
        template_sources = [
            {
                "name": "US State Department",
                "url": "https://travel.state.gov",
                "country_code": "US",
                "source_type": "government"
            },
            {
                "name": "UK Foreign Office",
                "url": "https://www.gov.uk/foreign-travel-advice",
                "country_code": "GB",
                "source_type": "government"
            },
            {
                "name": "Canada Travel Advisory",
                "url": "https://travel.gc.ca",
                "country_code": "CA",
                "source_type": "government"
            },
            {
                "name": "Example Generic Source",
                "url": "https://example-travel-advisory.com",
                "country_code": "US",
                "source_type": "generic"
            }
        ]
        
        with open(output, 'w') as f:
            json.dump(template_sources, f, indent=2)
        
        click.echo(f"✅ Template sources file created: {output}")
        click.echo("Edit the file to add your sources, then use:")
        click.echo(f"  python -m app.cli.advisory_scraper_cli scrape --sources-file {output}")
    
    else:
        click.echo("Use --template flag to create a template sources file")


if __name__ == '__main__':
    cli()
