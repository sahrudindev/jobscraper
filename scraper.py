"""
Data Engineer Job Scraper for Indonesian Job Portals
Scrapes jobs from Jobstreet, Glints, and LinkedIn
"""

import asyncio
import json
import random
import re
import os
import time
from datetime import datetime, timedelta
from typing import Optional
from dateutil.relativedelta import relativedelta
from playwright.async_api import async_playwright, Page, Browser, TimeoutError as PlaywrightTimeout

# ============================================================================
# CONFIGURATION
# ============================================================================

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
]

JOBS_PER_SITE = 10
OUTPUT_FILE = "data/jobs_data.json"

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_random_user_agent() -> str:
    """Return a random user agent string."""
    return random.choice(USER_AGENTS)


async def random_delay(min_sec: float = 2.0, max_sec: float = 5.0):
    """Add a random delay to avoid detection."""
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)


def parse_relative_date(date_str: str) -> str:
    """
    Convert relative date strings to ISO format.
    Examples: "2 days ago", "1 week ago", "Just now", "Baru saja"
    """
    if not date_str:
        return datetime.now().strftime("%Y-%m-%d")
    
    date_str_lower = date_str.lower().strip()
    today = datetime.now()
    
    # Handle Indonesian and English relative dates
    patterns = [
        (r'just now|baru saja|baru', timedelta(hours=0)),
        (r'(\d+)\s*(?:jam|hour|hours?)\s*(?:ago|lalu|yang lalu)?', lambda m: timedelta(hours=int(m.group(1)))),
        (r'(\d+)\s*(?:hari|day|days?)\s*(?:ago|lalu|yang lalu)?', lambda m: timedelta(days=int(m.group(1)))),
        (r'(\d+)\s*(?:minggu|week|weeks?)\s*(?:ago|lalu|yang lalu)?', lambda m: timedelta(weeks=int(m.group(1)))),
        (r'(\d+)\s*(?:bulan|month|months?)\s*(?:ago|lalu|yang lalu)?', lambda m: relativedelta(months=int(m.group(1)))),
        (r'yesterday|kemarin', timedelta(days=1)),
        (r'today|hari ini', timedelta(days=0)),
    ]
    
    for pattern, delta in patterns:
        match = re.search(pattern, date_str_lower)
        if match:
            if callable(delta):
                actual_delta = delta(match)
            else:
                actual_delta = delta
            result_date = today - actual_delta
            return result_date.strftime("%Y-%m-%d")
    
    # Try to parse as a date directly
    try:
        from dateutil.parser import parse as date_parse
        parsed = date_parse(date_str, fuzzy=True, dayfirst=True)
        return parsed.strftime("%Y-%m-%d")
    except:
        pass
    
    # Return today's date if parsing fails
    return today.strftime("%Y-%m-%d")


def parse_description(full_text: str) -> dict:
    """
    Split job description into responsibilities and qualifications.
    Uses keyword-based detection for section boundaries.
    """
    if not full_text:
        return {"responsibilities": "", "qualifications": ""}
    
    # Keywords indicating responsibilities section
    resp_keywords = [
        r"job description[:\s]*",
        r"tanggung jawab[:\s]*",
        r"what you will do[:\s]*",
        r"responsibilities[:\s]*",
        r"tugas[:\s]*",
        r"deskripsi pekerjaan[:\s]*",
        r"your role[:\s]*",
        r"key responsibilities[:\s]*",
        r"job duties[:\s]*",
    ]
    
    # Keywords indicating qualifications section
    qual_keywords = [
        r"requirements[:\s]*",
        r"kualifikasi[:\s]*",
        r"skills[:\s]*",
        r"minimum qualifications[:\s]*",
        r"persyaratan[:\s]*",
        r"what we[']?re looking for[:\s]*",
        r"qualifications[:\s]*",
        r"must have[:\s]*",
        r"you should have[:\s]*",
        r"ideal candidate[:\s]*",
    ]
    
    text_lower = full_text.lower()
    
    # Find section boundaries
    resp_start = -1
    qual_start = -1
    
    for pattern in resp_keywords:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            if resp_start == -1 or match.start() < resp_start:
                resp_start = match.end()
    
    for pattern in qual_keywords:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            if qual_start == -1 or match.start() > resp_start:
                qual_start = match.start()
                break
    
    # Extract sections
    if resp_start >= 0 and qual_start > resp_start:
        responsibilities = full_text[resp_start:qual_start].strip()
        qualifications = full_text[qual_start:].strip()
        # Clean up the qualifications header
        for pattern in qual_keywords:
            qualifications = re.sub(pattern, "", qualifications, flags=re.IGNORECASE).strip()
    elif qual_start >= 0:
        responsibilities = full_text[:qual_start].strip()
        qualifications = full_text[qual_start:].strip()
        for pattern in qual_keywords:
            qualifications = re.sub(pattern, "", qualifications, flags=re.IGNORECASE).strip()
    else:
        # Could not split, return full text in both
        responsibilities = full_text.strip()
        qualifications = ""
    
    return {
        "responsibilities": responsibilities,
        "qualifications": qualifications
    }


