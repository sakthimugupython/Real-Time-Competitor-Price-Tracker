# Real-Time Competitor Price Tracker - Setup Guide

## Installation & Setup

### 1. Create and Activate Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install django requests beautifulsoup4
```

### 3. Run Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser (Optional - for Admin Panel)
```bash
python manage.py createsuperuser
```

### 5. Run Development Server
```bash
python manage.py runserver
```

Visit `http://localhost:8000` in your browser.

## Features

### Pages Included:
- **Product List**: View all products with SKU and your selling price in minimalist card layouts
- **Add Product**: Create new products to track
- **Product Detail**: View competitor comparison table with dynamic row coloring
- **Add Competitor**: Add competitors to track for each product
- **Price History Chart**: Visualize historical pricing trends with a line chart

### Color Palette:
- Warm Sand: #F6E7D8
- Soft Cream: #FFF9F2
- Deep Navy: #1D3557
- Teal Blue: #457B9D
- Accent Gold: #E9C46A

### Key Features:
✓ Clean, modern dashboard design
✓ Soft shadows and rounded cards
✓ Dynamic row coloring (red for lower prices, green for higher)
✓ "Fetch Latest Prices" action button
✓ Price history visualization with Chart.js
✓ Responsive design for mobile and desktop
✓ Professional typography and spacing

## Database Models

### Product
- name: Product name
- sku: Stock Keeping Unit (unique)
- your_price: Your selling price
- created_at: Creation timestamp
- updated_at: Last update timestamp

### Competitor
- product: Foreign key to Product
- name: Competitor name
- product_url: URL to competitor's product
- last_price: Last fetched price
- last_checked: Last price check timestamp

### PriceHistory
- product: Foreign key to Product
- price: Historical price
- recorded_at: When the price was recorded

## Admin Panel
Access the Django admin at `/admin/` to manage products, competitors, and price history directly.

## Next Steps
- Implement actual web scraping for competitor prices
- Add email notifications for price changes
- Create API endpoints for mobile app integration
- Add user authentication and multi-user support
