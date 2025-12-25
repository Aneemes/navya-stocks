import time
import pytest
from decimal import Decimal
from threading import Thread
from django.utils import timezone
from django.db import transaction
from apps.watchlists.models import Watchlist

@pytest.mark.django_db(transaction=True)
class TestConcurrentOperations:
    def test_concurrent_watchlist_creation(self, standard_user):
        """Test concurrent watchlist creation by same user"""
        results = []
        
        def create_watchlist(name):
            try:
                watchlist = Watchlist.objects.create(
                    user=standard_user,
                    name=name
                )
                results.append(('success', watchlist.id))
            except Exception as e:
                results.append(('error', str(e)))
        
        threads = []
        for i in range(3):
            t = Thread(target=create_watchlist, args=(f'Concurrent {i}',))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # At least some should succeed
        successful = [r for r in results if r[0] == 'success']
        assert len(successful) > 0

    def test_concurrent_stock_price_updates(self, stock_aapl):
        """Test concurrent price updates for same stock"""
        from apps.pricing.models import StockPrice
        
        timestamp = timezone.now()
        results = []
        
        def create_price(price_value):
            try:
                price = StockPrice.objects.create(
                    stock=stock_aapl,
                    price=Decimal(str(price_value)),
                    timestamp=timestamp
                )
                results.append(('success', price.id))
            except Exception as e:
                results.append(('error', str(type(e).__name__)))
        
        threads = []
        for i in range(5):
            t = Thread(target=create_price, args=(150.0 + i,))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # Only one should succeed due to unique constraint
        successful = [r for r in results if r[0] == 'success']
        assert len(successful) == 1