# ============================================================================
# JOBSTREET SCRAPER (Optimized Version)
# ============================================================================

async def scrape_jobstreet(browser: Browser) -> list:
    """Scrape Data Engineer jobs from Jobstreet Indonesia using JavaScript extraction."""
    jobs = []
    print("\n" + "="*60)
    print("🔍 SCRAPING JOBSTREET INDONESIA")
    print("="*60)
    
    try:
        context = await browser.new_context(
            user_agent=get_random_user_agent(),
            viewport={'width': 1366, 'height': 900},
            locale='id-ID'
        )
        page = await context.new_page()
        
        # Navigate to search results sorted by date with 7-day filter
        url = "https://id.jobstreet.com/data-engineer-jobs?sortmode=ListedDate&daterange=7"
        print(f"📡 Navigating to: {url}")
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=60000)
        except PlaywrightTimeout:
            print("   ⚠️ Timeout, continuing...")
        
        await random_delay(4, 6)
        
        # Scroll to load content
        print("   Scrolling to load all content...")
        for _ in range(5):
            await page.keyboard.press("End")
            await asyncio.sleep(0.8)
        await page.keyboard.press("Home")
        await asyncio.sleep(2)
        
        # Extract jobs using JavaScript (more reliable)
        print("   Extracting job listings...")
        
        job_data = await page.evaluate("""
            () => {
                const results = [];
                
                document.querySelectorAll('article').forEach((article) => {
                    const titleElem = article.querySelector('a[id^="job-title-"]') || 
                                      article.querySelector('a[data-testid="job-card-title"]');
                    if (!titleElem) return;
                    
                    const companyElem = article.querySelector('a[aria-label^="Jobs at "]') ||
                                        article.querySelector('a[data-testid="company-name"]') ||
                                        article.querySelector('span[data-testid="company-name"]');
                    
                    const articleText = article.innerText;
                    const dateMatch = articleText.match(/Listed (\\d+ \\w+ ago)/i) ||
                                     articleText.match(/(\\d+ hari lalu)/i);
                    
                    results.push({
                        title: titleElem.innerText.trim(),
                        link: titleElem.href,
                        company: companyElem ? companyElem.innerText.trim() : 'N/A',
                        dateText: dateMatch ? dateMatch[0] : ''
                    });
                });
                
                return results;
            }
        """)
        
        print(f"📋 Found {len(job_data)} job cards")
        
        for i, job_info in enumerate(job_data[:JOBS_PER_SITE]):
            try:
                title = job_info.get('title', 'N/A')
                link = job_info.get('link', '')
                company = job_info.get('company', 'N/A')
                posted_date = parse_relative_date(job_info.get('dateText', ''))
                
                print(f"  [{i+1}/{min(len(job_data), JOBS_PER_SITE)}] {title[:50]}...")
                
                # Get full description
                full_description = ""
                if link:
                    try:
                        await random_delay(1, 2)
                        job_page = await context.new_page()
                        
                        try:
                            await job_page.goto(link, wait_until="domcontentloaded", timeout=30000)
                        except:
                            pass
                        
                        await asyncio.sleep(2)
                        
                        full_description = await job_page.evaluate("""
                            () => {
                                const selectors = [
                                    '[data-automation="jobAdDetails"]',
                                    '[data-testid="job-details-content"]',
                                    'div[class*="jobDescription"]',
                                    'div[class*="JobDescription"]'
                                ];
                                
                                for (const sel of selectors) {
                                    const elem = document.querySelector(sel);
                                    if (elem && elem.innerText.length > 100) {
                                        return elem.innerText;
                                    }
                                }
                                return '';
                            }
                        """) or ""
                        
                        await job_page.close()
                        
                    except Exception as e:
                        print(f"    ⚠️ Could not fetch job details: {str(e)[:50]}")
                
                # Parse description
                parsed = parse_description(full_description)
                
                jobs.append({
                    "source": "Jobstreet",
                    "job_title": title.strip(),
                    "company_name": company.strip(),
                    "posted_date": posted_date,
                    "job_link": link,
                    "full_description": full_description[:5000] if full_description else "",
                    "responsibilities": parsed["responsibilities"][:2000],
                    "qualifications": parsed["qualifications"][:2000]
                })
                
                desc_status = f"✓ desc" if full_description else "✗ no desc"
                print(f"    ✅ {title[:40]}... @ {company} [{desc_status}]")
                
            except Exception as e:
                print(f"    ❌ Error processing job card: {e}")
                continue
        
        await context.close()
        
    except Exception as e:
        print(f"❌ Jobstreet scraping failed: {e}")
    
    print(f"✅ Jobstreet: Collected {len(jobs)} jobs")
    return jobs


