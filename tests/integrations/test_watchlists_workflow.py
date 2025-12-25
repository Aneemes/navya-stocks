import pytest
from rest_framework import status

from apps.watchlists.models import Watchlist, WatchlistItem

@pytest.mark.django_db
class TestWatchlistWorkflow:
    def test_complete_watchlist_creation_flow(self, api_client, standard_user, stock_aapl, stock_msft):
        # Authenticate
        api_client.force_authenticate(user=standard_user)
        
        # Create watchlist
        create_url = '/api/v1/watchlists/'
        create_response = api_client.post(create_url, {
            'name': 'My Tech Portfolio',
            'is_default': True
        })
        
        assert create_response.status_code == status.HTTP_201_CREATED
        watchlist_id = create_response.data['data']['id']
        
        # Add first stock
        add_url = f'/api/v1/watchlists/{watchlist_id}/add_stock/'
        add_response1 = api_client.post(add_url, {
            'stock': str(stock_aapl.id)
        })
        
        assert add_response1.status_code == status.HTTP_201_CREATED
        
        # Add second stock
        add_response2 = api_client.post(add_url, {
            'stock': str(stock_msft.id)
        })
        
        assert add_response2.status_code == status.HTTP_201_CREATED
        
        # Verify watchlist has both stocks
        get_url = f'/api/v1/watchlists/{watchlist_id}/'
        get_response = api_client.get(get_url)
        
        assert get_response.status_code == status.HTTP_200_OK
        assert len(get_response.data['data']['items']) == 2

    def test_cannot_add_duplicate_stock_to_watchlist(self, api_client, populated_watchlist, stock_aapl):
        api_client.force_authenticate(user=populated_watchlist.user)
        
        url = f'/api/v1/watchlists/{populated_watchlist.id}/add_stock/'
        response = api_client.post(url, {'stock': str(stock_aapl.id)})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_standard_user_cannot_create_multiple_watchlists(self, api_client, standard_user):
        api_client.force_authenticate(user=standard_user)
        
        # Create first watchlist
        url = '/api/v1/watchlists/'
        response1 = api_client.post(url, {'name': 'First Watchlist'})
        assert response1.status_code == status.HTTP_201_CREATED
        
        # Try to create second watchlist
        response2 = api_client.post(url, {'name': 'Second Watchlist'})
        assert response2.status_code == status.HTTP_403_FORBIDDEN

    def test_premium_user_can_create_multiple_watchlists(self, api_client, premium_user):
        api_client.force_authenticate(user=premium_user)
        
        url = '/api/v1/watchlists/'
        
        # Create multiple watchlists
        for i in range(3):
            response = api_client.post(url, {'name': f'Watchlist {i+1}'})
            assert response.status_code == status.HTTP_201_CREATED

    def test_bulk_add_stocks_to_watchlist(self, api_client, watchlist, stock_aapl, stock_msft, stock_tsla):
        api_client.force_authenticate(user=watchlist.user)
        
        url = f'/api/v1/watchlists/{watchlist.id}/bulk_add_stocks/'
        response = api_client.post(url, {
            'stock_ids': [str(stock_aapl.id), str(stock_msft.id), str(stock_tsla.id)]
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['added'] == 3
        
        # Verify all stocks were added
        watchlist.refresh_from_db()
        assert watchlist.items.count() == 3

    def test_remove_stock_from_watchlist(self, api_client, populated_watchlist, stock_aapl):
        api_client.force_authenticate(user=populated_watchlist.user)
        
        initial_count = populated_watchlist.items.count()
        
        url = f'/api/v1/watchlists/{populated_watchlist.id}/remove_stock/'
        response = api_client.post(url, {'stock_id': str(stock_aapl.id)})
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        populated_watchlist.refresh_from_db()
        assert populated_watchlist.items.count() == initial_count - 1

    def test_user_can_only_access_own_watchlists(self, api_client, standard_user, premium_user):
        # Create watchlist for standrd user
        standard_watchlist = Watchlist.objects.create(
            user=standard_user,
            name='Standard User Watchlist'
        )
        
        # Premium user tries to access standard user's watchlist
        api_client.force_authenticate(user=premium_user)
        url = f'/api/v1/watchlists/{standard_watchlist.id}/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
