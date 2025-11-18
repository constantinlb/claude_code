"""Data models for company listings."""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime


@dataclass
class CompanyListing:
    """Represents a company listing for sale."""

    # Basic information
    title: str
    listing_id: str
    source: str  # e.g., "DUB", "nexxt-change"
    url: str

    # Company details
    industry: Optional[str] = None
    location: Optional[str] = None
    region: Optional[str] = None
    country: str = "Germany"

    # Financial information
    asking_price: Optional[str] = None
    revenue: Optional[str] = None
    ebit: Optional[str] = None
    profit: Optional[str] = None

    # Company size
    employees: Optional[str] = None
    founding_year: Optional[str] = None

    # Listing details
    description: Optional[str] = None
    reason_for_sale: Optional[str] = None
    listing_type: Optional[str] = None  # "Verkauf", "Nachfolge", etc.

    # Metadata
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class ScraperConfig:
    """Configuration for the scraper."""

    headless: bool = True
    timeout: int = 30000  # milliseconds
    max_pages: int = 10
    delay_between_requests: float = 2.0  # seconds
    output_format: str = "csv"  # csv, json
    output_dir: str = "output"
