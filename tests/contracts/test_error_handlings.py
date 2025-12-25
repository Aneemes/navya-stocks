import pytest
from rest_framework import status

@pytest.mark.django_db
class TestErrorHandling:
    def test_404_response_structure(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        fake_id = '00000000-0000-0000-0000-000000000000'
        response = api_client.get(f'/api/v1/stocks/{fake_id}/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert 'errors' in response.data or 'detail' in response.data

    def test_validation_error_structure(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        # Send invalid data
        response = api_client.post('/api/v1/watchlists/', {
            'name': ''  # Empty name should fail validation
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'errors' in response.data

    def test_unauthorized_access_structure(self, api_client):
        # Try to access protected endpoint without auth
        response = api_client.get('/api/v1/watchlists/')
        
        # Should return 401 (Unauthorized) not 403 (Forbidden)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_forbidden_access_structure(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        # Try to create stock admin onlyy
        response = api_client.post('/api/v1/stocks/', {
            'symbol': 'TEST',
            'name': 'Test',
            'exchange': 'NASDAQ'
        })
        
        assert response.status_code == status.HTTP_403_FORBIDDEN