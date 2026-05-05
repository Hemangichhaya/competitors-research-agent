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
    time.sleep(random.uniform(2.0, 4.0))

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
            "button[class*='accept']",
            "[data-testid='accept-button']",
            "button[data-cookiebanner='accept']",
            ".cookie-banner button",
            "[aria-label*='Accept']"
        ]
        
        human_like_delay()
        
        for sel in selectors:
            try:
                locator = page.locator(sel)
                if locator.count() > 0:
                    if locator.first.is_visible(timeout=2000):
                        locator.first.click(timeout=5000)
                        print(f"[scraper]  Accepted cookies with selector: {sel}")
                        time.sleep(2)
                        return True
                    else:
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
        
        for indicator in blocking_titles:
            if indicator in title:
                return True, f"title: {indicator}"
        
        for pattern in blocking_urls:
            if pattern in url:
                return True, f"url: {pattern}"
        
        try:
            content_indicators = page.locator("h1, article, .post, .blog, main").count()
            if content_indicators > 0:
                return False, None
            
            page_text = page.inner_text("body")
            if len(page_text.strip()) < 200:
                return True, "minimal content"
                
        except:
            pass
        
        return False, None
    except:
        return False, None

def wait_for_verge_content(page):
    """Special handling for The Verge AI page content loading"""
    print("[scraper] Waiting for The Verge to load...")
    
    # Strategy 1: Wait for basic DOM
    try:
        page.wait_for_selector("body", timeout=10000)
        print("[scraper]  Body loaded")
    except:
        print("[scraper]  Body not found")
        return False
    
    # Strategy 2: Wait for main content area
    main_selectors = [
        "[data-testid='EntryStreamWrapper']",
        ".c-compact-river",
        ".duet--content-cards",
        "main",
        "[role='main']"
    ]
    
    for sel in main_selectors:
        try:
            page.wait_for_selector(sel, timeout=5000)
            print(f"[scraper]  Found main content: {sel}")
            break
        except:
            continue
    
    # Strategy 3: Progressive loading check
    for attempt in range(10):
        try:
            # Check for loading indicators
            loading_selectors = [
                "text=Loading",
                ".loading",
                "[data-testid='loading']",
                ".spinner"
            ]
            
            is_loading = False
            for loading_sel in loading_selectors:
                if page.locator(loading_sel).count() > 0:
                    is_loading = True
                    break
            
            if is_loading:
                print(f"[scraper] Still loading... (attempt {attempt + 1})")
                time.sleep(2)
                continue
            
            # Check for article links
            article_selectors = [
                "a[href*='/2024/']",
                "a[href*='/2025/']",
                "h2 a",
                "h3 a",
                ".c-entry-box--compact__title a"
            ]
            
            total_links = 0
            for sel in article_selectors:
                total_links += page.locator(sel).count()
            
            if total_links > 0:
                print(f"[scraper]  Found {total_links} article links")
                
                # Scroll to load more content
                page.evaluate("window.scrollTo(0, document.body.scrollHeight / 3)")
                time.sleep(2)
                page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
                time.sleep(2)
                
                return True
            
            # Scroll and wait
            page.evaluate(f"window.scrollTo(0, {100 * attempt})")
            time.sleep(2)
            
        except Exception as e:
            print(f"[scraper] Loading check error: {e}")
            time.sleep(2)
    
    print("[scraper]  Timeout waiting for content, proceeding anyway...")
    return True

def debug_verge_structure(page):
    """Debug function to inspect The Verge DOM structure"""
    print("[scraper] Debugging The Verge page structure...")
    
    try:
        # Find all links first
        all_links = page.locator("a").all()
        article_links = []
        
        for link in all_links[:50]:  # Check first 50 links
            try:
                href = link.get_attribute("href")
                text = link.inner_text()[:100] if link.inner_text() else ""
                
                if href and ("/2024/" in href or "/2025/" in href):
                    article_links.append({
                        "href": href,
                        "text": text,
                        "parent": link.locator("..").get_attribute("class") or "no-class"
                    })
            except:
                continue
        
        print(f"[scraper] Found {len(article_links)} potential article links:")
        for i, link_info in enumerate(article_links[:3]):
            print(f"  {i+1}. {link_info['text'][:50]}...")
            print(f"     URL: {link_info['href']}")
        
        return article_links
    
    except Exception as e:
        print(f"[scraper] Debug error: {e}")
        return []

