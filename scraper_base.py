"""Base scraper class with common functionality."""

import asyncio
from abc import ABC, abstractmethod
from typing import List, Optional
from playwright.async_api import async_playwright, Browser, Page
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from models import CompanyListing, ScraperConfig

console = Console()


class BaseScraper(ABC):
    """Base class for all scrapers."""

    def __init__(self, config: ScraperConfig):
        self.config = config
        self.browser: Optional[Browser] = None
        self.listings: List[CompanyListing] = []

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the scraper/platform."""
        pass

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Base URL of the platform."""
        pass

    async def start(self):
        """Start the browser."""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.config.headless
        )
        console.print(f"[green]Started browser for {self.name}[/green]")

    async def stop(self):
        """Stop the browser."""
        if self.browser:
            await self.browser.close()
            console.print(f"[yellow]Closed browser for {self.name}[/yellow]")

    async def create_page(self) -> Page:
        """Create a new page with common settings."""
        if not self.browser:
            raise RuntimeError("Browser not started")

        context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="de-DE"
        )
        page = await context.new_page()
        page.set_default_timeout(self.config.timeout)
        return page

    @abstractmethod
    async def scrape_listings(self) -> List[CompanyListing]:
        """Scrape company listings from the platform."""
        pass

    @abstractmethod
    async def scrape_listing_details(self, page: Page, url: str) -> Optional[CompanyListing]:
        """Scrape details for a single listing."""
        pass

    async def run(self) -> List[CompanyListing]:
        """Run the scraper."""
        try:
            await self.start()
            self.listings = await self.scrape_listings()
            return self.listings
        finally:
            await self.stop()

    async def delay(self):
        """Add delay between requests."""
        await asyncio.sleep(self.config.delay_between_requests)
