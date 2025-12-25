import pytest

from rest_framework import status


@pytest.mark.django_db
class TestStockAPIContract:
    
    def test_stock_list_response_structure(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        response = api_client.get('/api/v1/stocks/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'data' in response.data
        assert 'meta' in response.data
        assert 'errors' in response.data
        
        # Check pagination meta
        assert 'pagination' in response.data['meta']
        
        # Check stock data structure
        if len(response.data['data']) > 0:
            stock = response.data['data'][0]
            assert 'id' in stock
            assert 'symbol' in stock
            assert 'name' in stock
            assert 'exchange' in stock
            assert 'currency' in stock

    def test_stock_detail_response_structure(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        response = api_client.get(f'/api/v1/stocks/{stock_aapl.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        data = response.data['data']
        
        required_fields = ['id', 'symbol', 'name', 'exchange', 'currency', 
                          'is_active', 'created_at', 'updated_at']
        for field in required_fields:
            assert field in data

@pytest.mark.django_db
class TestWatchlistAPIContract:
    
    def test_watchlist_list_response_structure(self, api_client, standard_user, watchlist):
        api_client.force_authenticate(user=standard_user)
        
        response = api_client.get('/api/v1/watchlists/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'data' in response.data
        
        if len(response.data['data']) > 0:
            wl = response.data['data'][0]
            assert 'id' in wl
            assert 'name' in wl
            assert 'is_default' in wl
            assert 'items' in wl
            assert 'created_at' in wl

    def test_watchlist_item_structure(self, api_client, populated_watchlist):
        api_client.force_authenticate(user=populated_watchlist.user)
        
        response = api_client.get(f'/api/v1/watchlists/{populated_watchlist.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        items = response.data['data']['items']
        
        if len(items) > 0:
            item = items[0]
            assert 'id' in item
            assert 'stock' in item
            assert 'stock_details' in item
            assert 'added_at' in item
            
            # Check stock details structure
            stock_details = item['stock_details']
            assert 'symbol' in stock_details
            assert 'name' in stock_details

@pytest.mark.django_db
class TestAuthenticationAPIContract:
    
    def test_login_response_structure(self, api_client, standard_user):
        response = api_client.post('/api/v1/auth/login/', {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        
        # Tokens should be non-empty strings
        assert len(response.data['access']) > 0
        assert len(response.data['refresh']) > 0

    def test_error_response_structure(self, api_client):
        response = api_client.post('/api/v1/auth/login/', {
            'email': 'wrong@test.com',
            'password': 'wrong'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert 'errors' in response.data or 'detail' in response.data

@pytest.mark.django_db
class TestPriceAlertAPIContract:
    
    def test_alert_create_response_structure(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        response = api_client.post('/api/v1/alerts/', {
            'stock': str(stock_aapl.id),
            'threshold_type': 'above',
            'threshold_value': '200.00',
            'notify_email': True
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.data['data'] if 'data' in response.data else response.data
        
        required_fields = ['id', 'stock', 'threshold_type', 'threshold_value', 
                          'status', 'is_active', 'created_at']
        for field in required_fields:
            assert field in data, f"Field '{field}' missing from response"