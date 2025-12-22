from django.db import models
from django.utils import timezone

class Product(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='products', null=True, blank=True)
    name = models.CharField(max_length=255)
    image_url = models.URLField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-updated_at']


class PlatformLink(models.Model):
    PLATFORMS = [
        ('amazon', 'Amazon'),
        ('flipkart', 'Flipkart'),
        ('ebay', 'eBay'),
        ('myntra', 'Myntra'),
        ('snapdeal', 'Snapdeal'),
        ('meesho', 'Meesho'),
        ('ajio', 'AJIO'),
        ('other', 'Other'),
    ]
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='platform_links')
    platform = models.CharField(max_length=20, choices=PLATFORMS)
    platform_name = models.CharField(max_length=255)  # e.g., "Amazon India", "Flipkart"
    product_url = models.URLField()
    last_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    last_checked = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.platform_name} - {self.product.name}"

    class Meta:
        ordering = ['platform']
        unique_together = ('product', 'product_url')


class PriceHistory(models.Model):
    platform_link = models.ForeignKey(PlatformLink, on_delete=models.CASCADE, related_name='price_history', null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.platform_link.platform_name if self.platform_link else 'Unknown'} - {self.price} on {self.recorded_at}"

    class Meta:
        ordering = ['recorded_at']
