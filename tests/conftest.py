import os
import django
import pytest
import secrets
from decimal import Decimal
from datetime import timedelta

if not os.environ.get('DJANGO_SETTINGS_MODULE'):
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.test'

django.setup()

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, APIKey
from apps.stocks.models import Stock
from apps.pricing.models import StockPrice
from apps.watchlists.models import Watchlist, WatchlistItem
from apps.notifications.models import PriceAlert


@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def standard_user(db):
    return User.objects.create_user(
        email='standard@test.com',
        password='testpass123',
        full_name='Standard User',
        account_tier=User.AccountTier.STANDARD
    )

@pytest.fixture
def premium_user(db):
    return User.objects.create_user(
        email='premium@test.com',
        password='testpass123',
        full_name='Premium User',
        account_tier=User.AccountTier.PREMIUM
    )

@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        email='admin@test.com',
        password='adminpass123',
        full_name='Admin User'
    )

@pytest.fixture
def api_key(standard_user):
    return APIKey.objects.create(
        user=standard_user,
        name='Test API Key',
        key=f'sk_{secrets.token_urlsafe(32)}'
    )

@pytest.fixture
def stock_aapl(db):
    return Stock.objects.create(
        symbol='AAPL',
        name='Apple Inc.',
        exchange=Stock.Exchange.NASDAQ,
        currency='USD'
    )

@pytest.fixture
def stock_msft(db):
    return Stock.objects.create(
        symbol='MSFT',
        name='Microsoft Corporation',
        exchange=Stock.Exchange.NASDAQ,
        currency='USD'
    )


@pytest.fixture
def stock_tsla(db):
    return Stock.objects.create(
        symbol='TSLA',
        name='Tesla Inc.',
        exchange=Stock.Exchange.NASDAQ,
        currency='USD'
    )

@pytest.fixture
def sample_prices(stock_aapl):
    now = timezone.now()
    prices = []
    for i in range(10):
        prices.append(StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('150.00') + Decimal(str(i)),
            volume=1000000 + i * 10000,
            timestamp=now - timedelta(hours=i)
        ))
    return prices

@pytest.fixture
def watchlist(standard_user):
    return Watchlist.objects.create(
        user=standard_user,
        name='My Stocks',
        is_default=True
    )

@pytest.fixture
def populated_watchlist(watchlist, stock_aapl, stock_msft):
    WatchlistItem.objects.create(watchlist=watchlist, stock=stock_aapl)
    WatchlistItem.objects.create(watchlist=watchlist, stock=stock_msft)
    return watchlist