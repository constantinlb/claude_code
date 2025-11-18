#!/usr/bin/env python3
"""
Company Listings Scraper for Unternehmensnachfolge

Scrapes company listings for sale from German business succession platforms:
- DUB.de (Deutsche Unternehmensbörse)
- nexxt-change.org (KfW platform)
"""

import argparse
import asyncio
import sys
from typing import List

from rich.console import Console
from rich.panel import Panel

from models import CompanyListing, ScraperConfig
from scraper_dub import DUBScraper
from scraper_nexxt import NexxtChangeScraper
from exporter import DataExporter, print_summary

console = Console()


async def run_scrapers(
    sources: List[str],
    config: ScraperConfig
) -> List[CompanyListing]:
    """Run specified scrapers and collect listings."""
    all_listings = []

    scraper_map = {
        "dub": DUBScraper,
        "nexxt": NexxtChangeScraper,
    }

    for source in sources:
        if source not in scraper_map:
            console.print(f"[yellow]Unknown source: {source}[/yellow]")
            continue

        scraper_class = scraper_map[source]
        scraper = scraper_class(config)

        console.print(Panel(f"[bold blue]Starting {scraper.name} scraper[/bold blue]"))

        try:
            listings = await scraper.run()
            all_listings.extend(listings)
            console.print(f"[green]Collected {len(listings)} listings from {scraper.name}[/green]\n")
        except Exception as e:
            console.print(f"[red]Error with {scraper.name}: {e}[/red]\n")

    return all_listings


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Scrape company listings from German business succession platforms",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Scrape all sources
  python main.py --sources dub            # Only scrape DUB
  python main.py --sources dub nexxt      # Scrape multiple sources
  python main.py --format json            # Export as JSON
  python main.py --max-pages 5            # Limit pages per source
  python main.py --no-headless            # Show browser window
        """
    )

    parser.add_argument(
        "--sources",
        nargs="+",
        default=["dub", "nexxt"],
        choices=["dub", "nexxt"],
        help="Sources to scrape (default: all)"
    )

    parser.add_argument(
        "--format",
        choices=["csv", "json", "excel"],
        default="csv",
        help="Output format (default: csv)"
    )

    parser.add_argument(
        "--output-dir",
        default="output",
        help="Output directory (default: output)"
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum pages to scrape per source (default: 10)"
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Delay between requests in seconds (default: 2.0)"
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30000,
        help="Page timeout in milliseconds (default: 30000)"
    )

    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Show browser window (default: headless)"
    )

    args = parser.parse_args()

    # Banner
    console.print(Panel.fit(
        "[bold green]Company Listings Scraper[/bold green]\n"
        "[dim]Unternehmensnachfolge / Business Succession[/dim]",
        border_style="green"
    ))

    # Create config
    config = ScraperConfig(
        headless=not args.no_headless,
        timeout=args.timeout,
        max_pages=args.max_pages,
        delay_between_requests=args.delay,
        output_format=args.format,
        output_dir=args.output_dir
    )

    # Show configuration
    console.print("\n[bold]Configuration:[/bold]")
    console.print(f"  Sources: {', '.join(args.sources)}")
    console.print(f"  Max pages: {config.max_pages}")
    console.print(f"  Output format: {config.output_format}")
    console.print(f"  Output directory: {config.output_dir}")
    console.print(f"  Headless: {config.headless}")
    console.print()

    # Run scrapers
    try:
        listings = asyncio.run(run_scrapers(args.sources, config))
    except KeyboardInterrupt:
        console.print("\n[yellow]Scraping interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        sys.exit(1)

    # Export results
    if listings:
        exporter = DataExporter(config.output_dir)
        filepath = exporter.export(listings, config.output_format)

        # Print summary
        print_summary(listings)

        console.print(f"\n[bold green]Done! Results saved to: {filepath}[/bold green]")
    else:
        console.print("\n[yellow]No listings were scraped[/yellow]")


if __name__ == "__main__":
    main()
