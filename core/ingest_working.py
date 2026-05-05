from playwright.sync_api import sync_playwright
from datetime import datetime
import re
from urllib.parse import urljoin, urlparse
import time
import random

def split_content(content, chunk_size=1000):
    """Split content into chunks for safe LLM processing."""
    return [content[i:i + chunk_size] for i in range(0, len(content), chunk_size)]

def setup_browser_context(browser):
    """Set up browser context with enhanced human-like headers and behavior."""
    context = browser.new_context(
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        viewport={'width': 1920, 'height': 1080},
        locale='en-US',
        timezone_id='America/New_York',
        extra_http_headers={
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'max-age=0',
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1',
        }
    )
    
    # Add additional stealth measures
    context.add_init_script("""
        // Remove webdriver property
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
        });
        
        // Mock plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });
        
        // Mock languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
        });
        
        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
    """)
    
    return context

def human_like_delay():
    """Add random human-like delays."""
    time.sleep(random.uniform(2.0, 4.0))  # Longer delays to avoid detection

def simulate_human_behavior(page):
    """Simulate human-like browsing behavior."""
    try:
        # Random mouse movements
        page.mouse.move(random.randint(100, 800), random.randint(100, 600))
        time.sleep(random.uniform(0.5, 1.0))
        
        # Random small scrolls
        for _ in range(random.randint(2, 4)):
            scroll_delta = random.randint(-100, 200)
            page.mouse.wheel(0, scroll_delta)
            time.sleep(random.uniform(0.3, 0.8))
            
    except Exception as e:
        print(f"[scraper] Human behavior simulation failed: {e}")

def handle_cookie_banner(page):
    """Try to accept cookie banners if they exist."""
    try:
        selectors = [
            "#ez-confirm-modal",
            ".enzuzo-modal-button-confirm",
            "button:has-text('Save & Accept')",
            "button:has-text('Accept')",
            "button:has-text('I Agree')",
            "button:has-text('Agree')",
            "button:has-text('Allow all')",
            "button:has-text('Accept all')",
            "#accept-cookies",
            ".cookie-accept",
            "[data-testid='accept-cookies']",
            "#onetrust-accept-btn-handler",
            "button[id*='accept']",
            "button[class*='accept']"
        ]
        
        human_like_delay()
        
        for sel in selectors:
            try:
                locator = page.locator(sel)
                if locator.count() > 0:
                    # First check if it's visible
                    if locator.first.is_visible(timeout=2000):
                        locator.first.click(timeout=5000)
                        print(f"[scraper]  Accepted cookies with selector: {sel}")
                        time.sleep(2)
                        return True
                    else:
                        # Try to scroll into view and make visible
                        try:
                            locator.first.scroll_into_view_if_needed(timeout=3000)
                            time.sleep(1)
                            if locator.first.is_visible(timeout=2000):
                                locator.first.click(timeout=5000)
                                print(f"[scraper]  Accepted cookies after scrolling: {sel}")
                                time.sleep(2)
                                return True
                        except:
                            continue
            except Exception as e:
                continue
        
        # If no cookie banner found, try to dismiss any overlays
        try:
            overlay_selectors = [
                ".modal", ".overlay", ".popup", "[role='dialog']",
                ".cookie-banner", ".cookie-notice", ".privacy-notice"
            ]
            
            for overlay_sel in overlay_selectors:
                if page.locator(overlay_sel).count() > 0:
                    close_buttons = [
                        f"{overlay_sel} button:has-text('Accept')",
                        f"{overlay_sel} button:has-text('OK')",
                        f"{overlay_sel} button:has-text('Close')",
                        f"{overlay_sel} .close",
                        f"{overlay_sel} [aria-label='Close']"
                    ]
                    
                    for close_btn in close_buttons:
                        try:
                            btn_locator = page.locator(close_btn)
                            if btn_locator.count() > 0 and btn_locator.first.is_visible():
                                btn_locator.first.click(timeout=3000)
                                print(f"[scraper]  Closed overlay with: {close_btn}")
                                time.sleep(2)
                                return True
                        except:
                            continue
        except:
            pass
            
        print("[scraper]  No cookie banner found or already handled")
        return True
        
    except Exception as e:
        print(f"[scraper]  Cookie banner handling failed: {e}")
        return True

