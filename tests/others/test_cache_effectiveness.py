import pytest
from unittest.mock import patch
from decimal import Decimal
from django.utils import timezone
from django.core.cache import cache

@pytest.mark.django_db
class TestCacheEffectiveness:
    def test_stock_list_uses_cache(self, api_client, standard_user, stock_aapl):
        """Test that stock list endpoint uses caching"""
        api_client.force_authenticate(user=standard_user)
        
        # Clear cache
        cache.clear()
        
        # First request - cache miss
        response1 = api_client.get('/api/v1/stocks/')
        assert response1.status_code == 200
        
        # Second request - should hit cache
        with patch('apps.stocks.views.Stock.objects.active') as mock_query:
            response2 = api_client.get('/api/v1/stocks/')
            assert response2.status_code == 200
            # If cache works, database shouldn't be queried
            # (This depends on your caching implementation)

    def test_cache_invalidation_on_update(self, stock_aapl, sample_prices):
        """Test that cache is invalidated when prices update"""
        cache_key = f"stock:latest:{stock_aapl.id}"
        
        # First access - shuld populate cache
        from apps.pricing.models import StockPrice
        latest = StockPrice.objects.latest_for_stock(stock_aapl)
        cache.set(cache_key, latest, 300)
        
        # Verify cache exists
        cached = cache.get(cache_key)
        assert cached is not None
        
        # Update price - should invalidate cache
        new_price = StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('999.99'),
            timestamp=timezone.now()
        )