# ============================================================================
# GLINTS SCRAPER
# ============================================================================

async def scrape_glints(browser: Browser) -> list:
    """Scrape Data Engineer jobs from Glints Indonesia."""
    jobs = []
    print("\n" + "="*60)
    print("🔍 SCRAPING GLINTS INDONESIA")
    print("="*60)
    
    try:
        context = await browser.new_context(
            user_agent=get_random_user_agent(),
            viewport={'width': 1920, 'height': 1080},
            locale='id-ID'
        )
        page = await context.new_page()
        
        # Navigate to search results
        url = "https://glints.com/id/opportunities/jobs/explore?keyword=data%20engineer&country=ID&sortBy=LATEST"
        print(f"📡 Navigating to: {url}")
        
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await random_delay(3, 5)
        
        # Scroll to load more jobs
        for _ in range(3):
            await page.keyboard.press('End')
            await random_delay(1, 2)
        
        # Wait for job cards
        await page.wait_for_selector('[class*="JobCard"], [class*="job-card"], a[href*="/opportunities/jobs/"]', timeout=30000)
        
        # Get job links
        job_links = await page.query_selector_all('a[href*="/opportunities/jobs/"][href*="data-engineer"], a[href*="/opportunities/jobs/"][href*="data%20engineer"]')
        
        if not job_links or len(job_links) == 0:
            # Alternative: get all job cards
            job_links = await page.query_selector_all('[class*="CompactJobCard"] a, [class*="JobCard"] a')
        
        print(f"📋 Found {len(job_links)} job links")
        
        visited_urls = set()
        
        for link in job_links:
            if len(jobs) >= JOBS_PER_SITE:
                break
                
            try:
                href = await link.get_attribute('href')
                if not href or '/opportunities/jobs/' not in href:
                    continue
                    
                if not href.startswith('http'):
                    href = f"https://glints.com{href}"
                
                # Skip duplicates
                if href in visited_urls:
                    continue
                visited_urls.add(href)
                
                print(f"  Processing job {len(jobs)+1}/{JOBS_PER_SITE}...")
                
                await random_delay(2, 4)
                job_page = await context.new_page()
                await job_page.goto(href, wait_until="networkidle", timeout=45000)
                await random_delay(1, 2)
                
                # Extract job title
                title_elem = await job_page.query_selector('h1, [class*="JobTitle"], [class*="job-title"]')
                job_title = await title_elem.inner_text() if title_elem else "N/A"
                
                # Extract company name
                company_elem = await job_page.query_selector('[class*="CompanyName"], [class*="company-name"], a[href*="/companies/"]')
                company_name = await company_elem.inner_text() if company_elem else "N/A"
                
                # Extract posted date - Glints often shows relative dates
                date_elem = await job_page.query_selector('[class*="posted"], [class*="date"], time')
                posted_date_raw = await date_elem.inner_text() if date_elem else ""
                posted_date = parse_relative_date(posted_date_raw)
                
                # Extract full description
                desc_elem = await job_page.query_selector('[class*="JobDescription"], [class*="job-description"], [class*="Description"]')
                full_description = await desc_elem.inner_text() if desc_elem else ""
                
                # Parse description
                parsed = parse_description(full_description)
                
                jobs.append({
                    "source": "Glints",
                    "job_title": job_title.strip(),
                    "company_name": company_name.strip(),
                    "posted_date": posted_date,
                    "job_link": href,
                    "full_description": full_description,
                    "responsibilities": parsed["responsibilities"],
                    "qualifications": parsed["qualifications"]
                })
                
                print(f"    ✅ {job_title[:50]}... @ {company_name}")
                
                await job_page.close()
                
            except Exception as e:
                print(f"    ❌ Error processing Glints job: {e}")
                continue
        
        await context.close()
        
    except Exception as e:
        print(f"❌ Glints scraping failed: {e}")
    
    print(f"✅ Glints: Collected {len(jobs)} jobs")
    return jobs


