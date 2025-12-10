from django.contrib import admin
from .models import Product, Competitor, PriceHistory

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'your_price', 'created_at')
    search_fields = ('name', 'sku')
    list_filter = ('created_at',)

@admin.register(Competitor)
class CompetitorAdmin(admin.ModelAdmin):
    list_display = ('name', 'product', 'last_price', 'last_checked')
    search_fields = ('name', 'product__name')
    list_filter = ('product', 'last_checked')

@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('product', 'price', 'recorded_at')
    search_fields = ('product__name',)
    list_filter = ('product', 'recorded_at')
