from django.contrib import admin
from .models import Product, PlatformLink, PriceHistory

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__username')
    list_filter = ('created_at', 'user')

@admin.register(PlatformLink)
class PlatformLinkAdmin(admin.ModelAdmin):
    list_display = ('platform_name', 'product', 'platform', 'last_price', 'last_checked')
    search_fields = ('platform_name', 'product__name')
    list_filter = ('platform', 'last_checked')

@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('platform_link', 'price', 'recorded_at')
    search_fields = ('platform_link__platform_name',)
    list_filter = ('platform_link', 'recorded_at')
