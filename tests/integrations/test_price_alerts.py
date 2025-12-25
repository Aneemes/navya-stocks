import pytest
from rest_framework import status
from decimal import Decimal

@pytest.mark.django_db
class TestPriceAlerts:    
    def test_create_price_alert(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        url = '/api/v1/alerts/'
        response = api_client.post(url, {
            'stock': str(stock_aapl.id),
            'threshold_type': 'above',
            'threshold_value': '200.00',
            'notify_email': True,
            'notify_webhook': False
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['threshold_value'] == '200.00'

    def test_alert_requires_webhook_url_when_webhook_enabled(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        url = '/api/v1/alerts/'
        response = api_client.post(url, {
            'stock': str(stock_aapl.id),
            'threshold_type': 'below',
            'threshold_value': '150.00',
            'notify_webhook': True
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_deactivate_alert(self, api_client, standard_user, stock_aapl):
        api_client.force_authenticate(user=standard_user)
        
        # Create alert
        from apps.notifications.models import PriceAlert
        alert = PriceAlert.objects.create(
            user=standard_user,
            stock=stock_aapl,
            threshold_type='above',
            threshold_value=Decimal('200.00')
        )
        
        url = f'/api/v1/alerts/{alert.id}/deactivate/'
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        alert.refresh_from_db()
        assert alert.is_active is False

    def test_list_user_alerts(self, api_client, standard_user, stock_aapl, stock_msft):
        api_client.force_authenticate(user=standard_user)
        
        # Create multiple alerts
        from apps.notifications.models import PriceAlert
        PriceAlert.objects.create(
            user=standard_user, stock=stock_aapl,
            threshold_type='above', threshold_value=Decimal('200.00')
        )
        PriceAlert.objects.create(
            user=standard_user, stock=stock_msft,
            threshold_type='below', threshold_value=Decimal('300.00')
        )
        
        url = '/api/v1/alerts/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) >= 2