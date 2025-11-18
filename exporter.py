"""Data export functionality for scraped listings."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd
from rich.console import Console

from models import CompanyListing

console = Console()


class DataExporter:
    """Export scraped data to various formats."""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def export(self, listings: List[CompanyListing], format: str = "csv") -> str:
        """Export listings to specified format."""
        if not listings:
            console.print("[yellow]No listings to export[/yellow]")
            return ""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if format.lower() == "csv":
            return self._export_csv(listings, timestamp)
        elif format.lower() == "json":
            return self._export_json(listings, timestamp)
        elif format.lower() == "excel":
            return self._export_excel(listings, timestamp)
        else:
            console.print(f"[red]Unknown format: {format}[/red]")
            return ""

    def _export_csv(self, listings: List[CompanyListing], timestamp: str) -> str:
        """Export to CSV file."""
        filepath = self.output_dir / f"listings_{timestamp}.csv"

        data = [listing.to_dict() for listing in listings]
        df = pd.DataFrame(data)

        # Reorder columns for better readability
        column_order = [
            "title", "source", "listing_id", "url",
            "industry", "location", "region", "country",
            "asking_price", "revenue", "ebit", "profit",
            "employees", "founding_year",
            "description", "reason_for_sale", "listing_type",
            "scraped_at"
        ]
        df = df.reindex(columns=[c for c in column_order if c in df.columns])

        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        console.print(f"[green]Exported {len(listings)} listings to {filepath}[/green]")
        return str(filepath)

    def _export_json(self, listings: List[CompanyListing], timestamp: str) -> str:
        """Export to JSON file."""
        filepath = self.output_dir / f"listings_{timestamp}.json"

        data = [listing.to_dict() for listing in listings]

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        console.print(f"[green]Exported {len(listings)} listings to {filepath}[/green]")
        return str(filepath)

    def _export_excel(self, listings: List[CompanyListing], timestamp: str) -> str:
        """Export to Excel file."""
        filepath = self.output_dir / f"listings_{timestamp}.xlsx"

        data = [listing.to_dict() for listing in listings]
        df = pd.DataFrame(data)

        # Reorder columns
        column_order = [
            "title", "source", "listing_id", "url",
            "industry", "location", "region", "country",
            "asking_price", "revenue", "ebit", "profit",
            "employees", "founding_year",
            "description", "reason_for_sale", "listing_type",
            "scraped_at"
        ]
        df = df.reindex(columns=[c for c in column_order if c in df.columns])

        df.to_excel(filepath, index=False, engine="openpyxl")
        console.print(f"[green]Exported {len(listings)} listings to {filepath}[/green]")
        return str(filepath)


def print_summary(listings: List[CompanyListing]):
    """Print a summary of scraped listings."""
    if not listings:
        console.print("[yellow]No listings to summarize[/yellow]")
        return

    console.print("\n[bold]Scraping Summary[/bold]")
    console.print(f"Total listings: {len(listings)}")

    # Group by source
    sources = {}
    for listing in listings:
        sources[listing.source] = sources.get(listing.source, 0) + 1

    console.print("\nBy source:")
    for source, count in sources.items():
        console.print(f"  {source}: {count}")

    # Group by industry
    industries = {}
    for listing in listings:
        if listing.industry:
            industries[listing.industry] = industries.get(listing.industry, 0) + 1

    if industries:
        console.print("\nTop industries:")
        sorted_industries = sorted(industries.items(), key=lambda x: x[1], reverse=True)[:5]
        for industry, count in sorted_industries:
            console.print(f"  {industry}: {count}")

    # Group by location
    locations = {}
    for listing in listings:
        if listing.location:
            locations[listing.location] = locations.get(listing.location, 0) + 1

    if locations:
        console.print("\nTop locations:")
        sorted_locations = sorted(locations.items(), key=lambda x: x[1], reverse=True)[:5]
        for location, count in sorted_locations:
            console.print(f"  {location}: {count}")
