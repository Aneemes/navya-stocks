from django.urls import reverse
from rest_framework.test import APIClient

def create_authenticated_client(user):
    """Create an API client authenticated as the given user"""
    client = APIClient()
    client.force_authenticate(user=user)
    return client

def get_jwt_tokens(api_client, email, password):
    """Get JWT tokens for a user"""
    url = reverse('token_obtain')
    response = api_client.post(url, {
        'email': email,
        'password': password
    })
    return response.data

def authenticate_with_jwt(api_client, email, password):
    """Authenticate API client with JWT token"""
    tokens = get_jwt_tokens(api_client, email, password)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return tokens

def create_stock_with_prices(stock_factory, price_factory, num_prices=5):
    """Create a stock with historical prices"""
    from django.utils import timezone
    from datetime import timedelta
    
    stock = stock_factory()
    prices = []
    
    for i in range(num_prices):
        price = price_factory(
            stock=stock,
            timestamp=timezone.now() - timedelta(hours=i)
        )
        prices.append(price)
    
    return stock, prices

def assert_response_has_keys(response_data, expected_keys):
    """Assert that response data contains expected keys"""
    for key in expected_keys:
        assert key in response_data, f"Expected key '{key}' not found in response"

def assert_standard_response_structure(response):
    """Assert standard API response structure"""
    assert 'data' in response.data
    assert 'meta' in response.data
    assert 'errors' in response.data