import pytest
from decimal import Decimal
from datetime import timedelta

from django.utils import timezone
from rest_framework import status

@pytest.mark.django_db
class TestHistoricalPrices:
    def test_query_historical_prices(self, api_client, premium_user, stock_aapl):
        api_client.force_authenticate(user=premium_user)
        
        # Create historical data
        from apps.pricing.models import StockPrice
        now = timezone.now()
        for i in range(10):
            StockPrice.objects.create(
                stock=stock_aapl,
                price=Decimal('150.00') + Decimal(i),
                timestamp=now - timedelta(days=i)
            )
        
        url = '/api/v1/prices/historical/'
        response = api_client.post(url, {
            'symbol': 'AAPL',
            'start_date': (now - timedelta(days=7)).isoformat(),
            'end_date': now.isoformat(),
            'aggregation': 'raw'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) > 0

    def test_standard_user_limited_to_30_days(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        now = timezone.now()
        url = '/api/v1/prices/historical/'
        response = api_client.post(url, {
            'symbol': 'AAPL',
            'start_date': (now - timedelta(days=60)).isoformat(),
            'end_date': now.isoformat(),
            'aggregation': 'raw'
        })
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_premium_user_unlimited_historical_access(self, api_client, premium_user, stock_aapl):
        api_client.force_authenticate(user=premium_user)
        
        now = timezone.now()
        url = '/api/v1/prices/historical/'
        response = api_client.post(url, {
            'symbol': 'AAPL',
            'start_date': (now - timedelta(days=365)).isoformat(),
            'end_date': now.isoformat(),
            'aggregation': 'daily'
        })
        
        assert response.status_code == status.HTTP_200_OK

    def test_aggregated_data_returns_statistics(self, api_client, premium_user, stock_aapl, sample_prices):
        api_client.force_authenticate(user=premium_user)
        
        now = timezone.now()
        url = '/api/v1/prices/historical/'
        response = api_client.post(url, {
            'symbol': 'AAPL',
            'start_date': (now - timedelta(days=1)).isoformat(),
            'end_date': now.isoformat(),
            'aggregation': 'daily'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'min_price' in response.data['data']
        assert 'max_price' in response.data['data']
        assert 'avg_price' in response.data['data']