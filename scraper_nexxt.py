"""Scraper for nexxt-change.org - KfW Business Succession Platform."""

import asyncio
from typing import List, Optional
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import Progress

from scraper_base import BaseScraper
from models import CompanyListing, ScraperConfig

console = Console()


class NexxtChangeScraper(BaseScraper):
    """Scraper for nexxt-change.org - Official KfW platform."""

    @property
    def name(self) -> str:
        return "nexxt-change"

    @property
    def base_url(self) -> str:
        return "https://www.nexxt-change.org"

    @property
    def listings_url(self) -> str:
        return f"{self.base_url}/DE/Unternehmensboerse/unternehmensboerse_node.html"

    async def accept_cookies(self, page: Page):
        """Accept cookie consent if present."""
        try:
            cookie_selectors = [
                'button:has-text("Alle akzeptieren")',
                'button:has-text("Akzeptieren")',
                '.cookie-accept',
                '#cookie-consent-accept',
                'button[id*="accept"]',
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
            console.print(f"[dim]No cookie consent: {e}[/dim]")

    async def scrape_listings(self) -> List[CompanyListing]:
        """Scrape all company listings from nexxt-change."""
        listings = []
        page = await self.create_page()

        try:
            console.print(f"[blue]Navigating to {self.listings_url}[/blue]")
            await page.goto(self.listings_url, wait_until="domcontentloaded")
            await self.accept_cookies(page)

            # Wait for content to load
            await page.wait_for_load_state("networkidle")

            # Try to find and click the search button to load listings
            search_selectors = [
                'button:has-text("Suchen")',
                'input[type="submit"]',
                '.search-button',
                'button[type="submit"]',
            ]

            for selector in search_selectors:
                try:
                    btn = page.locator(selector).first
                    if await btn.is_visible(timeout=2000):
                        await btn.click()
                        await page.wait_for_load_state("networkidle")
                        console.print("[dim]Triggered search[/dim]")
                        break
                except:
                    continue

            page_num = 1
            with Progress() as progress:
                task = progress.add_task(
                    f"[cyan]Scraping {self.name}...", total=self.config.max_pages
                )

                while page_num <= self.config.max_pages:
                    progress.update(task, advance=1, description=f"[cyan]Page {page_num}...")

                    # Extract listing URLs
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

                    # Try next page
                    if not await self._go_to_next_page(page):
                        console.print("[yellow]No more pages[/yellow]")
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
        """Extract listing URLs from current page."""
        urls = []

        selectors = [
            'a[href*="inserat"]',
            'a[href*="angebot"]',
            '.result-item a',
            '.listing a',
            'article a',
            '.search-result a',
            'tr a[href]',
            '.offer-link',
        ]

        for selector in selectors:
            try:
                links = await page.locator(selector).all()
                for link in links:
                    href = await link.get_attribute("href")
                    if href:
                        full_url = href if href.startswith("http") else f"{self.base_url}{href}"
                        if full_url not in urls and "inserat" in full_url.lower():
                            urls.append(full_url)
            except:
                continue

        return urls

    async def _go_to_next_page(self, page: Page) -> bool:
        """Navigate to next page."""
        next_selectors = [
            'a:has-text(">")',
            'a:has-text("Weiter")',
            '.pagination-next',
            'a[rel="next"]',
            '.next-page',
        ]

        for selector in next_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=2000):
                    await btn.click()
                    await page.wait_for_load_state("networkidle")
                    return True
            except:
                continue

        return False

    async def scrape_listing_details(self, page: Page, url: str) -> Optional[CompanyListing]:
        """Scrape details for a single listing."""
        try:
            await page.goto(url, wait_until="networkidle")
            await asyncio.sleep(1)

            listing_id = url.split("/")[-1].split("?")[0] or url.split("/")[-2]

            title = await self._get_text(page, [
                "h1",
                ".detail-title",
                '[class*="title"]',
            ]) or "Unknown"

            industry = await self._get_text(page, [
                'dt:has-text("Branche") + dd',
                '[class*="branche"]',
                '[class*="industry"]',
            ])

            location = await self._get_text(page, [
                'dt:has-text("Region") + dd',
                'dt:has-text("Standort") + dd',
                '[class*="region"]',
            ])

            asking_price = await self._get_text(page, [
                'dt:has-text("Kaufpreis") + dd',
                'dt:has-text("Preis") + dd',
                '[class*="price"]',
            ])

            revenue = await self._get_text(page, [
                'dt:has-text("Umsatz") + dd',
                '[class*="umsatz"]',
            ])

            employees = await self._get_text(page, [
                'dt:has-text("Mitarbeiter") + dd',
                '[class*="mitarbeiter"]',
            ])

            description = await self._get_text(page, [
                '.description',
                '[class*="beschreibung"]',
                '.detail-content p',
            ])

            listing_type = await self._get_text(page, [
                'dt:has-text("Art") + dd',
                '[class*="type"]',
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
                employees=employees,
                description=description,
                listing_type=listing_type,
            )

        except Exception as e:
            console.print(f"[red]Error scraping details: {e}[/red]")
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
