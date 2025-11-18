"""Scraper for Deutsche Unternehmensbörse (DUB.de)."""

import asyncio
import re
from typing import List, Optional
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import Progress

from scraper_base import BaseScraper
from models import CompanyListing, ScraperConfig

console = Console()


class DUBScraper(BaseScraper):
    """Scraper for DUB.de - Deutsche Unternehmensbörse."""

    @property
    def name(self) -> str:
        return "DUB.de"

    @property
    def base_url(self) -> str:
        return "https://www.dub.de"

    @property
    def listings_url(self) -> str:
        return f"{self.base_url}/unternehmensboerse/"

    async def accept_cookies(self, page: Page):
        """Accept cookie consent if present."""
        try:
            # Common cookie consent button selectors
            cookie_selectors = [
                'button[id*="accept"]',
                'button[class*="accept"]',
                'button:has-text("Akzeptieren")',
                'button:has-text("Alle akzeptieren")',
                'button:has-text("Accept")',
                '[data-testid="cookie-accept"]',
                '.cookie-consent-accept',
            ]

            for selector in cookie_selectors:
                try:
                    button = page.locator(selector).first
                    if await button.is_visible(timeout=2000):
                        await button.click()
                        console.print("[dim]Accepted cookies[/dim]")
                        await asyncio.sleep(1)
                        return
                except:
                    continue
        except Exception as e:
            console.print(f"[dim]No cookie consent found or error: {e}[/dim]")

    async def scrape_listings(self) -> List[CompanyListing]:
        """Scrape all company listings from DUB."""
        listings = []
        page = await self.create_page()

        try:
            console.print(f"[blue]Navigating to {self.listings_url}[/blue]")
            await page.goto(self.listings_url, wait_until="networkidle")
            await self.accept_cookies(page)

            # Wait for listings to load
            await page.wait_for_load_state("networkidle")

            page_num = 1
            with Progress() as progress:
                task = progress.add_task(
                    f"[cyan]Scraping {self.name}...", total=self.config.max_pages
                )

                while page_num <= self.config.max_pages:
                    progress.update(task, advance=1, description=f"[cyan]Page {page_num}...")

                    # Extract listing URLs from current page
                    listing_urls = await self._extract_listing_urls(page)

                    if not listing_urls:
                        console.print(f"[yellow]No listings found on page {page_num}[/yellow]")
                        break

                    console.print(f"[green]Found {len(listing_urls)} listings on page {page_num}[/green]")

                    # Scrape each listing
                    for url in listing_urls:
                        try:
                            listing = await self.scrape_listing_details(page, url)
                            if listing:
                                listings.append(listing)
                                console.print(f"[dim]Scraped: {listing.title[:50]}...[/dim]")
                        except Exception as e:
                            console.print(f"[red]Error scraping {url}: {e}[/red]")

                        await self.delay()

                    # Try to go to next page
                    if not await self._go_to_next_page(page):
                        console.print("[yellow]No more pages available[/yellow]")
                        break

                    page_num += 1
                    await self.delay()

        except PlaywrightTimeout:
            console.print("[red]Timeout while loading page[/red]")
        except Exception as e:
            console.print(f"[red]Error during scraping: {e}[/red]")
        finally:
            await page.close()

        return listings

    async def _extract_listing_urls(self, page: Page) -> List[str]:
        """Extract listing URLs from the current page."""
        urls = []

        # Try different selectors for listing links
        selectors = [
            'a[href*="/unternehmensboerse/"][href*="/inserat"]',
            'a[href*="/angebot/"]',
            '.listing-item a',
            '.company-listing a',
            'article a[href*="unternehmensboerse"]',
            '.search-result a',
            '[class*="listing"] a[href]',
            '[class*="result"] a[href]',
        ]

        for selector in selectors:
            try:
                links = await page.locator(selector).all()
                for link in links:
                    href = await link.get_attribute("href")
                    if href:
                        full_url = href if href.startswith("http") else f"{self.base_url}{href}"
                        if full_url not in urls:
                            urls.append(full_url)
            except:
                continue

        return urls

    async def _go_to_next_page(self, page: Page) -> bool:
        """Navigate to the next page of results."""
        next_selectors = [
            'a[rel="next"]',
            'button[aria-label="Next"]',
            '.pagination-next',
            'a:has-text("Weiter")',
            'a:has-text(">")',
            'button:has-text("Weiter")',
            '.next-page',
            '[class*="pagination"] a:last-child',
        ]

        for selector in next_selectors:
            try:
                next_btn = page.locator(selector).first
                if await next_btn.is_visible(timeout=2000):
                    await next_btn.click()
                    await page.wait_for_load_state("networkidle")
                    return True
            except:
                continue

        return False

    async def scrape_listing_details(self, page: Page, url: str) -> Optional[CompanyListing]:
        """Scrape details for a single listing."""
        try:
            await page.goto(url, wait_until="networkidle")
            await asyncio.sleep(1)  # Let dynamic content load

            # Extract listing ID from URL
            listing_id = url.split("/")[-1].split("?")[0] or url.split("/")[-2]

            # Extract title
            title = await self._get_text(page, [
                "h1",
                ".listing-title",
                ".company-name",
                '[class*="title"]',
            ]) or "Unknown"

            # Extract industry
            industry = await self._get_text(page, [
                '[class*="industry"]',
                '[class*="branche"]',
                'dt:has-text("Branche") + dd',
                'span:has-text("Branche") + span',
            ])

            # Extract location
            location = await self._get_text(page, [
                '[class*="location"]',
                '[class*="standort"]',
                'dt:has-text("Standort") + dd',
                'dt:has-text("Region") + dd',
            ])

            # Extract asking price
            asking_price = await self._get_text(page, [
                '[class*="price"]',
                '[class*="preis"]',
                'dt:has-text("Kaufpreis") + dd',
                'dt:has-text("Preis") + dd',
            ])

            # Extract revenue
            revenue = await self._get_text(page, [
                '[class*="revenue"]',
                '[class*="umsatz"]',
                'dt:has-text("Umsatz") + dd',
            ])

            # Extract EBIT
            ebit = await self._get_text(page, [
                '[class*="ebit"]',
                'dt:has-text("EBIT") + dd',
            ])

            # Extract employees
            employees = await self._get_text(page, [
                '[class*="employees"]',
                '[class*="mitarbeiter"]',
                'dt:has-text("Mitarbeiter") + dd',
            ])

            # Extract description
            description = await self._get_text(page, [
                '.description',
                '.listing-description',
                '[class*="beschreibung"]',
                'article p',
                '.content p',
            ])

            # Extract reason for sale
            reason = await self._get_text(page, [
                '[class*="reason"]',
                'dt:has-text("Grund") + dd',
                'dt:has-text("Verkaufsgrund") + dd',
            ])

            return CompanyListing(
                title=title,
                listing_id=listing_id,
                source=self.name,
                url=url,
                industry=industry,
                location=location,
                asking_price=asking_price,
                revenue=revenue,
                ebit=ebit,
                employees=employees,
                description=description,
                reason_for_sale=reason,
            )

        except Exception as e:
            console.print(f"[red]Error scraping listing details: {e}[/red]")
            return None

    async def _get_text(self, page: Page, selectors: List[str]) -> Optional[str]:
        """Try to get text from multiple selectors."""
        for selector in selectors:
            try:
                element = page.locator(selector).first
                if await element.is_visible(timeout=1000):
                    text = await element.text_content()
                    if text:
                        return text.strip()
            except:
                continue
        return None
