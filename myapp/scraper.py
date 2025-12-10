import requests
from bs4 import BeautifulSoup
from decimal import Decimal
import logging
import re

logger = logging.getLogger(__name__)

def fetch_competitor_price(url):
    """
    Fetch price from a competitor URL.
    This is a basic implementation that can be extended with specific scrapers for different sites.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try site-specific scrapers first
        price = try_amazon_price(soup)
        if price:
            return price
        
        price = try_flipkart_price(soup)
        if price:
            return price
        
        # Try common price selectors with better filtering
        price_selectors = [
            ('span[data-a-color="price"]', 'amazon'),  # Amazon
            ('div._30jeq3._16Jk6d', 'flipkart'),  # Flipkart
            ('span.a-price-whole', 'amazon'),
            ('span.product-price', None),
            ('span.current-price', None),
            ('span.sale-price', None),
            ('div.product-price', None),
            ('span[class*="price"]', None),
        ]
        
        for selector, site in price_selectors:
            price_elements = soup.select(selector)
            for price_element in price_elements:
                price_text = price_element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 0:
                    return price
        
        return None
        
    except Exception as e:
        logger.error(f"Error fetching price from {url}: {str(e)}")
        return None


def try_amazon_price(soup):
    """Extract price from Amazon product page."""
    try:
        # Amazon price in span with data-a-color="price"
        price_span = soup.find('span', {'data-a-color': 'price'})
        if price_span:
            price_text = price_span.get_text(strip=True)
            price = extract_price_from_text(price_text)
            if price and price > 0:
                return price
        
        # Alternative Amazon selectors
        for selector in ['span.a-price-whole', 'span.a-price-fraction']:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 0:
                    return price
    except:
        pass
    
    return None


def try_flipkart_price(soup):
    """Extract price from Flipkart product page."""
    try:
        # Flipkart price selectors
        for selector in ['div._30jeq3._16Jk6d', 'span._16Jk6d', 'div._1vC4OE']:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = extract_price_from_text(price_text)
                if price and price > 0:
                    return price
    except:
        pass
    
    return None


def extract_price_from_text(text):
    """
    Extract price value from text containing currency symbols.
    Supports INR (₹) and other common formats.
    Returns the largest valid price found (to avoid picking up small numbers).
    """
    if not text:
        return None
    
    # Remove extra whitespace
    text = text.strip()
    
    # Pattern for INR prices (₹ or Rs.)
    patterns = [
        r'₹\s*([0-9,]+(?:\.[0-9]{2})?)',  # ₹ symbol
        r'Rs\.?\s*([0-9,]+(?:\.[0-9]{2})?)',  # Rs. or Rs
        r'([0-9,]+(?:\.[0-9]{2})?)\s*₹',  # Price before ₹
        r'₹([0-9,]+)',  # ₹ with just numbers
    ]
    
    prices = []
    
    for pattern in patterns:
        matches = re.finditer(pattern, text)
        for match in matches:
            price_str = match.group(1).replace(',', '')
            try:
                price = Decimal(price_str)
                if price > 0:
                    prices.append(price)
            except:
                pass
    
    # Return the largest price found (usually the main product price, not tax or shipping)
    if prices:
        return max(prices)
    
    return None
