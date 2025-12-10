from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.utils import timezone
from .models import Product, Competitor, PriceHistory
from .scraper import fetch_competitor_price
from datetime import timedelta
import json
import logging

logger = logging.getLogger(__name__)

def product_list(request):
    products = Product.objects.all()
    return render(request, 'myapp/product_list.html', {'products': products})

def add_product(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        sku = request.POST.get('sku')
        your_price = request.POST.get('your_price')
        
        Product.objects.create(
            name=name,
            sku=sku,
            your_price=your_price
        )
        return redirect('product_list')
    
    return render(request, 'myapp/add_product.html')

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    competitors = product.competitors.all()
    price_history = product.price_history.all().order_by('recorded_at')
    
    # Calculate price differences for each competitor
    for competitor in competitors:
        if competitor.last_price:
            competitor.price_diff = abs(float(competitor.last_price) - float(product.your_price))
        else:
            competitor.price_diff = None
    
    context = {
        'product': product,
        'competitors': competitors,
        'price_history': price_history,
    }
    return render(request, 'myapp/product_detail.html', context)

def add_competitor(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        product_url = request.POST.get('product_url')
        
        Competitor.objects.create(
            product=product,
            name=name,
            product_url=product_url
        )
        return redirect('product_detail', product_id=product_id)
    
    return render(request, 'myapp/add_competitor.html', {'product': product})

@require_http_methods(["POST"])
def fetch_prices(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    competitors = product.competitors.all()
    
    for competitor in competitors:
        # Fetch the price from competitor URL
        price = fetch_competitor_price(competitor.product_url)
        
        if price:
            competitor.last_price = price
        
        competitor.last_checked = timezone.now()
        competitor.save()
    
    # Record your price in history
    PriceHistory.objects.create(
        product=product,
        price=product.your_price
    )
    
    return redirect('product_detail', product_id=product_id)

def price_history_data(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    history = product.price_history.all().order_by('recorded_at')
    
    data = {
        'labels': [h.recorded_at.strftime('%Y-%m-%d %H:%M') for h in history],
        'prices': [float(h.price) for h in history],
    }
    
    return JsonResponse(data)


@require_http_methods(["POST"])
def update_competitor_price(request, competitor_id):
    """Manually update a competitor's price."""
    competitor = get_object_or_404(Competitor, id=competitor_id)
    price = request.POST.get('price')
    
    if price:
        try:
            competitor.last_price = price
            competitor.last_checked = timezone.now()
            competitor.save()
        except Exception as e:
            logger.error(f"Error updating competitor price: {str(e)}")
    
    return redirect('product_detail', product_id=competitor.product.id)
