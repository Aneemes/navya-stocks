import pytest
from rest_framework import status

@pytest.mark.django_db
class TestStockOperations:
    def test_list_stocks_with_pagination(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        # Create some stocks
        from apps.stocks.models import Stock
        for i in range(10):
            Stock.objects.create(
                symbol=f'TEST{i}',
                name=f'Test Stock {i}',
                exchange='NASDAQ'
            )
        
        url = '/api/v1/stocks/?page_size=5'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) == 5

    def test_search_stocks_by_symbol(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        url = '/api/v1/stocks/?search=AAPL'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) >= 1
        assert any(s['symbol'] == 'AAPL' for s in response.data['data'])

    def test_filter_stocks_by_exchange(self, api_client, standard_user, stock_aapl, stock_msft):
        api_client.force_authenticate(user=standard_user)
        
        url = '/api/v1/stocks/?exchange=NASDAQ'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        for stock in response.data['data']:
            assert stock['exchange'] == 'NASDAQ'

    def test_regular_user_cannot_create_stock(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        url = '/api/v1/stocks/'
        response = api_client.post(url, {
            'symbol': 'NEWSTOCK',
            'name': 'New Stock',
            'exchange': 'NASDAQ'
        })
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_can_create_stock(self, api_client, admin_user):
        api_client.force_authenticate(user=admin_user)
        
        url = '/api/v1/stocks/'
        response = api_client.post(url, {
            'symbol': 'ADMSTOCK',
            'name': 'Admin Created Stock',
            'exchange': 'NASDAQ',
            'currency': 'USD'
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['symbol'] == 'ADMSTOCK'

    def test_get_latest_price_for_stock(self, api_client, standard_user, stock_aapl, sample_prices):
        api_client.force_authenticate(user=standard_user)
        
        url = f'/api/v1/stocks/{stock_aapl.id}/latest_price/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'price' in response.data['data']
        assert 'timestamp' in response.data['data']