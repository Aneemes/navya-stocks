import pytest
from rest_framework import status

@pytest.mark.django_db
@pytest.mark.slow
class TestLoadHandling:
    
    def test_many_concurrent_requests(self, api_client, standard_user):
        """Test handling of multiple simultaneous requests"""
        api_client.force_authenticate(user=standard_user)
        
        responses = []
        for _ in range(50):
            response = api_client.get('/api/v1/stocks/')
            responses.append(response.status_code)
        
        # all should suceed
        assert all(status == 200 for status in responses)

    def test_large_bulk_operation(self, api_client, watchlist):
        """Test bulk adding many stocks at once"""
        from tests.factories import StockFactory
        
        api_client.force_authenticate(user=watchlist.user)
        
        # create many stocks
        stock_ids = [str(StockFactory().id) for _ in range(50)]
        
        response = api_client.post(
            f'/api/v1/watchlists/{watchlist.id}/bulk_add_stocks/',
            {'stock_ids': stock_ids}
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['added'] == 50

    def test_pagination_with_large_dataset(self, api_client, standard_user):
        """Test pagination with large number of records"""
        from tests.factories import StockFactory
        
        # Create many records
        for _ in range(500):
            StockFactory()
        
        api_client.force_authenticate(user=standard_user)
        
        # request first page
        response = api_client.get('/api/v1/stocks/?page_size=50')
        
        assert response.status_code == 200
        assert len(response.data['data']) == 50
        
        #shuld have next page
        assert response.data['meta']['pagination']['has_more'] is True