# ============================================================================
# LINKEDIN SCRAPER (PUBLIC/GUEST MODE)
# ============================================================================

async def scrape_linkedin(browser: Browser) -> list:
    """Scrape Data Engineer jobs from LinkedIn (public guest mode)."""
    jobs = []
    print("\n" + "="*60)
    print("🔍 SCRAPING LINKEDIN (Guest Mode)")
    print("="*60)
    
    try:
        context = await browser.new_context(
            user_agent=get_random_user_agent(),
            viewport={'width': 1920, 'height': 1080},
            locale='id-ID'
        )
        page = await context.new_page()
        
        # Use LinkedIn's public job search (no login required)
        url = "https://www.linkedin.com/jobs/search/?keywords=Data%20Engineer&location=Indonesia&sortBy=DD&position=1&pageNum=0"
        print(f"📡 Navigating to: {url}")
        
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await random_delay(4, 7)  # Longer delay for LinkedIn
        
        # Scroll to load jobs
        for _ in range(5):
            await page.keyboard.press('End')
            await random_delay(1, 2)
        
        # Wait for job cards
        await page.wait_for_selector('.jobs-search__results-list li, .base-card', timeout=30000)
        
        # Get job cards
        job_cards = await page.query_selector_all('.jobs-search__results-list li, .base-card--link')
        print(f"📋 Found {len(job_cards)} job cards")
        
        for i, card in enumerate(job_cards[:JOBS_PER_SITE]):
            try:
                print(f"  Processing job {i+1}/{JOBS_PER_SITE}...")
                
                # Extract job title
                title_elem = await card.query_selector('.base-search-card__title, h3, [class*="job-title"]')
                job_title = await title_elem.inner_text() if title_elem else "N/A"
                
                # Extract company name
                company_elem = await card.query_selector('.base-search-card__subtitle, h4, [class*="company"]')
                company_name = await company_elem.inner_text() if company_elem else "N/A"
                
                # Extract job link
                link_elem = await card.query_selector('a.base-card__full-link, a[href*="/jobs/view/"]')
                job_link = await link_elem.get_attribute('href') if link_elem else ""
                
                # Extract posted date
                date_elem = await card.query_selector('time, .job-search-card__listdate, [class*="date"]')
                posted_date_raw = await date_elem.get_attribute('datetime') if date_elem else ""
                if not posted_date_raw:
                    posted_date_raw = await date_elem.inner_text() if date_elem else ""
                posted_date = parse_relative_date(posted_date_raw)
                
                # Get full description by visiting job page
                full_description = ""
                if job_link:
                    try:
                        await random_delay(3, 5)  # Longer delay for LinkedIn
                        job_page = await context.new_page()
                        await job_page.goto(job_link, wait_until="networkidle", timeout=45000)
                        await random_delay(2, 3)
                        
                        # Try to click "Show more" button if exists
                        try:
                            show_more = await job_page.query_selector('button[aria-label*="Show more"], .show-more-less-html__button')
                            if show_more:
                                await show_more.click()
                                await random_delay(1, 2)
                        except:
                            pass
                        
                        desc_elem = await job_page.query_selector('.description__text, .show-more-less-html__markup, [class*="description"]')
                        full_description = await desc_elem.inner_text() if desc_elem else ""
                        
                        await job_page.close()
                    except Exception as e:
                        print(f"    ⚠️ Could not fetch job details: {e}")
                
                # Parse description
                parsed = parse_description(full_description)
                
                jobs.append({
                    "source": "LinkedIn",
                    "job_title": job_title.strip(),
                    "company_name": company_name.strip(),
                    "posted_date": posted_date,
                    "job_link": job_link,
                    "full_description": full_description,
                    "responsibilities": parsed["responsibilities"],
                    "qualifications": parsed["qualifications"]
                })
                
                print(f"    ✅ {job_title[:50]}... @ {company_name}")
                
            except Exception as e:
                print(f"    ❌ Error processing LinkedIn job: {e}")
                continue
        
        await context.close()
        
    except Exception as e:
        print(f"❌ LinkedIn scraping failed: {e}")
        print("   (LinkedIn has aggressive anti-bot measures, this is expected)")
    
    print(f"✅ LinkedIn: Collected {len(jobs)} jobs")
    return jobs


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def main():
    """Main function to orchestrate scraping from all sources."""
    print("\n" + "="*70)
    print("🚀 DATA ENGINEER JOB SCRAPER - INDONESIA")
    print("="*70)
    print(f"📅 Scraping Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 Target: {JOBS_PER_SITE} jobs per site (Total: {JOBS_PER_SITE * 3})")
    
    all_jobs = []
    
    async with async_playwright() as p:
        # Launch browser in headless mode
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        
        # Scrape each site (continue even if one fails)
        try:
            jobstreet_jobs = await scrape_jobstreet(browser)
            all_jobs.extend(jobstreet_jobs)
        except Exception as e:
            print(f"❌ Jobstreet failed completely: {e}")
        
        await random_delay(5, 8)  # Delay between sites
        
        try:
            glints_jobs = await scrape_glints(browser)
            all_jobs.extend(glints_jobs)
        except Exception as e:
            print(f"❌ Glints failed completely: {e}")
        
        await random_delay(5, 8)  # Delay between sites
        
        try:
            linkedin_jobs = await scrape_linkedin(browser)
            all_jobs.extend(linkedin_jobs)
        except Exception as e:
            print(f"❌ LinkedIn failed completely: {e}")
        
        await browser.close()
    
    # Create data directory if it doesn't exist
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Load existing jobs from JSON if file exists
    existing_jobs = []
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
                existing_jobs = json.load(f)
            print(f"\n📂 Loaded {len(existing_jobs)} existing jobs from {OUTPUT_FILE}")
        except Exception as e:
            print(f"\n⚠️ Could not load existing jobs: {e}")
            existing_jobs = []
    else:
        print(f"\n📝 No existing jobs file found, starting fresh")
    
    # Merge existing jobs with newly scraped jobs
    print(f"\n🔄 Merging {len(all_jobs)} newly scraped jobs with {len(existing_jobs)} existing jobs...")
    merged_jobs = existing_jobs + all_jobs
    
    # Remove duplicates based on job_link (keep the first occurrence - which is from existing data)
    print("\n🔄 Removing duplicates...")
    unique_jobs = {}
    duplicates_found = 0
    
    for job in merged_jobs:
        job_link = job.get('job_link', '')
        if job_link:
            if job_link not in unique_jobs:
                unique_jobs[job_link] = job
            else:
                duplicates_found += 1
        else:
            # Jobs without link - consider them unique
            unique_key = f"{job.get('job_title', '')}_{job.get('company_name', '')}_{job.get('posted_date', '')}"
            if unique_key not in unique_jobs:
                unique_jobs[unique_key] = job
            else:
                duplicates_found += 1
    
    deduplicated_jobs = list(unique_jobs.values())
    print(f"   • Total after merge: {len(merged_jobs)}")
    print(f"   • After deduplication: {len(deduplicated_jobs)}")
    print(f"   • Duplicates removed: {duplicates_found}")
    print(f"   • New jobs added: {len(deduplicated_jobs) - len(existing_jobs)}")
    
    # Filter hanya job dengan "Data Engineer" di title dengan logging detail
    print("\n🔍 Filtering jobs with 'Data Engineer' in title...")
    filtered_jobs = []
    filter_stats = {'Jobstreet': {'total': 0, 'passed': 0}, 
                    'Glints': {'total': 0, 'passed': 0}, 
                    'LinkedIn': {'total': 0, 'passed': 0}}
    
    # Date filter: 7 days for most sources, 30 days for LinkedIn (they post less frequently)
    seven_days_ago = datetime.now() - timedelta(days=7)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    for job in deduplicated_jobs:
        source = job.get('source', 'Unknown')
        title = job.get('job_title', '').lower()
        posted_date_str = job.get('posted_date', '')
        
        if source in filter_stats:
            filter_stats[source]['total'] += 1
        
        # Check if job title contains "data engineer"
        if 'data engineer' in title:
            # Check if job is within date range (source-specific)
            try:
                posted_date = datetime.fromisoformat(posted_date_str.replace('Z', '+00:00'))
                # Remove timezone info for comparison
                posted_date = posted_date.replace(tzinfo=None)
                
                # LinkedIn gets 30 days, others get 7 days
                date_cutoff = thirty_days_ago if source == 'LinkedIn' else seven_days_ago
                
                if posted_date >= date_cutoff:
                    filtered_jobs.append(job)
                    if source in filter_stats:
                        filter_stats[source]['passed'] += 1
                else:
                    # Log old jobs
                    days_old = (datetime.now() - posted_date).days
                    cutoff_days = 30 if source == 'LinkedIn' else 7
                    print(f"   ⏳ {source} job too old ({days_old} days, cutoff: {cutoff_days}): {job.get('job_title', 'N/A')[:50]}")
            except Exception as e:
                # If date parsing fails, include the job anyway
                print(f"   ⚠️ Date parse error for {source}, including anyway: {str(e)[:50]}")
                filtered_jobs.append(job)
                if source in filter_stats:
                    filter_stats[source]['passed'] += 1
        else:
            # Log ALL jobs that don't match "data engineer" filter for debugging
            if source in ['Jobstreet', 'LinkedIn']:
                print(f"   ❌ {source} filtered out: {job.get('job_title', 'N/A')[:70]}")
    
    print(f"\n   📊 Filter Results by Source:")
    for source, stats in filter_stats.items():
        passed = stats['passed']
        total = stats['total']
        days_label = "Last 30 days" if source == 'LinkedIn' else "Last 7 days"
        print(f"   • {source}: {passed}/{total} passed filter (Data Engineer + {days_label})")
    
    print(f"\n   ✅ Total Data Engineer jobs: {len(filtered_jobs)}")
    
    # Save filtered results
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(filtered_jobs, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*70)
    print("📊 SCRAPING COMPLETE")
    print("="*70)
    print(f"✅ Data Engineer jobs in database: {len(filtered_jobs)}")
    print(f"📊 Total database size: {len(deduplicated_jobs)} jobs (including non-Data Engineer if any)")
    print(f"📁 Data saved to: {OUTPUT_FILE}")
    
    # Print summary by source (of filtered jobs only)
    sources = {}
    for job in filtered_jobs:
        src = job.get('source', 'Unknown')
        sources[src] = sources.get(src, 0) + 1
    
    print("\n📈 Data Engineer Jobs by Source (last 7 days):")
    for source, count in sources.items():
        print(f"   • {source}: {count} jobs")


if __name__ == "__main__":
    asyncio.run(main())