def check_access_denied(page):
    """Check if the page shows access denied or bot detection."""
    try:
        title = page.title().lower()
        url = page.url.lower()
        
        # Check for actual blocking pages in title and URL
        blocking_titles = [
            'access denied', 'forbidden', 'blocked', 'bot detected',
            'security check', 'verification required', 'captcha',
            'just a moment', 'checking your browser', 'please wait'
        ]
        
        blocking_urls = [
            '/cdn-cgi/challenge-platform',
            '/security-check',
            '/captcha'
        ]
        
        # Check title for blocking indicators
        for indicator in blocking_titles:
            if indicator in title:
                return True, f"title: {indicator}"
        
        # Check URL for blocking patterns
        for pattern in blocking_urls:
            if pattern in url:
                return True, f"url: {pattern}"
        
        # Check if page has actual content (not just a blocking page)
        try:
            # Look for signs of a real blog page
            content_indicators = page.locator("h1, article, .post, .blog, main").count()
            if content_indicators > 0:
                return False, None
            
            # If no content indicators and very little text, might be blocked
            page_text = page.inner_text("body")
            if len(page_text.strip()) < 200:
                return True, "minimal content"
                
        except:
            pass
        
        return False, None
    except:
        return False, None

def get_blog_post_links(page, base_url):
    """Enhanced blog link detection that works for both ServiceNow and UiPath."""
    
    # Wait a bit more before checking for blocks
    time.sleep(5)
    
    # Check if access is blocked (but be more lenient after manual intervention)
    is_blocked, reason = check_access_denied(page)
    if is_blocked:
        print(f"[scraper]  Page appears blocked - detected: {reason}")
        
        # Give user a chance to verify the page is actually working
        try:
            page_title = page.title()
            if 'blog' in page_title.lower() or 'uipath' in page_title.lower() or 'servicenow' in page_title.lower():
                print(f"[scraper]  But page title suggests it might be working: {page_title}")
                print("[scraper]  Continuing anyway since title looks legitimate...")
            else:
                return []
        except:
            return []
    
    # Add longer delay for dynamic content
    print("[scraper] Waiting for dynamic content to load...")
    human_like_delay()
    
    # Simulate human behavior before scraping
    simulate_human_behavior(page)
    time.sleep(3)
    
    # Human-like scrolling behavior
    try:
        # Scroll down slowly to trigger lazy loading
        for i in range(3):
            scroll_position = (i + 1) * 300
            page.evaluate(f"window.scrollTo(0, {scroll_position})")
            time.sleep(random.uniform(0.8, 1.5))
        
        # Scroll to bottom
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(4)
        
        # Scroll back to top
        page.evaluate("window.scrollTo(0, 0)")
        time.sleep(2)
        
        # Final scroll to bottom
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(4)
    except Exception as e:
        print(f"[scraper] Scrolling failed: {e}")
    
    # Debug: Print current page state
    try:
        title = page.title()
        print(f"[scraper] Current page: {title}")
    except:
        pass
    
    # Combined link strategies from both working versions
    current_url = page.url.lower()
    
    # ServiceNow gets specific selectors (from version 2)
    if 'servicenow.com' in current_url:
        link_strategies = [
            {"selector": "a[href*='/blogs/']", "description": "ServiceNow blog URLs"},
            {"selector": "a[href*='servicenow.com/blogs']", "description": "Full ServiceNow URLs"},
            {"selector": "main a", "description": "Main content links"},
            {"selector": "[class*='blog'] a", "description": "Blog class links"},
            {"selector": ".blog-listing a, .blog-post-listing a", "description": "ServiceNow blog listings"},
        ]
    # UiPath gets the working selectors from version 1
    elif 'uipath.com' in current_url:
        link_strategies = [
            # From version 1 - these work for UiPath
            {"selector": "a[href*='/blogs/20']", "description": "Year-based blog URLs"},
            {"selector": "a[href*='/blog/20']", "description": "Year-based blog URLs (alternative)"},
            {"selector": "a[href*='/blogs/'][href*='2024'], a[href*='/blogs/'][href*='2025']", "description": "Recent year blog posts"},
            {"selector": "a[href*='/blog/']", "description": "UiPath blog URLs"},
            {"selector": ".blog-listing a, .blog-post-listing a", "description": "UiPath blog listings"},
            {"selector": "[class*='blog'] a, [class*='post'] a", "description": "Dynamic blog components"},
            # Also include from version 2
            {"selector": "li a[href*='blog'], li a[href*='post']", "description": "List item blog links"},
            {"selector": "article a", "description": "Article links"},
            {"selector": ".post a, .blog-post a", "description": "Blog post container links"},
        ]
    # Azure gets specific selectors
    elif 'azure.microsoft.com' in current_url:
        link_strategies = [
            {"selector": "article a", "description": "Article links"},
            {"selector": "main a", "description": "Main content links"},
            {"selector": ".post a, .blog-post a", "description": "Blog post container links"},
            {"selector": "a[href*='/blog/']", "description": "Azure blog URLs"},
            {"selector": "li a[href*='blog']", "description": "List item blog links"},
        ]
    elif 'appian.com' in current_url:
        link_strategies = [
            {"selector": "a[href*='/blog/']:not([href*='/blog/$']):not([href*='/blog$'])", "description": "Appian blog URLs"},
            {"selector": ".blog-list a, .post-list a", "description": "Blog listing containers"},
            {"selector": "article a[href*='/blog/']", "description": "Article blog links"},
            {"selector": ".card a[href*='/blog/'], .blog-card a", "description": "Card-based blog links"},
            {"selector": ".content-card a[href*='/blog/']", "description": "Content card links"},
            {"selector": ".resource-card a[href*='/blog/']", "description": "Resource card links"},
            {"selector": "main a[href*='/blog/']", "description": "Main content blog links"},
            {"selector": "[class*='blog'] a, [class*='post'] a", "description": "Blog component links"},
            {"selector": "h2 a[href*='/blog/'], h3 a[href*='/blog/']", "description": "Heading blog links"},
            {"selector": ".title a[href*='/blog/']", "description": "Title links"},
            {"selector": "a[href*='/blog/'][href*='20']", "description": "Year-based blog URLs"},
            {"selector": ".blog-preview a, .blog-teaser a", "description": "Blog preview links"},
            {"selector": ".grid a[href*='/blog/']", "description": "Grid layout blog links"},
            {"selector": ".list-item a[href*='/blog/']", "description": "List item blog links"},
        ]
    # Automation Anywhere specific selectors
    elif 'automationanywhere.com' in current_url:
        link_strategies = [
            {"selector": "a[href*='/blog/']:not([href*='/blog/$']):not([href*='/blog$'])", "description": "AA blog URLs"},
            {"selector": "a[href*='/company/blog/']", "description": "AA company blog URLs"},
            {"selector": ".blog-listing a, .blog-post-listing a", "description": "AA blog listings"},
            {"selector": "article a[href*='/blog/']", "description": "Article blog links"},
            {"selector": ".card a, .post-card a", "description": "Card-based links"},
            {"selector": "main a[href*='/blog/']", "description": "Main content blog links"},
            {"selector": "[class*='blog'] a, [class*='post'] a", "description": "Blog component links"},
            {"selector": "h2 a, h3 a, .title a", "description": "Heading and title links"},
            {"selector": "a[href*='20']:not([href*='2020'])", "description": "Recent year URLs"},
        ]
    else:
        # Generic strategies combining both versions
        link_strategies = [
            {"selector": "a[href*='/blogs/20']", "description": "Year-based blog URLs"},
            {"selector": "a[href*='/blog/20']", "description": "Year-based blog URLs (alternative)"},
            {"selector": "a[href*='/blogs/'][href*='2024'], a[href*='/blogs/'][href*='2025']", "description": "Recent year blog posts"},
            {"selector": "a[href*='/blogs/']", "description": "Generic blog URLs"},
            {"selector": "article a", "description": "Article links"},
            {"selector": ".post a, .blog-post a", "description": "Blog post container links"},
            {"selector": "li a[href*='blog'], li a[href*='post']", "description": "List item blog links"},
            {"selector": "main a", "description": "Main content links"},
        ]
    
    all_links = set()
    debug_info = []
    
    for strategy in link_strategies:
        try:
            time.sleep(0.5)
            raw_links = page.locator(strategy["selector"]).evaluate_all("elements => elements.map(e => e.href)")
            
            print(f"[scraper] Testing selector '{strategy['selector']}': found {len(raw_links)} raw links")
            with open("debug_links.txt", "a") as f:
                f.write(f"Strategy: {strategy['description']}\n")
                for link in raw_links:
                    f.write(f"totle links: {len(raw_links)}\n")
                    f.write(f" links - {link}\n")


            # Convert relative URLs to absolute URLs and filter
            filtered_links = []
            for link in raw_links:
                if not link:
                    continue
                    
                # Convert relative URLs to absolute
                if link.startswith('/'):
                    absolute_url = base_url.rstrip('/') + link
                elif link.startswith('http'):
                    absolute_url = link
                else:
                    absolute_url = urljoin(base_url, link)
                
                # Filter for actual blog posts using combined logic
                if is_blog_post_url(absolute_url, base_url):
                    filtered_links.append(absolute_url)
            
            if filtered_links:
                with open("filter_links.txt", "a") as f:
                    f.write(f"Strategy: {strategy['description']}\n")
                    for link in filtered_links:
                        f.write(f"total links: {len(filtered_links)}\n")
                        f.write(f"Filtered link: {link}\n")

                print(f"[scraper]  Found {len(filtered_links)} valid links using: {strategy['description']}")
                # Show first few links for debugging
                for j, link in enumerate(filtered_links):
                    print(f"[scraper]    - {link}")
                all_links.update(filtered_links)
                debug_info.append(f"{strategy['description']}: {len(filtered_links)} links")
            else:
                print(f"[scraper]  No valid links from: {strategy['description']}")
                
        except Exception as e:
            print(f"[scraper]  Strategy '{strategy['description']}' failed: {e}")
            continue
    
    final_links = list(all_links)
    if final_links:
        print(f"[scraper]  Total unique blog post URLs found: {len(final_links)}")
        print(f"[scraper] Debug summary: {'; '.join(debug_info)}")
        return final_links
    else:
        print("[scraper]  No blog post links found with any strategy")
        return []

