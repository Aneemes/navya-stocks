import time
import pytest
from decimal import Decimal
from datetime import timedelta
from django.db import connection
from django.utils import timezone
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

@pytest.mark.django_db
class TestQueryOptimization:
    
    def test_watchlist_items_n_plus_1_prevention(self, populated_watchlist):
        """Ensure no N+1 query problem when fetching watchlist items"""
        from apps.watchlists.models import Watchlist
        
        # Add more items
        from tests.factories import StockFactory, WatchlistItemFactory
        for _ in range(10):
            WatchlistItemFactory(watchlist=populated_watchlist)
        
        with CaptureQueriesContext(connection) as context:
            watchlist = Watchlist.objects.with_items().get(id=populated_watchlist.id)
            # Access all items and their stocks
            for item in watchlist.items.all():
                _ = item.stock.symbol
                _ = item.stock.name
        
        # Should use select_related/prefetch_related efficiently
        assert len(context.captured_queries) < 5

    def test_stock_list_with_latest_prices_efficient(self, stock_aapl, stock_msft, sample_prices):
        """Test efficient fetching of stocks with latest prices"""
        from apps.stocks.models import Stock
        
        with CaptureQueriesContext(connection) as context:
            stocks = Stock.objects.active()[:10]
            for stock in stocks:
                # This should not trigger additional queries per stock
                _ = stock.symbol
        
        # Should be a small number of queries
        assert len(context.captured_queries) < 10

    def test_bulk_create_performance(self, stock_aapl):
        """Test bulk creation performance"""
        from apps.pricing.models import StockPrice
        
        prices_data = []
        now = timezone.now()
        
        for i in range(1000):
            prices_data.append(StockPrice(
                stock=stock_aapl,
                price=Decimal('150.00') + Decimal(i * 0.01),
                timestamp=now - timedelta(seconds=i)
            ))
        
        start_time = time.time()
        with CaptureQueriesContext(connection) as context:
            StockPrice.objects.bulk_create(prices_data, batch_size=500)
        duration = time.time() - start_time
        
        # Bulk create should be fast and use minimal queries
        assert len(context.captured_queries) <= 3
        assert duration < 1.0  # Should complete in under 1 second


@pytest.mark.django_db
class TestPaginationPerformance:
    
    def test_cursor_pagination_efficiency(self, api_client, standard_user):
        """Test that cursor pagination doesn't load all records"""
        from tests.factories import StockFactory
        
        # Create many stocks
        for _ in range(100):
            StockFactory()
        
        api_client.force_authenticate(user=standard_user)
        
        with CaptureQueriesContext(connection) as context:
            response = api_client.get('/api/v1/stocks/?page_size=10')
        
        # Should not query all stocks
        assert response.status_code == 200
        assert len(response.data['data']) == 10
        # Queries should be efficient (allow up to 15 with middleware overhead)
        assert len(context.captured_queries) < 15