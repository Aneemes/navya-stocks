import factory
from decimal import Decimal
from django.utils import timezone
from factory.django import DjangoModelFactory

from apps.stocks.models import Stock
from apps.accounts.models import User
from apps.pricing.models import StockPrice
from apps.notifications.models import PriceAlert
from apps.watchlists.models import Watchlist, WatchlistItem

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User
    
    email = factory.Sequence(lambda n: f'user{n}@test.com')
    full_name = factory.Faker('name')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    account_tier = User.AccountTier.STANDARD
    timezone = 'UTC'
    preferred_currency = 'USD'
    is_active = True

class PremiumUserFactory(UserFactory):
    account_tier = User.AccountTier.PREMIUM

class AdminUserFactory(UserFactory):
    account_tier = User.AccountTier.ADMIN
    is_staff = True
    is_superuser = True

class StockFactory(DjangoModelFactory):
    class Meta:
        model = Stock
    
    symbol = factory.Sequence(lambda n: f'STOCK{n}')
    name = factory.Faker('company')
    exchange = Stock.Exchange.NASDAQ
    currency = 'USD'
    is_active = True

class StockPriceFactory(DjangoModelFactory):
    class Meta:
        model = StockPrice
    
    stock = factory.SubFactory(StockFactory)
    price = factory.LazyFunction(lambda: Decimal('150.00'))
    volume = 1000000
    source = StockPrice.Source.API
    timestamp = factory.LazyFunction(timezone.now)

class WatchlistFactory(DjangoModelFactory):
    class Meta:
        model = Watchlist
    
    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f'Watchlist {n}')
    is_default = False

class WatchlistItemFactory(DjangoModelFactory):
    class Meta:
        model = WatchlistItem
    
    watchlist = factory.SubFactory(WatchlistFactory)
    stock = factory.SubFactory(StockFactory)
    alert_thresholds = {}

class PriceAlertFactory(DjangoModelFactory):
    class Meta:
        model = PriceAlert
    
    user = factory.SubFactory(UserFactory)
    stock = factory.SubFactory(StockFactory)
    threshold_type = PriceAlert.ThresholdType.ABOVE
    threshold_value = Decimal('200.00')
    status = PriceAlert.Status.ACTIVE
    is_active = True
    notify_email = True
    notify_webhook = False