def get_verge_ai_links(page, base_url):
    """Special link extraction for The Verge AI section"""
    if not wait_for_verge_content(page):
        print("[scraper]  Page not ready, but attempting to find links...")
    
    # Additional scrolling to trigger lazy loading
    try:
        for i in range(3):
            page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {0.25 * (i + 1)})")
            time.sleep(1)
    except:
        pass
    
    # First, debug the page structure
    debug_links = debug_verge_structure(page)
    
    # If debug found links, extract them directly
    all_links = set()
    if debug_links:
        print("[scraper] Using debug-discovered links...")
        for link_info in debug_links:
            href = link_info['href']
            if href.startswith("/"):
                href = f"https://www.theverge.com{href}"
            
            if (href and 
                "theverge.com" in href and 
                ("/ai-artificial-intelligence/" in href or "/ai/" in href)):
                all_links.add(href)
    
    # Also try AI-specific selectors
    link_selectors = [
        # AI-specific links
        "a[href*='/ai-artificial-intelligence/']",
        "a[href*='/ai/']",
        # Year-specific links (but we'll filter for AI)
        "a[href*='/2024/']",
        "a[href*='/2025/']",
        # Heading-based selectors
        "h1 a", "h2 a", "h3 a", "h4 a", "h5 a", "h6 a",
        # Class-based selectors
        "[class*='title'] a",
        "[class*='headline'] a", 
        "[class*='entry'] a",
        "[class*='article'] a",
        "[class*='post'] a",
        "[class*='card'] a",
        # Data attribute selectors
        "[data-testid] a",
        # Generic article containers
        "article a",
        "main a",
        "[role='article'] a",
        # Verge-specific (legacy and current)
        ".duet--content-cards a",
        ".c-entry-box a",
        ".c-compact-river a"
    ]

    for sel in link_selectors:
        try:
            links = page.locator(sel).all()
            found_count = 0
            
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if not href:
                        continue
                    
                    # Make relative URLs absolute
                    if href.startswith("/"):
                        href = f"https://www.theverge.com{href}"
                    
                    # Filter for AI-specific links or recent articles
                    if (href and 
                        "theverge.com" in href and 
                        (("/ai-artificial-intelligence/" in href) or 
                         ("/ai/" in href) or
                         (("/2024/" in href or "/2025/" in href) and 
                          any(ai_term in href.lower() for ai_term in ['ai', 'artificial', 'intelligence', 'chatbot', 'gpt', 'openai'])))):
                        all_links.add(href)
                        found_count += 1
                        
                except Exception as e:
                    continue
            
            if found_count > 0:
                print(f"[scraper]  '{sel}': found {found_count} valid links")
                    
        except Exception as e:
            continue

    print(f"[scraper]  Found {len(all_links)} unique article links from The Verge AI")
    
    # Debug: print first few links
    for i, link in enumerate(list(all_links)[:3]):
        print(f"[scraper] Sample link {i+1}: {link}")
    
    return list(all_links)

def get_press_release_links(page, base_url):
    """Enhanced press release link detection for TechCrunch and The Verge."""
    
    time.sleep(5)
    
    is_blocked, reason = check_access_denied(page)
    if is_blocked:
        print(f"[scraper]  Page appears blocked - detected: {reason}")
        return []
    
    current_url = page.url.lower()
    
    # Special handling for The Verge AI section
    if 'theverge.com/ai-artificial-intelligence' in current_url:
        return get_verge_ai_links(page, base_url)
    
    print("[scraper] Waiting for dynamic content to load...")
    human_like_delay()
    
    simulate_human_behavior(page)
    time.sleep(3)
    
    try:
        # Scroll down slowly to trigger lazy loading
        for i in range(5):  # More scrolling for news sites
            scroll_position = (i + 1) * 400
            page.evaluate(f"window.scrollTo(0, {scroll_position})")
            time.sleep(random.uniform(1.0, 2.0))
        
        # Scroll to bottom
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(4)
        
        # Look for "Load More" or "Show More" buttons
        load_more_selectors = [
            "button:has-text('Load More')",
            "button:has-text('Show More')",
            "button:has-text('See More')",
            ".load-more",
            ".show-more",
            "[data-testid='load-more']"
        ]
        
        for selector in load_more_selectors:
            try:
                button = page.locator(selector)
                if button.count() > 0 and button.first.is_visible():
                    button.first.click()
                    print(f"[scraper]  Clicked load more button: {selector}")
                    time.sleep(3)
                    break
            except:
                continue
        
        # Final scroll
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(4)
        
    except Exception as e:
        print(f"[scraper] Scrolling failed: {e}")
    
    try:
        title = page.title()
        print(f"[scraper] Current page: {title}")
    except:
        pass
    
    # Site-specific link strategies for press releases and AI news
    if 'techcrunch.com' in current_url:
        link_strategies = [
            {"selector": "article h2 a, article h3 a", "description": "TechCrunch article headlines"},
            {"selector": ".post-block__title a", "description": "TechCrunch post block titles"},
            {"selector": ".post-block__title__link", "description": "TechCrunch post title links"},
            {"selector": "a[href*='/2024/'], a[href*='/2025/']", "description": "Recent year articles"},
            {"selector": ".river-block a", "description": "TechCrunch river layout"},
            {"selector": "article a[href*='techcrunch.com']", "description": "Article internal links"},
            {"selector": ".wp-block-tc23-post-picker a", "description": "TechCrunch post picker"},
            {"selector": "h2 a[href*='/'], h3 a[href*='/']", "description": "Headline links"},
        ]
    elif 'theverge.com' in current_url:
        link_strategies = [
            {"selector": "article h2 a, article h3 a", "description": "The Verge article headlines"},
            {"selector": ".c-entry-box--compact__title a", "description": "Verge entry box titles"},
            {"selector": "a[data-analytics-link='article']", "description": "Verge analytics tracked articles"},
            {"selector": ".duet--content-cards--content-card h3 a", "description": "Verge content cards"},
            {"selector": "article a[href*='/2024/'], article a[href*='/2025/']", "description": "Recent Verge articles"},
            {"selector": ".c-compact-river__entry h3 a", "description": "Verge compact river entries"},
            {"selector": "h2 a[href*='theverge.com'], h3 a[href*='theverge.com']", "description": "Internal Verge links"},
        ]
    else:
        # Generic news site strategies
        link_strategies = [
            {"selector": "article h1 a, article h2 a, article h3 a", "description": "Article headlines"},
            {"selector": ".post-title a, .entry-title a", "description": "Post titles"},
            {"selector": "a[href*='/2024/'], a[href*='/2025/']", "description": "Recent articles"},
            {"selector": ".news-item a, .press-item a", "description": "News/press items"},
            {"selector": "main a", "description": "Main content links"},
        ]
    
    all_links = set()
    debug_info = []
    
    for strategy in link_strategies:
        try:
            time.sleep(0.5)
            raw_links = page.locator(strategy["selector"]).evaluate_all("elements => elements.map(e => e.href)")
            
            print(f"[scraper] Testing selector '{strategy['selector']}': found {len(raw_links)} raw links")
            
            filtered_links = []
            for link in raw_links:
                if not link:
                    continue
                    
                if link.startswith('/'):
                    absolute_url = base_url.rstrip('/') + link
                elif link.startswith('http'):
                    absolute_url = link
                else:
                    absolute_url = urljoin(base_url, link)
                
                if is_press_release_url(absolute_url, base_url):
                    filtered_links.append(absolute_url)
            
            if filtered_links:
                print(f"[scraper]  Found {len(filtered_links)} valid links using: {strategy['description']}")
                for j, link in enumerate(filtered_links[:3]):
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
        print(f"[scraper]  Total unique press release URLs found: {len(final_links)}")
        print(f"[scraper] Debug summary: {'; '.join(debug_info)}")
        return final_links
    else:
        print("[scraper]  No press release links found with any strategy")
        return []

