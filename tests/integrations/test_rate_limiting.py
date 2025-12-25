import pytest
from unittest.mock import patch

from rest_framework import status

@pytest.mark.django_db
class TestRateLimiting:
    
    @patch('common.middleware.cache')
    def test_standard_user_rate_limit_enforced(self, mock_cache, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        # Simulate rate limit exceeded
        mock_cache.get.return_value = 11  # Over the 10 req/mins
        
        url = '/api/v1/stocks/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    @patch('common.middleware.cache')
    def test_premium_user_higher_rate_limit(self, mock_cache, api_client, premium_user):
        api_client.force_authenticate(user=premium_user)
        
        # Simulate 50 requests (under premiuum limit of 100)
        mock_cache.get.return_value = 50
        
        url = '/api/v1/stocks/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK