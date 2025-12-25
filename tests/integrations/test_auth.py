import pytest
from rest_framework import status
from django.urls import reverse

@pytest.mark.django_db
class TestAuthenticationFlow:
    def test_user_registration_success(self, api_client):
        url = '/api/v1/users/register/'
        data = {
            'email': 'newuser@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
            'full_name': 'Test User',
            'timezone': 'UTC',
            'preferred_currency': 'USD'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED

    def test_login_with_valid_credentials(self, api_client, standard_user):
        url = reverse('token_obtain')
        data = {
            'email': 'standard@test.com',
            'password': 'testpass123'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data

    def test_login_with_invalid_credentials(self, api_client):
        url = reverse('token_obtain')
        data = {
            'email': 'nonexistent@test.com',
            'password': 'wrongpass'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_refresh_works(self, api_client, standard_user):
        # Get initial tokens
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        
        # Refresh token
        refresh_url = reverse('token_refresh')
        refresh_response = api_client.post(refresh_url, {
            'refresh': refresh_token
        })
        
        assert refresh_response.status_code == status.HTTP_200_OK
        assert 'access' in refresh_response.data

    def test_accessing_protected_endpoint_without_auth_fails(self, api_client):
        url = '/api/v1/watchlists/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_accessing_protected_endpoint_with_token_succeeds(self, api_client, standard_user):
        # Login first
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        token = login_response.data['access']
        
        # Access protected endpoint
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        url = '/api/v1/watchlists/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK

    def test_api_key_authentication_works(self, api_client, api_key):
        api_client.credentials(HTTP_X_API_KEY=api_key.key)
        
        url = '/api/v1/watchlists/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestLogoutFlow:
    def test_logout_with_valid_refresh_token(self, api_client, standard_user):
        """Test successful logout with valid refresh token"""
        # Login first
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        assert login_response.status_code == status.HTTP_200_OK
        refresh_token = login_response.data['refresh']
        access_token = login_response.data['access']
        
        # Logout
        logout_url = reverse('logout')
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_response = api_client.post(logout_url, {
            'refresh': refresh_token
        })
        
        assert logout_response.status_code == status.HTTP_200_OK
        assert 'Successfully logged out' in str(logout_response.data)

    def test_logout_requires_authentication(self, api_client):
        """Test that logout requires authenticated user"""
        logout_url = reverse('logout')
        response = api_client.post(logout_url, {
            'refresh': 'some_token'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_fails_without_refresh_token(self, api_client, standard_user):
        """Test logout fails when refresh token is not provided"""
        # Login first
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        access_token = login_response.data['access']
        
        # Try logout without refresh token
        logout_url = reverse('logout')
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_response = api_client.post(logout_url, {})
        
        assert logout_response.status_code == status.HTTP_400_BAD_REQUEST
        # Check in both error message and errors array due to StandardResponseMixin wrapping
        response_str = str(logout_response.data)
        assert 'refresh' in response_str or 'required' in response_str.lower()

    def test_logout_fails_with_invalid_refresh_token(self, api_client, standard_user):
        """Test logout fails with invalid refresh token"""
        # Login first
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        access_token = login_response.data['access']
        
        # Try logout with invalid refresh token
        logout_url = reverse('logout')
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_response = api_client.post(logout_url, {
            'refresh': 'invalid_token_here'
        })
        
        assert logout_response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Invalid token' in str(logout_response.data)

    def test_refresh_token_blacklisted_after_logout(self, api_client, standard_user):
        """Test that refresh token is blacklisted and cannot be used after logout"""
        # Login first
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        assert login_response.status_code == status.HTTP_200_OK
        refresh_token = login_response.data['refresh']
        access_token = login_response.data['access']
        
        # Logout
        logout_url = reverse('logout')
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_response = api_client.post(logout_url, {
            'refresh': refresh_token
        })
        
        assert logout_response.status_code == status.HTTP_200_OK
        
        # Try to use the same refresh token after logout - should fail
        api_client.credentials()  # Clear credentials
        refresh_url = reverse('token_refresh')
        post_logout_refresh = api_client.post(refresh_url, {
            'refresh': refresh_token
        })
        
        # Should fail because token is blacklisted
        assert post_logout_refresh.status_code == status.HTTP_401_UNAUTHORIZED

    def test_multiple_logouts_from_same_user(self, api_client, standard_user):
        """Test multiple login/logout cycles for same user"""
        login_url = reverse('token_obtain')
        logout_url = reverse('logout')
        
        for i in range(3):
            # Login
            login_response = api_client.post(login_url, {
                'email': 'standard@test.com',
                'password': 'testpass123'
            })
            
            assert login_response.status_code == status.HTTP_200_OK
            refresh_token = login_response.data['refresh']
            access_token = login_response.data['access']
            
            # Logout
            api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
            logout_response = api_client.post(logout_url, {
                'refresh': refresh_token
            })
            
            assert logout_response.status_code == status.HTTP_200_OK
            
            # Clear credentials for next iteration
            api_client.credentials()

    def test_logout_response_structure(self, api_client, standard_user):
        """Test that logout response has proper structure"""
        # Login
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        access_token = login_response.data['access']
        
        # Logout
        logout_url = reverse('logout')
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_response = api_client.post(logout_url, {
            'refresh': refresh_token
        })
        
        # Verify response structure
        assert logout_response.status_code == status.HTTP_200_OK
        assert 'detail' in logout_response.data or 'data' in logout_response.data
        
    def test_cannot_use_access_token_after_logout_on_refresh_attempt(self, api_client, standard_user):
        """Test that access token still works but refresh token doesn't after logout"""
        # Login
        login_url = reverse('token_obtain')
        login_response = api_client.post(login_url, {
            'email': 'standard@test.com',
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        access_token = login_response.data['access']
        
        # Access protected resource - should work
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        watchlist_url = '/api/v1/watchlists/'
        watchlist_response = api_client.get(watchlist_url)
        assert watchlist_response.status_code == status.HTTP_200_OK
        
        # Logout
        logout_url = reverse('logout')
        logout_response = api_client.post(logout_url, {
            'refresh': refresh_token
        })
        assert logout_response.status_code == status.HTTP_200_OK
        
        # Access protected resource with same access token - should still work (token not revoked)
        watchlist_response = api_client.get(watchlist_url)
        assert watchlist_response.status_code == status.HTTP_200_OK
        
        # But refresh token should be blacklisted
        refresh_url = reverse('token_refresh')
        api_client.credentials()  # Clear credentials
        refresh_response = api_client.post(refresh_url, {
            'refresh': refresh_token
        })
        assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED