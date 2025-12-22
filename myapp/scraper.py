import requests
from bs4 import BeautifulSoup
from decimal import Decimal
import logging
import re
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import time

logger = logging.getLogger(__name__)

def fetch_competitor_price(url):
    """
    Fetch price from a competitor URL.
    Supports Amazon, Flipkart, eBay, Myntra, Snapdeal, and other e-commerce sites.
    Uses Selenium for JavaScript-heavy sites.
    """
    try:
        url_lower = url.lower()
        
        # Use Selenium for dynamic content sites
        if 'amazon' in url_lower or 'flipkart' in url_lower:
            price = fetch_with_selenium(url)
            if price:
                return price
        
        # Try regular requests for other sites
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Detect platform and use appropriate scraper
        if 'ebay' in url_lower:
            price = try_ebay_price(soup)
            if price:
                return price
        
        elif 'myntra' in url_lower:
            price = try_myntra_price(soup)
            if price:
                return price
        
        elif 'snapdeal' in url_lower:
            price = try_snapdeal_price(soup)
            if price:
                return price
        
        elif 'meesho' in url_lower:
            price = try_meesho_price(soup)
            if price:
                return price
        
        elif 'ajio' in url_lower:
            price = try_ajio_price(soup)
            if price:
                return price
        
        # Try generic price extraction for unknown platforms
        price = try_generic_price(soup)
        if price:
            return price
        
        return None
        
    except Exception as e:
        logger.error(f"Error fetching price from {url}: {str(e)}")
        return None


def fetch_with_selenium(url):
    """Fetch price using Selenium for JavaScript-heavy sites."""
    driver = None
    try:
        # Setup Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # Create driver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Load page
        driver.get(url)
        
        # Wait for page to load
        time.sleep(3)
        
        # Get page source
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Detect platform
        url_lower = url.lower()
        
        if 'amazon' in url_lower:
            price = try_amazon_price_selenium(soup, driver)
            if price:
                return price
        
        elif 'flipkart' in url_lower:
            price = try_flipkart_price_selenium(soup, driver)
            if price:
                return price
        
        return None
        
    except Exception as e:
        logger.error(f"Error in Selenium scraper: {str(e)}")
        return None
    finally:
        if driver:
            driver.quit()


def try_amazon_price_selenium(soup, driver):
    """Extract price from Amazon using Selenium - focuses on main product price."""
    try:
        # Amazon specific selectors for the main product price
        amazon_selectors = [
            ('span.a-price-whole', 'Amazon price whole'),
            ('span[data-a-color="price"]', 'Amazon data price'),
            ('span.a-price', 'Amazon price span'),
        ]
        
        for selector, desc in amazon_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    # Get the first visible element (usually the main price)
                    for element in elements:
                        if element.is_displayed():
                            price_text = element.text.strip()
                            price = extract_price_from_text(price_text)
                            if price and 1000 <= price <= 500000:  # Reasonable product price range
                                logger.info(f"Found Amazon price via {desc}: {price}")
                                return price
            except Exception as e:
                logger.debug(f"Amazon selector {desc} failed: {str(e)}")
        
        # Last resort: look for the largest price on the page (usually the product price)
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 1000 <= p <= 500000]
            if valid_prices:
                # Return the largest price (usually the main product price)
                largest_price = max(valid_prices)
                logger.info(f"Found Amazon price from page text: {largest_price}")
                return largest_price
    except Exception as e:
        logger.error(f"Error in Amazon Selenium scraper: {str(e)}")
    
    return None


def try_flipkart_price_selenium(soup, driver):
    """Extract price from Flipkart using Selenium - focuses on main product price."""
    try:
        # Flipkart specific selectors for the main product price
        flipkart_selectors = [
            ('div._30jeq3._16Jk6d', 'Flipkart main price'),
            ('span._16Jk6d', 'Flipkart price span'),
            ('div._25b18c', 'Flipkart price div'),
            ('span._3qQ9m1', 'Flipkart new price'),
        ]
        
        for selector, desc in flipkart_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    # Get the first visible element
                    for element in elements:
                        if element.is_displayed():
                            price_text = element.text.strip()
                            price = extract_price_from_text(price_text)
                            if price and 1000 <= price <= 500000:  # Reasonable product price range
                                logger.info(f"Found Flipkart price via {desc}: {price}")
                                return price
            except Exception as e:
                logger.debug(f"Flipkart selector {desc} failed: {str(e)}")
        
        # Last resort: look for the largest price on the page
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 1000 <= p <= 500000]
            if valid_prices:
                # Return the largest price (usually the main product price)
                largest_price = max(valid_prices)
                logger.info(f"Found Flipkart price from page text: {largest_price}")
                return largest_price
    except Exception as e:
        logger.error(f"Error in Flipkart Selenium scraper: {str(e)}")
    
    return None


def try_amazon_price(soup, url):
    """Extract price from Amazon product page with multiple strategies."""
    try:
        # Strategy 1: Look for price in span with data-a-color="price"
        price_span = soup.find('span', {'data-a-color': 'price'})
        if price_span:
            price_text = price_span.get_text(strip=True)
            price = extract_price_from_text(price_text)
            if price and price > 100:
                return price
        
        # Strategy 2: Look for price in span.a-price-whole
        price_whole = soup.find('span', {'class': 'a-price-whole'})
        if price_whole:
            price_text = price_whole.get_text(strip=True)
            price = extract_price_from_text(price_text)
            if price and price > 100:
                return price
        
        # Strategy 3: Look for price in div with class containing "price"
        price_divs = soup.find_all('div', {'class': re.compile(r'.*price.*', re.I)})
        for div in price_divs:
            price_text = div.get_text(strip=True)
            price = extract_price_from_text(price_text)
            if price and price > 100:
                return price
        
        # Strategy 4: Look for price in span with class containing "price"
        price_spans = soup.find_all('span', {'class': re.compile(r'.*price.*', re.I)})
        for span in price_spans:
            price_text = span.get_text(strip=True)
            price = extract_price_from_text(price_text)
            if price and price > 100:
                return price
        
        # Strategy 5: Look for price in specific Amazon selectors
        amazon_selectors = [
            'span.a-price',
            'div.a-price-range',
            'span[data-a-size="b"]',
            'span.a-size-base-plus',
        ]
        for selector in amazon_selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Strategy 6: Search for rupee symbol in entire page
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            # Filter for reasonable product prices (between 100 and 1000000)
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                # Return the first reasonable price (usually the product price)
                return valid_prices[0]
        
    except Exception as e:
        logger.error(f"Error in Amazon scraper: {str(e)}")
    
    return None


def try_flipkart_price(soup):
    """Extract price from Flipkart product page."""
    try:
        # Flipkart price selectors (updated for current structure)
        selectors = [
            'div._30jeq3._16Jk6d',
            'span._16Jk6d',
            'div._1vC4OE',
            'div._25b18c',
            'span._25b18c',
            'span[class*="price"]',
            'div[class*="price"]',
            'span._1vC4OE',
            'div._3qQ9m1',
            'span._3qQ9m1',
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Fallback: search page text for all prices
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                # Return the first valid price (usually the product price)
                return valid_prices[0]
    except Exception as e:
        logger.error(f"Error in Flipkart scraper: {str(e)}")
    
    return None


def try_ebay_price(soup):
    """Extract price from eBay product page."""
    try:
        # eBay price selectors
        selectors = [
            'span.BOLD',
            'span[itemprop="price"]',
            'div.vi-VR-cvipPrice',
            'span.notranslate.vi-VR-cvipPrice',
            'div[class*="price"]',
            'span[class*="price"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                # eBay uses $ but we need to convert to INR or extract if already in INR
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Search page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in eBay scraper: {str(e)}")
    
    return None


def try_myntra_price(soup):
    """Extract price from Myntra product page."""
    try:
        # Myntra price selectors
        selectors = [
            'span.productCardPrice',
            'span[class*="price"]',
            'div[class*="price"]',
            'span.discountedPriceText',
            'span.sellingPrice'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Search page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in Myntra scraper: {str(e)}")
    
    return None


def try_snapdeal_price(soup):
    """Extract price from Snapdeal product page."""
    try:
        # Snapdeal price selectors
        selectors = [
            'span.discountedPriceText',
            'span.sellingPrice',
            'span[class*="price"]',
            'div[class*="price"]',
            'span.productPrice'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Search page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in Snapdeal scraper: {str(e)}")
    
    return None


def try_meesho_price(soup):
    """Extract price from Meesho product page."""
    try:
        # Meesho price selectors
        selectors = [
            'span[class*="price"]',
            'div[class*="price"]',
            'span.productPrice',
            'div.productPrice'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Search page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in Meesho scraper: {str(e)}")
    
    return None


def try_ajio_price(soup):
    """Extract price from AJIO product page."""
    try:
        # AJIO price selectors
        selectors = [
            'span[class*="price"]',
            'div[class*="price"]',
            'span.productPrice',
            'div.productPrice',
            'span.sellingPrice'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Search page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in AJIO scraper: {str(e)}")
    
    return None


def try_generic_price(soup):
    """Try to extract price using generic selectors."""
    try:
        # Common price selectors
        selectors = [
            'span.price',
            'div.price',
            'span.product-price',
            'div.product-price',
            'span.current-price',
            'span.sale-price',
            'span[data-price]',
            'div[data-price]',
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 100:
                    return price
        
        # Last resort: search entire page text
        page_text = soup.get_text()
        prices = extract_all_prices_from_text(page_text)
        if prices:
            valid_prices = [p for p in prices if 100 <= p <= 1000000]
            if valid_prices:
                return min(valid_prices)
    except Exception as e:
        logger.error(f"Error in generic price scraper: {str(e)}")
    
    return None


def extract_price_from_text(text):
    """
    Extract a single price value from text.
    Supports INR (₹) and other common formats.
    """
    if not text:
        return None
    
    text = text.strip()
    
    # Patterns for INR prices
    patterns = [
        r'₹\s*([0-9,]+(?:\.[0-9]{2})?)',
        r'Rs\.?\s*([0-9,]+(?:\.[0-9]{2})?)',
        r'([0-9,]+(?:\.[0-9]{2})?)\s*₹',
        r'₹([0-9,]+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            price_str = match.group(1).replace(',', '')
            try:
                price = Decimal(price_str)
                if price > 0:
                    return price
            except:
                pass
    
    return None


def extract_all_prices_from_text(text):
    """
    Extract all price values from text.
    Returns a list of prices found, filtered to reasonable ranges.
    """
    if not text:
        return []
    
    prices = []
    
    # Patterns for INR prices
    patterns = [
        r'₹\s*([0-9,]+(?:\.[0-9]{2})?)',
        r'Rs\.?\s*([0-9,]+(?:\.[0-9]{2})?)',
        r'([0-9,]+(?:\.[0-9]{2})?)\s*₹',
        r'₹([0-9,]+)',
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text)
        for match in matches:
            price_str = match.group(1).replace(',', '')
            try:
                price = Decimal(price_str)
                # Filter out unreasonable prices (too small or too large)
                if 500 <= price <= 500000:  # Reasonable product price range
                    prices.append(price)
            except:
                pass
    
    # Remove duplicates and sort
    unique_prices = sorted(list(set(prices)))
    
    # Return only the most likely prices (filter out outliers)
    if len(unique_prices) > 5:
        # If too many prices, return the middle ones (likely the product price)
        return unique_prices[len(unique_prices)//4:3*len(unique_prices)//4]
    
    return unique_prices
