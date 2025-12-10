from django import template

register = template.Library()

@register.filter
def price_difference(competitor_price, your_price):
    """Calculate the price difference between competitor and your price."""
    if competitor_price is None or your_price is None:
        return None
    try:
        diff = float(competitor_price) - float(your_price)
        return abs(diff)
    except (ValueError, TypeError):
        return None
