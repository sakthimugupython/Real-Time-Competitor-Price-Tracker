from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Product, PlatformLink, PriceHistory
from .scraper import fetch_competitor_price
from datetime import timedelta
import json
import logging

logger = logging.getLogger(__name__)

def register(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('register')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return redirect('register')
        
        user = User.objects.create_user(username=username, email=email, password=password)
        messages.success(request, 'Account created successfully! Please log in.')
        return redirect('login')
    
    return render(request, 'myapp/register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect('product_list')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'myapp/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


def profile(request):
    if not request.user.is_authenticated:
        return redirect('login')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        
        user = request.user
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.save()
        
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    
    context = {
        'user': request.user,
        'products_count': Product.objects.filter(user=request.user).count() if hasattr(Product, 'user') else Product.objects.count(),
    }
    return render(request, 'myapp/profile.html', context)


@login_required
def product_list(request):
    products = Product.objects.filter(user=request.user)
    return render(request, 'myapp/product_list.html', {'products': products})

@login_required
def add_product(request):
    if request.method == 'POST':
        product_url = request.POST.get('product_url')
        platform_name = request.POST.get('platform_name')
        
        if not product_url or not platform_name:
            messages.error(request, 'Please provide both product URL and platform name.')
            return redirect('add_product')
        
        try:
            # Fetch product info and price from the URL
            price = fetch_competitor_price(product_url)
            
            # Detect platform from URL
            platform = detect_platform(product_url)
            
            # Create product with extracted info
            product = Product.objects.create(
                user=request.user,
                name=platform_name,
                description=f"Product from {platform_name}"
            )
            
            # Add the first platform link
            PlatformLink.objects.create(
                product=product,
                platform=platform,
                platform_name=platform_name,
                product_url=product_url,
                last_price=price
            )
            
            messages.success(request, 'Product added successfully! Add more platforms to compare.')
            return redirect('product_detail', product_id=product.id)
        except Exception as e:
            messages.error(request, f'Error adding product: {str(e)}')
            return redirect('add_product')
    
    return render(request, 'myapp/add_product.html')

@login_required
def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, user=request.user)
    platform_links = product.platform_links.all()
    
    # Calculate price differences and find min/max prices
    min_price = None
    max_price = None
    
    for link in platform_links:
        if link.last_price:
            if min_price is None or link.last_price < min_price:
                min_price = link.last_price
            if max_price is None or link.last_price > max_price:
                max_price = link.last_price
    
    # Add price difference info to each link
    for link in platform_links:
        if link.last_price and min_price:
            link.price_diff = float(link.last_price) - float(min_price)
            link.is_cheapest = link.last_price == min_price
            link.is_expensive = link.last_price == max_price
        else:
            link.price_diff = None
            link.is_cheapest = False
            link.is_expensive = False
    
    context = {
        'product': product,
        'platform_links': platform_links,
        'min_price': min_price,
        'max_price': max_price,
    }
    return render(request, 'myapp/product_detail.html', context)

@login_required
def add_competitor(request, product_id):
    product = get_object_or_404(Product, id=product_id, user=request.user)
    
    if request.method == 'POST':
        platform_name = request.POST.get('platform_name')
        product_url = request.POST.get('product_url')
        
        if not platform_name or not product_url:
            messages.error(request, 'Please provide both platform name and product URL.')
            return redirect('add_competitor', product_id=product_id)
        
        try:
            # Check if URL already exists for this product
            if PlatformLink.objects.filter(product=product, product_url=product_url).exists():
                messages.warning(request, 'This product URL is already added.')
                return redirect('product_detail', product_id=product_id)
            
            # Fetch price from the URL
            price = fetch_competitor_price(product_url)
            
            # Detect platform
            platform = detect_platform(product_url)
            
            # Create platform link
            PlatformLink.objects.create(
                product=product,
                platform=platform,
                platform_name=platform_name,
                product_url=product_url,
                last_price=price
            )
            
            messages.success(request, f'Platform added successfully! Price: ₹{price if price else "Not fetched"}')
            return redirect('product_detail', product_id=product_id)
        except Exception as e:
            messages.error(request, f'Error adding platform: {str(e)}')
            return redirect('add_competitor', product_id=product_id)
    
    return render(request, 'myapp/add_competitor.html', {'product': product})

def detect_platform(url):
    """Detect e-commerce platform from URL."""
    url_lower = url.lower()
    
    if 'amazon' in url_lower:
        return 'amazon'
    elif 'flipkart' in url_lower:
        return 'flipkart'
    elif 'ebay' in url_lower:
        return 'ebay'
    elif 'myntra' in url_lower:
        return 'myntra'
    elif 'snapdeal' in url_lower:
        return 'snapdeal'
    elif 'meesho' in url_lower:
        return 'meesho'
    elif 'ajio' in url_lower:
        return 'ajio'
    else:
        return 'other'


@login_required
@require_http_methods(["POST"])
def fetch_prices(request, product_id):
    product = get_object_or_404(Product, id=product_id, user=request.user)
    platform_links = product.platform_links.all()
    
    success_count = 0
    for link in platform_links:
        try:
            # Fetch the price from platform URL
            price = fetch_competitor_price(link.product_url)
            
            if price:
                link.last_price = price
                success_count += 1
                logger.info(f"Successfully fetched price {price} for {link.platform_name}")
            else:
                logger.warning(f"Could not extract price from {link.product_url}")
            
            link.last_checked = timezone.now()
            link.save()
        except Exception as e:
            logger.error(f"Error fetching price for {link.platform_name}: {str(e)}")
            link.last_checked = timezone.now()
            link.save()
    
    # Record price history for each platform
    for link in platform_links:
        if link.last_price:
            PriceHistory.objects.create(
                platform_link=link,
                price=link.last_price
            )
    
    if success_count > 0:
        messages.success(request, f'Successfully fetched prices for {success_count} competitor(s)!')
    else:
        messages.warning(request, 'Could not fetch prices. Please check the URLs or try manual entry.')
    
    return redirect('product_detail', product_id=product_id)

@login_required
def price_history_data(request, product_id):
    product = get_object_or_404(Product, id=product_id, user=request.user)
    platform_links = product.platform_links.all()
    
    data = {}
    for link in platform_links:
        history = link.price_history.all().order_by('recorded_at')
        data[link.platform_name] = {
            'labels': [h.recorded_at.strftime('%Y-%m-%d %H:%M') for h in history],
            'prices': [float(h.price) for h in history],
        }
    
    return JsonResponse(data)


@login_required
@require_http_methods(["POST"])
def update_competitor_price(request, link_id):
    """Manually update a platform link's price."""
    link = get_object_or_404(PlatformLink, id=link_id, product__user=request.user)
    price = request.POST.get('price')
    
    if price:
        try:
            link.last_price = price
            link.last_checked = timezone.now()
            link.save()
            messages.success(request, f'Price updated for {link.platform_name}!')
        except Exception as e:
            logger.error(f"Error updating platform price: {str(e)}")
            messages.error(request, 'Error updating price. Please try again.')
    
    return redirect('product_detail', product_id=link.product.id)
