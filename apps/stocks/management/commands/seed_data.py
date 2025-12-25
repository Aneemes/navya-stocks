import uuid
import random
from decimal import Decimal
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from faker import Faker

from apps.accounts.models import User, APIKey
from apps.stocks.models import Stock
from apps.pricing.models import StockPrice
from apps.watchlists.models import Watchlist, WatchlistItem
from apps.notifications.models import PriceAlert, Notification

class Command(BaseCommand):
    help = 'Seed the database with sample data'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=5,
            help='Number of users to create'
        )
        parser.add_argument(
            '--stocks',
            type=int,
            default=20,
            help='Number of stocks to create'
        )
        parser.add_argument(
            '--prices',
            type=int,
            default=100,
            help='Number of price points per stock'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before seeding'
        )
    
    def handle(self, *args, **options):
        fake = Faker()
        
        # Clear data if requested
        if options['clear']:
            self.stdout.write(self.style.WARNING('Clearing existing data...'))
            self._clear_data()
        
        # Seed users
        users = self._seed_users(fake, options['users'])
        self.stdout.write(self.style.SUCCESS(f"Created {len(users)} users"))
        
        # Seed stocks
        stocks = self._seed_stocks(options['stocks'])
        self.stdout.write(self.style.SUCCESS(f"Created {len(stocks)} stocks"))
        
        # Seed stock prices
        prices_count = self._seed_prices(stocks, options['prices'])
        self.stdout.write(self.style.SUCCESS(f"Created {prices_count} price points"))
        
        # Seed watchlists and items
        watchlists_count, items_count = self._seed_watchlists(users, stocks)
        self.stdout.write(self.style.SUCCESS(
            f"Created {watchlists_count} watchlists with {items_count} items"
        ))
        
        # Seed price alerts
        alerts_count = self._seed_alerts(users, stocks)
        self.stdout.write(self.style.SUCCESS(f"Created {alerts_count} price alerts"))
        
        # Seed notifications
        notifications_count = self._seed_notifications(users)
        self.stdout.write(self.style.SUCCESS(f"Created {notifications_count} notifications"))
        
        self.stdout.write(self.style.SUCCESS('\nSeeding completed successfully!'))
    
    def _clear_data(self):
        """Clear all seeded data"""
        Notification.objects.all().delete()
        PriceAlert.objects.all().delete()
        WatchlistItem.objects.all().delete()
        Watchlist.objects.all().delete()
        StockPrice.objects.all().delete()
        APIKey.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        Stock.objects.all().delete()
    
    def _seed_users(self, fake, count):
        """Seed users with API keys"""
        users = []
        tiers = [User.AccountTier.STANDARD, User.AccountTier.PREMIUM, User.AccountTier.ADMIN]
        
        for i in range(count):
            user = User.objects.create_user(
                email=f"user{i+1}@example.com",
                password="testpass123",
                full_name=fake.name(),
                account_tier=random.choice(tiers),
                timezone=random.choice(['UTC', 'America/New_York', 'Europe/London', 'Asia/Kathmandu', 'Asia/Kolkata']),
                preferred_currency=random.choice(['USD', 'EUR', 'GBP', 'NPR', 'INR'])
            )
            
            # Create API keys for each user
            for j in range(random.randint(1, 3)):
                APIKey.objects.create(
                    user=user,
                    name=f"API Key {j+1}",
                    key=fake.sha256(),
                    is_active=random.choice([True, True, True, False]),  # Mostly active
                    expires_at=timezone.now() + timedelta(days=random.randint(30, 365))
                )
            
            users.append(user)
        
        return users
    
    def _seed_stocks(self, count):
        """Seed stocks"""
        stocks = []
        stock_symbols = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'JPM', 'V', 'JNJ', 'WMT',
            'PG', 'MA', 'INTC', 'ADBE', 'CRM', 'NFLX', 'META', 'AVGO', 'COST', 'MU'
        ]
        
        stock_names = [
            'Apple Inc', 'Microsoft Corporation', 'Alphabet Inc', 'Amazon.com Inc',
            'NVIDIA Corporation', 'Tesla Inc', 'JPMorgan Chase', 'Visa Inc',
            'Johnson & Johnson', 'Walmart Inc', 'Procter & Gamble', 'Mastercard Inc',
            'Intel Corporation', 'Adobe Inc', 'Salesforce Inc', 'Netflix Inc',
            'Meta Platforms Inc', 'Broadcom Inc', 'Costco Wholesale', 'Micron Technology'
        ]
        
        exchanges = [Stock.Exchange.NYSE, Stock.Exchange.NASDAQ]
        
        for i in range(min(count, len(stock_symbols))):
            stock = Stock.objects.create(
                symbol=stock_symbols[i],
                name=stock_names[i],
                exchange=random.choice(exchanges),
                currency=random.choice(['USD', 'EUR']),
                is_active=True,
                metadata={
                    'sector': random.choice(['Technology', 'Finance', 'Healthcare', 'Retail']),
                    'market_cap': f"${random.randint(100, 5000)}B"
                }
            )
            stocks.append(stock)
        
        return stocks
    
    def _seed_prices(self, stocks, prices_per_stock):
        """Seed stock prices"""
        price_count = 0
        
        for stock in stocks:
            # Generate historical prices for the last 6 months
            base_price = Decimal(random.randint(50, 500))
            now = timezone.now()
            
            prices = []
            for days_ago in range(prices_per_stock, 0, -1):
                # Random walk for realistic price movement
                change = Decimal(random.uniform(-2, 2))
                base_price = max(base_price + change, Decimal('1'))
                
                price_obj = StockPrice(
                    stock=stock,
                    price=base_price.quantize(Decimal('0.01')),
                    volume=random.randint(1000000, 100000000),
                    source=random.choice(
                        [StockPrice.Source.API, StockPrice.Source.API, StockPrice.Source.WEBHOOK]
                    ),
                    timestamp=now - timedelta(days=days_ago, hours=random.randint(0, 23))
                )
                prices.append(price_obj)
            
            StockPrice.objects.bulk_create(prices, ignore_conflicts=True)
            price_count += len(prices)
        
        return price_count
    
    def _seed_watchlists(self, users, stocks):
        """Seed watchlists and items"""
        watchlist_names = [
            'Portfolio', 'Tech Stocks', 'Growth Stocks', 'Favorites', 'Watchlist',
            'Dividend Payers', 'Blue Chips', 'Short Term', 'Speculative', 'Retirement'
        ]
        
        watchlists = []
        items = []
        
        for user in users:
            # Create 2-4 watchlists per user
            num_watchlists = random.randint(2, 4)
            # Ensure unique names by sampling from the list
            selected_names = random.sample(watchlist_names, min(num_watchlists, len(watchlist_names)))
            
            for i, name in enumerate(selected_names):
                is_default = i == 0
                watchlist = Watchlist.objects.create(
                    user=user,
                    name=name,
                    is_default=is_default
                )
                watchlists.append(watchlist)
                
                # Add 3-8 stocks to each watchlist
                num_items = random.randint(3, 8)
                selected_stocks = random.sample(stocks, min(num_items, len(stocks)))
                
                for stock in selected_stocks:
                    item = WatchlistItem.objects.create(
                        watchlist=watchlist,
                        stock=stock,
                        alert_thresholds={
                            'high': str(random.randint(100, 500)),
                            'low': str(random.randint(50, 200))
                        },
                        notes=random.choice([
                            'Strong performer',
                            'Monitor for entry',
                            'Long-term hold',
                            'Technical breakout',
                            ''
                        ])
                    )
                    items.append(item)
        
        return len(watchlists), len(items)
    
    def _seed_alerts(self, users, stocks):
        """Seed price alerts"""
        alerts = []
        
        for user in users:
            # Create 2-5 alerts per user
            num_alerts = random.randint(2, 5)
            selected_stocks = random.sample(stocks, min(num_alerts, len(stocks)))
            
            for stock in selected_stocks:
                alert_type = random.choice([
                    PriceAlert.ThresholdType.ABOVE,
                    PriceAlert.ThresholdType.BELOW,
                    PriceAlert.ThresholdType.PERCENTAGE_CHANGE
                ])
                
                threshold_value = Decimal(random.randint(50, 500))
                if alert_type == PriceAlert.ThresholdType.PERCENTAGE_CHANGE:
                    threshold_value = Decimal(random.uniform(1, 10))
                
                alert = PriceAlert.objects.create(
                    user=user,
                    stock=stock,
                    threshold_type=alert_type,
                    threshold_value=threshold_value,
                    status=random.choice([PriceAlert.Status.ACTIVE, PriceAlert.Status.ACTIVE, PriceAlert.Status.TRIGGERED]),
                    is_active=True,
                    notify_email=random.choice([True, True, False]),
                    notify_webhook=random.choice([True, False, False]),
                    webhook_url=f"https://example.com/webhook/{uuid.uuid4()}" if random.choice([True, False]) else "",
                    expires_at=timezone.now() + timedelta(days=random.randint(30, 365))
                )
                alerts.append(alert)
        
        return len(alerts)
    
    def _seed_notifications(self, users):
        """Seed notifications"""
        notifications = []
        
        for user in users:
            # Create 3-8 notifications per user
            num_notifications = random.randint(3, 8)
            
            for _ in range(num_notifications):
                notification = Notification.objects.create(
                    user=user,
                    notification_type=random.choice([
                        Notification.NotificationType.ALERT,
                        Notification.NotificationType.SYSTEM,
                        Notification.NotificationType.INFO
                    ]),
                    title=random.choice([
                        'Price Alert Triggered',
                        'System Maintenance',
                        'New Feature Available',
                        'Weekly Report Ready',
                        'Portfolio Update'
                    ]),
                    message='Lorem ipsum dolor sit amet, consectetur adipiscing elit.',
                    is_read=random.choice([True, False, False])
                )
                notifications.append(notification)
        
        return len(notifications)