def is_press_release_url(url, base_url):
    """Filter for press release and AI-related articles."""
    url_lower = url.lower()
    parsed_url = urlparse(url_lower)
    path_segments = [seg for seg in parsed_url.path.split('/') if seg]
    
    # TechCrunch specific filtering
    if 'techcrunch.com' in url_lower:
        # Exclude category pages, author pages, etc.
        exclude_patterns = [
            '/category/', '/author/', '/tag/', '/page/',
            '/wp-content/', '/wp-admin/', '.css', '.js',
            'techcrunch.com/category', 'techcrunch.com/author',
            'techcrunch.com/tag', 'techcrunch.com/events'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Must be an actual article (has date in URL or is recent)
        if any(year in url_lower for year in ['2024', '2025']) or len(path_segments) >= 4:
            return True
        
        return False
    
    # The Verge specific filtering
    elif 'theverge.com' in url_lower:
        # Exclude non-article pages
        exclude_patterns = [
            '/authors/', '/tags/', '/categories/', '/pages/',
            'theverge.com/users', 'theverge.com/authors',
            '.css', '.js', '/rss', '/feed'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Must be an actual article with proper URL structure
        if len(path_segments) >= 3 and any(year in url_lower for year in ['2024', '2025']):
            return True
        
        # Check for typical Verge article URL patterns
        if re.match(r'.*/\d{4}/\d{1,2}/\d{1,2}/\d+/', url_lower):
            return True
        
        return False
    
    # Generic filtering for other news sites
    else:
        exclude_patterns = [
            'category', 'author', 'tag', 'page/', 'search',
            '/feed', '/rss', '.css', '.js', '/admin'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # Prefer URLs with years (2024, 2025) or longer paths
        if any(year in url_lower for year in ['2024', '2025']) or len(url.split('/')) > 4:
            return True
        
        return len(url) > len(base_url) + 15

def wait_for_content(page):
    """Try different strategies to wait for page content."""
    current_url = page.url.lower()

    if 'techcrunch.com' in current_url:
        wait_strategies = [
            {"selector": "article, .post-block", "timeout": 20000, "description": "TechCrunch articles"},
            {"selector": ".entry-content, .post-content", "timeout": 15000, "description": "TechCrunch content"},
            {"selector": ".wp-block-post-content", "timeout": 15000, "description": "WordPress content"},
            {"selector": "h1, .post-title", "timeout": 10000, "description": "Article title"},
            {"selector": "main, .main-content", "timeout": 10000, "description": "Main content"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs"}
        ]
    elif 'theverge.com' in current_url:
        wait_strategies = [
            {"selector": "article, .c-entry-content", "timeout": 20000, "description": "Verge articles"},
            {"selector": ".duet--article--standard", "timeout": 15000, "description": "Verge article standard"},
            {"selector": ".c-entry-content", "timeout": 15000, "description": "Verge entry content"},
            {"selector": "h1, .c-page-title", "timeout": 10000, "description": "Verge title"},
            {"selector": "main, .l-wrapper", "timeout": 10000, "description": "Verge main content"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs"}
        ]
    else:
        wait_strategies = [
            {"selector": "article, .article", "timeout": 20000, "description": "Article element"},
            {"selector": ".post-content, .entry-content", "timeout": 15000, "description": "Post content"},
            {"selector": "h1, .title", "timeout": 10000, "description": "Page title"},
            {"selector": "main, .main-content", "timeout": 10000, "description": "Main content"},
            {"selector": "p", "timeout": 5000, "description": "Paragraphs"}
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
    
    if 'theverge.com' in current_url:
        title_strategies = [
            "h1",
            ".c-page-title", 
            ".duet--article--title",
            "[data-testid='article-title']",
            "header h1"
        ]
    else:
        title_strategies = [
            "h1",
            ".post-title h1, .entry-title h1",
            ".c-page-title",
            ".hero-title",
            ".article-title h1",
            ".wp-block-post-title",
            ".post-title, .entry-title",
            "title",
            "header h1, header h2",
            ".main-title"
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
    current_url = page.url.lower()
    
    if 'theverge.com' in current_url:
        date_strategies = [
            {"selector": "time[datetime]", "attribute": "datetime"},
            {"selector": ".c-byline__item time", "attribute": "datetime"},
            {"selector": "[data-testid='article-date']", "attribute": "text"},
            {"selector": "time", "attribute": "datetime"},
            {"selector": "time", "attribute": "text"},
            {"selector": ".byline time", "attribute": "datetime"}
        ]
    else:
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
            {"selector": ".c-byline__item time", "attribute": "text"},
            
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
    
    if 'techcrunch.com' in current_url:
        content_strategies = [
            {"selector": ".entry-content p, .post-content p", "description": "TechCrunch post content"},
            {"selector": ".wp-block-post-content p", "description": "WordPress post content"},
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".article-content p", "description": "Article content paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
            {"selector": "p", "description": "All paragraphs"}
        ]
    elif 'theverge.com' in current_url:
        content_strategies = [
            {"selector": ".duet--article--dangerously-set-cms-markup p", "description": "Verge CMS content"},
            {"selector": ".c-entry-content p", "description": "Verge entry content"},
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".article-body p", "description": "Article body paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
            {"selector": "p", "description": "All paragraphs"}
        ]
    else:
        content_strategies = [
            {"selector": "article p", "description": "Article paragraphs"},
            {"selector": ".post-content p, .entry-content p", "description": "Post content paragraphs"},
            {"selector": ".content p, .main-content p", "description": "Main content paragraphs"},
            {"selector": "main p", "description": "Main element paragraphs"},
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

def is_press_release_content(title, content):
    """Check if the article is likely a press release or important AI news."""
    # Press release keywords
    pr_keywords = [
        'announces', 'launches', 'releases', 'unveils', 'introduces',
        'funding', 'investment', 'raises', 'series', 'round', 'million',
        'partnership', 'acquisition', 'merger', 'ipo', 'goes public',
        'press release', 'breaking', 'exclusive', 'closes', 'secures'
    ]
    
    # AI-related keywords
    ai_keywords = [
        'ai', 'artificial intelligence', 'machine learning', 'ml',
        'neural network', 'deep learning', 'chatbot', 'llm',
        'generative', 'openai', 'claude', 'gpt', 'gemini', 'chatgpt',
        'automation', 'robot', 'nlp', 'computer vision'
    ]
    
    title_lower = title.lower()
    content_lower = content.lower()
    
    # Check for press release indicators
    has_pr_keywords = any(keyword in title_lower or keyword in content_lower 
                         for keyword in pr_keywords)
    
    # Check for AI relevance
    has_ai_keywords = any(keyword in title_lower or keyword in content_lower 
                         for keyword in ai_keywords)
    
    return has_pr_keywords or has_ai_keywords

def scrape_recent_press_releases(url, use_stealth=None):
    """Main scraping function optimized for press releases."""
    results = []
    
    # Use stealth mode for better success with news sites
    if use_stealth is None:
        use_stealth = True
    
    with sync_playwright() as p:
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
                    '--disable-default-apps',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            )
            context = setup_browser_context(browser)
        else:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
        
        page = context.new_page()
        page.set_default_timeout(30000)

        print(f"[scraper] Opening: {url} (Stealth: {use_stealth})")
        try:
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    # Use 'domcontentloaded' for The Verge AI, 'networkidle' for others
                    if 'theverge.com/ai-artificial-intelligence' in url.lower():
                        page.goto(url, timeout=60000, wait_until='domcontentloaded')
                    else:
                        page.goto(url, timeout=60000, wait_until='domcontentloaded')
                    break
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    print(f"[scraper] Retry {attempt + 1} for {url}")
                    time.sleep(2)
            
            print("[scraper]  Page loaded successfully")
            
            handle_cookie_banner(page)
            
            is_blocked, reason = check_access_denied(page)
            if is_blocked:
                print(f"[scraper]  Access blocked for {url}: {reason}")
                context.close()
                browser.close()
                return results

            if not wait_for_content(page):
                print("[scraper]  Could not load initial page content")
                # Don't return here for The Verge, as it might still work
                if 'theverge.com' not in url.lower():
                    context.close()
                    browser.close()
                    return results

            post_links = get_press_release_links(page, url)
            
            if not post_links:
                print("[scraper]  No press release links found")
                context.close()
                browser.close()
                return results

            print(f"[scraper] Found {len(post_links)} potential articles to scrape")

            # Sort by URL to get recent posts first (URLs often contain dates)
            post_links.sort(reverse=True)

            # print(f"[scraper] Sorted {post_links} articles by URL")
            
            # Limit to recent articles
            max_articles = 5 if 'theverge.com' in url.lower() else 20
            post_links = post_links[:max_articles]
            print(f"[scraper] Processing top {len(post_links)} articles")

            for i, link in enumerate(post_links[:5]):
                try:
                    print(f"[scraper] Processing {i+1}/{len(post_links)}: {link}")
                    
                    if i > 0:
                        human_like_delay()
                    
                    # Use appropriate wait strategy based on site
                    if 'theverge.com' in link.lower():
                        page.goto(link, wait_until='domcontentloaded', timeout=30000)
                    else:
                        page.goto(link, timeout=30000)
                    
                    if not wait_for_content(page):
                        print(f"[scraper]  Could not load content for {link}")
                        # Don't skip for The Verge, try to extract anyway
                        if 'theverge.com' not in link.lower():
                            continue

                    title = extract_title(page)
                    publish_date = extract_date(page)
                    content = extract_content(page)

                    if content and len(content) > 50:
                        # Check if it's a press release or AI-related
                        if is_press_release_content(title, content):
                            content_chunks = split_content(content, chunk_size=1000)
                            
                            results.append({
                                "title": title,
                                "url": link,
                                "publish_date": publish_date,
                                "content_chunks": content_chunks,
                                "source": urlparse(url).netloc
                            })

                            print(f"[scraper]  PRESS RELEASE: {title[:50]}... ({len(content)} chars)")
                        else:
                            print(f"[scraper]  Not a press release: {title[:50]}...")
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
    
    # Save results to file
    with open("press-releases.txt", "a", encoding="utf-8") as f:
        for item in results:
            f.write(f"{'='*80}\n")
            f.write(f"title: {item.get('title', 'No title')}\n")
            f.write(f"url: {item['url']}\n")
            f.write(f"publish_date: {item['publish_date']}\n")
            f.write(f"content_chunks: {len(item['content_chunks'])} chunks\n")
            f.write(f"source: {item.get('source', 'Unknown')}\n")
            f.write(f"{'='*80}\n\n")
        
    return results

# Example usage:
if __name__ == "__main__":
    test_urls = [
        "https://www.theverge.com/ai-artificial-intelligence",
        "https://techcrunch.com/category/artificial-intelligence/",
        "https://techcrunch.com/latest/",
        "https://news.microsoft.com/source/topics/ai/",
        "https://news.microsoft.com/source/view-all/",
        "https://appian.com/about/explore/press-releases",
        "https://www.servicenow.com/company/media.html",
        "https://www.automationanywhere.com/company/press-room"
    ]
    
    for url in test_urls:
        print(f"\n{'='*60}")
        print(f"[scraper] Testing URL: {url}")
        print(f"{'='*60}")
        
        posts = scrape_recent_press_releases(url)
        
        # Save results
        with open("scraped_blog_posts_combined_final.txt", "a", encoding="utf-8") as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"SCRAPED FROM: {url}\n")
            f.write(f"TIMESTAMP: {datetime.now()}\n")
            f.write(f"{'='*60}\n")
            for post in posts:
                f.write(f"Title: {post['title']}\n")
                f.write(f"URL: {post['url']}\n")
                f.write(f"Publish Date: {post['publish_date']}\n")
                f.write(f"Content Chunks: {len(post['content_chunks'])} chunks\n")
                f.write(f"Source: {post['source']}\n")
                f.write("-" * 40 + "\n")
                for chunk in post['content_chunks']:
                    f.write(f"{chunk}\n\n")
                f.write("=" * 60 + "\n\n")
        
        print(f"[scraper] ✅ Successfully scraped {len(posts)} posts from {url}")