def is_blog_post_url(url, base_url):
    """Combined URL filtering logic that works for ServiceNow, UiPath, and Azure."""
    url_lower = url.lower()
    parsed_url = urlparse(url_lower)
    path_segments = [seg for seg in parsed_url.path.split('/') if seg]
    
    # ServiceNow-specific pattern (from version 2 - this works)
    if 'servicenow.com' in url_lower:
        # Must match exact pattern: /blogs/4-digit-year/post-slug
        if not re.match(r'^https://www\.servicenow\.com/blogs/\d{4}/[a-z0-9-]+$', url_lower):
            return False
        return True
    
    # Appian-specific pattern
    elif 'appian.com' in url_lower:
        # Must contain blog in path
        if '/blog/' not in url_lower:
            return False
        
        # Exclude category, tag, and archive pages
        exclude_patterns = [
            'category', 'tag', 'archive', 'page/', 'author', 'search',
            '/blog$', '/blog/$', '/blog/page/', '/blog/category/',
            '/blog/tag/', '/blog/archive/', '/blog/author/'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Must have more than just /blog/ in the path
        blog_index = url_lower.find('/blog/')
        remaining_path = url_lower[blog_index + 6:]  # After /blog/
        if len(remaining_path.strip('/')) < 3:  # Very short slug
            return False
        
        if any(year in url_lower for year in ['2024', '2025']) or len(remaining_path) > 10:
            return True
    
    # Automation Anywhere specific pattern
    elif 'automationanywhere.com' in url_lower:
        # Must contain blog in path
        if not any(keyword in url_lower for keyword in ['/blog/', '/company/blog/']):
            return False
        
        # Exclude category, tag, and archive pages
        exclude_patterns = [
            'category', 'tag', 'archive', 'page/', 'author', 'search',
            '/blog$', '/blog/$', '/company/blog$', '/company/blog/$'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Must have actual post slug after blog path
        if '/company/blog/' in url_lower:
            blog_index = url_lower.find('/company/blog/')
            remaining_path = url_lower[blog_index + 14:]  # After /company/blog/
        else:
            blog_index = url_lower.find('/blog/')
            remaining_path = url_lower[blog_index + 6:]  # After /blog/
            
        if len(remaining_path.strip('/')) < 3:  # Very short slug
            return False
            
        return True
    
    # UiPath - use the logic from version 1 (this works for UiPath)
    elif 'uipath.com' in url_lower:
        # Must contain blog-related path
        if not any(keyword in url_lower for keyword in ['/blog', '/post', '/article','/blog/']):
            return False
        
        # Exclude category, tag, and archive pages
        exclude_patterns = [
            'category', 'tag', 'archive', 'page/', 'author', 'search',
            '/blogs$', '/blog$', '/blogs/$', '/blog/$'  # Landing pages
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Prefer URLs with years (2024, 2025) or longer paths
        if any(year in url for year in ['2024', '2025']) or len(url.split('/')) > 5:
            return True
        
        # Must be longer than just the base path
        return len(url) > len(base_url) + 10
    
    # Microsoft Azure specific filtering (from version 2)
    elif 'azure.microsoft.com' in parsed_url.netloc:
        # Must have exactly 3 path segments: [lang-region, blog, post-slug]
        if len(path_segments) != 3:
            return False
            
        # Path must follow pattern: /en-us/blog/post-name/
        if not (path_segments[0].count('-') == 1 and  # lang-region format
                path_segments[1] == 'blog' and
                len(path_segments[2]) > 0):
            return False
            
        # Exclude dates that might indicate archive pages (e.g., /blog/2023/)
        if path_segments[2].isdigit() and len(path_segments[2]) == 4:
            return False
            
        return True
    
    # Generic blog post detection for other sites (from version 1)
    else:
        if not any(keyword in url_lower for keyword in ['/blog', '/post', '/article']):
            return False
        
        # Exclude obvious non-post pages
        exclude_patterns = [
            'category', '/blogs$', '/blog$', '/blogs/$', '/blog/$',
            'search', 'author', 'tag/', 'page/', 'feed', 'rss',
            '/product/', '/products/'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Prefer URLs with years (2024, 2025) or longer paths
        if any(year in url for year in ['2024', '2025']) or len(url.split('/')) > 5:
            return True
        
        # Must be longer than just the base path
        return len(url) > len(base_url) + 10

def wait_for_content(page):
    """Try different strategies to wait for page content."""
    current_url = page.url.lower()

    if 'appian.com' in current_url:
        wait_strategies = [
            {"selector": ".blog-content, .post-content", "timeout": 20000, "description": "Appian blog content"},
            {"selector": "article, .article", "timeout": 15000, "description": "Article element"},
            {"selector": ".main-content, main", "timeout": 15000, "description": "Main content"},
            {"selector": ".content-wrapper", "timeout": 12000, "description": "Content wrapper"},
            {"selector": "h1", "timeout": 10000, "description": "Page title"},
            {"selector": ".container", "timeout": 8000, "description": "Container"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs"}
    ]
    elif 'automationanywhere.com' in current_url:
        wait_strategies = [
            {"selector": ".blog-post, .post", "timeout": 20000, "description": "AA blog post"},
            {"selector": "article, .article", "timeout": 15000, "description": "Article element"},
            {"selector": ".content, .main-content", "timeout": 15000, "description": "Main content"},
            {"selector": "h1, .title", "timeout": 10000, "description": "Page title"},
            {"selector": "main p", "timeout": 8000, "description": "Main paragraphs"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs (fallback)"}
        ]
    else:
        wait_strategies = [
            {"selector": "article", "timeout": 15000, "description": "Article element"},
            {"selector": ".post, .blog-post", "timeout": 10000, "description": "Post containers"},
            {"selector": ".entry, .entry-content", "timeout": 10000, "description": "Entry content"},
            {"selector": "main, .main, .content", "timeout": 10000, "description": "Main content"},
            {"selector": "h1", "timeout": 8000, "description": "Page title"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs (fallback)"}
        ]
    
    for strategy in wait_strategies:
        try:
            page.wait_for_selector(strategy["selector"], timeout=strategy["timeout"])
            print(f"[scraper]  Content loaded using: {strategy['description']}")
            return True
        except Exception:
            continue
    
    print("[scraper]  Could not detect content loading")
    return False

def extract_title(page):
    """Try multiple strategies to extract the title."""
    current_url = page.url.lower()
    
    if 'appian.com' in current_url:
        title_strategies = [
            ".blog-title h1, .post-title h1",
            ".hero-title, .page-title",
            ".article-title h1",
            "h1",
            ".main-title",
            ".content-title",
            "title"
    ]
    elif 'automationanywhere.com' in current_url:
        title_strategies = [
            ".post-title h1, .blog-title h1",
            ".article-header h1",
            "h1",
            ".hero h1, .banner h1",
            "title"
        ]
    else:
        title_strategies = [
            "h1",
            ".post-title h1, .entry-title h1",
            ".post-title, .entry-title",
            "title",
            ".page-title, .article-title",
            "header h1, header h2"
        ]
    
    for selector in title_strategies:
        try:
            if page.locator(selector).count() > 0:
                title = page.locator(selector).first.inner_text().strip()
                if title and len(title) > 0:
                    return title
        except:
            continue
    return "No title found"

def extract_date(page):
    """Try multiple strategies to extract publish date."""

    date_strategies = [
        {"selector": "time", "attribute": "datetime"},
        {"selector": "time", "attribute": "text"},
        {"selector": ".date, .post-date, .published", "attribute": "text"},
        {"selector": ".entry-date, .article-date", "attribute": "text"},
        {"selector": ".meta time, .post-meta time", "attribute": "text"},
        {"selector": ".byline time, .author-date time", "attribute": "text"},
        {"selector": ".blog-meta .date", "attribute": "text"},
        {"selector": ".blog-meta .date", "attribute": "text"},
        {"selector": ".publish-date", "attribute": "text"},
        {"selector": ".article-meta time", "attribute": "text"},
    ]
    
    for strategy in date_strategies:
        try:
            elements = page.locator(strategy["selector"])
            if elements.count() > 0:
                if strategy["attribute"] == "datetime":
                    date = elements.first.get_attribute("datetime")
                else:
                    date = elements.first.inner_text()
                
                if date and date.strip():
                    return date.strip()
        except:
            continue
    
    # Fallback: regex search in page content
    try:
        text = page.content()
        match = re.search(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-zA-Z]*\s+\d{1,2},?\s+\d{4}\b", text)
        if match:
            return match.group(0)
    except:
        pass
    
    return "Date not found"

def extract_content(page):
    """Try multiple strategies to extract article content."""
    current_url = page.url.lower()
    
    if 'appian.com' in current_url:
        content_strategies = [
            {"selector": ".blog-content p, .post-content p", "description": "Appian blog content"},
            {"selector": ".article-content p", "description": "Article content"},
            {"selector": ".main-content p", "description": "Main content paragraphs"},
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".content-wrapper p", "description": "Content wrapper paragraphs"},
            {"selector": ".entry-content p", "description": "Entry content paragraphs"},
            {"selector": ".container p", "description": "Container paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
            {"selector": ".text-content p", "description": "Text content paragraphs"},
            {"selector": "p", "description": "All paragraphs"}
        ]
    elif 'automationanywhere.com' in current_url:
        content_strategies = [
            {"selector": ".blog-post p, .post-content p", "description": "AA blog content"},
            {"selector": ".article-content p", "description": "Article content paragraphs"},
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".content p, .main-content p", "description": "Main content paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
            {"selector": "p", "description": "All paragraphs"}
        ]
    else:
        content_strategies = [
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".post-content p, .entry-content p", "description": "Post content paragraphs"},
            {"selector": ".content p, .main-content p", "description": "Main content paragraphs"},
            {"selector": ".post p, .blog-post p", "description": "Post container paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
            {"selector": ".article-body p, .post-body p", "description": "Article body paragraphs"},
            {"selector": "p", "description": "All paragraphs"}
        ]
    
    for strategy in content_strategies:
        try:
            paragraphs = page.locator(strategy["selector"]).all_text_contents()
            content = " ".join([p.strip() for p in paragraphs if p.strip()]).strip()
            
            if content and len(content) > 100:
                print(f"[scraper]  Content extracted using: {strategy['description']}")
                return content
        except Exception:
            continue
    
    print("[scraper]  Could not extract content with any strategy")
    return "No content extracted"

def scrape_recent_blog_posts(url, state, use_stealth=None):
    """Main scraping function with site-specific optimizations."""
    results = []
    
    # Auto-determine stealth mode based on site
    if use_stealth is None:
        # Both ServiceNow and UiPath now need stealth mode due to bot detection
        use_stealth = any(site in url.lower() for site in ['servicenow.com', 'uipath.com', 'appian.com', 'automationanywhere.com'])
    
    with sync_playwright() as p:
        # Launch browser with enhanced stealth features
        if use_stealth:
            browser = p.chromium.launch(
                headless=False,  # Non-headless for better stealth
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-gpu',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-features=TranslateUI',
                    '--disable-ipc-flooding-protection',
                    '--disable-hang-monitor',
                    '--disable-client-side-phishing-detection',
                    '--disable-component-update',
                    '--no-default-browser-check',
                    '--no-first-run',
                    '--disable-default-apps'
                ]
            )
            context = setup_browser_context(browser)
        else:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
        
        page = context.new_page()
        
        # Set longer timeout
        page.set_default_timeout(30000)

        print(f"[scraper] Opening: {url} (Stealth: {use_stealth})")
        try:
            # Navigate with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    page.goto(url, timeout=60000, wait_until='domcontentloaded')
                    break
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    print(f"[scraper] Retry {attempt + 1} for {url}")
                    time.sleep(2)
            
            # Handle cookies and check for blocking
            handle_cookie_banner(page)
            
            # Check if we're blocked before proceeding
            is_blocked, reason = check_access_denied(page)
            if is_blocked:
                print(f"[scraper]  Access blocked for {url}: {reason}")
                if use_stealth:
                    print("[scraper]  Bot detection triggered. Trying alternative approach...")
                    # Wait longer and try to simulate more human behavior
                    time.sleep(5)
                    simulate_human_behavior(page)
                    time.sleep(3)
                    
                    # Check again after human simulation (but be more lenient)
                    is_blocked_retry, reason_retry = check_access_denied(page)
                    if is_blocked_retry:
                        page_title = page.title()
                        if 'blog' in page_title.lower() or any(site in page_title.lower() for site in ['uipath', 'servicenow']):
                            print(f"[scraper]  Continuing despite detection - page title suggests success: {page_title}")
                        else:
                            print(f"[scraper]  Still blocked after retry: {reason_retry}")
                            input("[scraper] Page is open in browser. Please solve any captcha/verification manually and press Enter to continue...")
                else:
                    context.close()
                    browser.close()
                    return results

            # Wait for content to load
            if not wait_for_content(page):
                print("[scraper]  Could not load initial page content")
                context.close()
                browser.close()
                return results

            # Get blog post links
            post_links = get_blog_post_links(page, url)
            
            if not post_links:
                print("[scraper]  No blog post links found")
                context.close()
                browser.close()
                return results

            print(f"[scraper] Found {len(post_links)} potential posts to scrape")

            # Sort by URL to get recent posts first
            post_links.sort(reverse=True)
            # print(f"post links: {post_links}")  

            for i, link in enumerate(post_links[:5]):
                try:
                    print(f"[scraper] Processing {i+1}/{len(post_links)}: {link}")
                    
                    # Add delay between requests
                    if i > 0:
                        human_like_delay()
                    
                    page.goto(link, timeout=30000)
                    
                    if not wait_for_content(page):
                        print(f"[scraper]  Could not load content for {link}")
                        continue

                    title = extract_title(page)
                    publish_date = extract_date(page)
                    content = extract_content(page)

                    if content and len(content) > 50:
                        content_chunks = split_content(content, chunk_size=1000)

                        # content_chunks_text = " ".join(content_chunks)
                        
                        results.append({
                            "vendor" : state['vendor'],
                            "title": title,
                            "url": link,
                            "publish_date": publish_date,
                            "content_chunks": content_chunks
                        })

                        print(f"[scraper]  Scraped post: {state['vendor']}")

                    else:
                        print(f"[scraper]  Insufficient content for {link}")
                
                except Exception as e:
                    print(f"[scraper]  Error scraping {link}: {e}")
                    continue

        except Exception as e:
            print(f"[scraper]  Error loading main page {url}: {e}")
        
        finally:
            context.close()
            browser.close()
    
    # with open("scraped_blog_posts_combined_final.txt", "a", encoding="utf-8") as f:
    #     for item in results:
    #         f.write(f"vendor: {item['vendor']}\n")
    #         f.write(f"title: {item.get('title', 'No title')}\n")
    #         f.write(f"url: {item['url']}\n")
    #         f.write(f"publish_date: {item['publish_date']}\n")
    #         f.write(f"content_chunks: {len(item['content_chunks'])} chunks\n")
    #         f.write(f"content: {' '.join(item['content_chunks'])}\n")  # optional: full content
    #         f.write("-" * 80 + "\n")  # separator between posts
            
    return results

# Example usage:
# if __name__ == "__main__":
#     test_urls = [
#         "https://appian.com/blog/",
#         "https://www.automationanywhere.com/company/blog",
#         "https://www.uipath.com/blog", 
#         "https://www.servicenow.com/blogs",  
#         "https://azure.microsoft.com/en-us/blog/"
#     ]
    
#     for url in test_urls:
#         print(f"\n{'='*60}")
#         print(f"[scraper] Testing URL: {url}")
#         print(f"{'='*60}")
        
#         posts = scrape_recent_blog_posts(url)
        
#         # Save results
#         with open("scraped_blog_posts_combined_final.txt", "a", encoding="utf-8") as f:
#             f.write(f"\n{'='*60}\n")
#             f.write(f"SCRAPED FROM: {url}\n")
#             f.write(f"TIMESTAMP: {datetime.now()}\n")
#             f.write(f"{'='*60}\n")
#             for post in posts:
#                 f.write(f"Title: {post['title']}\n")
#                 f.write(f"URL: {post['url']}\n")
#                 f.write(f"Publish Date: {post['publish_date']}\n")
#                 f.write(f"Content Chunks: {len(post['content_chunks'])} chunks\n")
#                 f.write("-" * 40 + "\n")
#                 for chunk in post['content_chunks']:
#                     f.write(f"{chunk}\n\n")
#                 f.write("=" * 60 + "\n\n")
        
#         print(f"[scraper] ✅ Successfully scraped {len(posts)} posts from {url}")
#         print(f"[scraper] Results saved to scraped_blog_posts_combined.txt")