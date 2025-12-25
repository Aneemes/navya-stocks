import pytest
from decimal import Decimal
from django.utils import timezone
from django.db import IntegrityError

from apps.pricing.models import StockPrice

@pytest.mark.django_db
class TestStockPriceModel:
    def test_create_stock_price(self, stock_aapl):
        price = StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('175.50'),
            volume=5000000,
            timestamp=timezone.now()
        )
        
        assert price.stock == stock_aapl
        assert price.price == Decimal('175.50')
        assert price.volume == 5000000
        assert price.source == StockPrice.Source.API

    def test_latest_for_stock(self, stock_aapl):
        now = timezone.now()
        old_price = StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('170.00'),
            timestamp=now - timezone.timedelta(hours=2)
        )
        latest_price = StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('175.00'),
            timestamp=now
        )
        
        result = StockPrice.objects.latest_for_stock(stock_aapl)
        
        assert result == latest_price

    def test_historical_range(self, stock_aapl):
        now = timezone.now()
        prices = []
        for i in range(5):
            prices.append(StockPrice.objects.create(
                stock=stock_aapl,
                price=Decimal('150.00') + Decimal(i),
                timestamp=now - timezone.timedelta(days=i)
            ))
        
        start = now - timezone.timedelta(days=3)
        end = now
        
        results = list(StockPrice.objects.historical_range(stock_aapl, start, end))
        
        assert len(results) == 4  # Days 0, 1, 2, 3

    def test_unique_constraint_prevents_duplicate(self, stock_aapl):
        timestamp = timezone.now()
        StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('150.00'),
            timestamp=timestamp,
            source=StockPrice.Source.API
        )
        
        with pytest.raises(IntegrityError):
            StockPrice.objects.create(
                stock=stock_aapl,
                price=Decimal('151.00'),
                timestamp=timestamp,
                source=StockPrice.Source.API
            )

    def test_bulk_create_safe_ignores_duplicates(self, stock_aapl):
        timestamp = timezone.now()
        existing = StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('150.00'),
            timestamp=timestamp
        )
        
        new_prices = [
            StockPrice(stock=stock_aapl, price=Decimal('150.00'), timestamp=timestamp),
            StockPrice(stock=stock_aapl, price=Decimal('151.00'), 
                      timestamp=timestamp + timezone.timedelta(seconds=1))
        ]
        
        created = StockPrice.objects.bulk_create_safe(new_prices)
        
        # One should be created, one ignored
        total = StockPrice.objects.filter(stock=stock_aapl).count()
        assert total == 2