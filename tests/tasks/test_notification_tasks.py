import pytest
from decimal import Decimal
from django.utils import timezone
from unittest.mock import patch, MagicMock

from apps.notifications.tasks import (
    evaluate_stock_alerts, evaluate_all_alerts,
    send_webhook_notification, cleanup_old_notifications
)
from apps.notifications.models import PriceAlert, Notification

@pytest.mark.django_db
class TestEvaluateStockAlerts:
    @patch('apps.notifications.tasks.NotificationService')
    def test_triggers_above_threshold_alert(self, mock_notification_service, standard_user, stock_aapl):
        alert = PriceAlert.objects.create(
            user=standard_user,
            stock=stock_aapl,
            threshold_type='above',
            threshold_value=Decimal('175.00'),
            is_active=True
        )
        current_price = 180.00
        result = evaluate_stock_alerts(str(stock_aapl.id), current_price)
        alert.refresh_from_db()
        assert alert.status == PriceAlert.Status.TRIGGERED
        assert alert.is_active is False
        assert result['triggered'] == 1

    @patch('apps.notifications.tasks.NotificationService')
    def test_triggers_below_threshold_alert(self, mock_notification_service, standard_user, stock_aapl):
        alert = PriceAlert.objects.create(
            user=standard_user,
            stock=stock_aapl,
            threshold_type='below',
            threshold_value=Decimal('150.00'),
            is_active=True
        )
        current_price = 145.00
        result = evaluate_stock_alerts(str(stock_aapl.id), current_price)
        alert.refresh_from_db()
        assert alert.status == PriceAlert.Status.TRIGGERED

        
    def test_does_not_trigger_alert_when_threshold_not_met(self, standard_user, stock_aapl):
        alert = PriceAlert.objects.create(
            user=standard_user,
            stock=stock_aapl,
            threshold_type='above',
            threshold_value=Decimal('200.00'),
            is_active=True
        )
        current_price = 175.00
        result = evaluate_stock_alerts(str(stock_aapl.id), current_price)
        alert.refresh_from_db()
        assert alert.status == PriceAlert.Status.ACTIVE
        assert alert.is_active is True
        assert result['triggered'] == 0

    def test_ignores_inactive_alerts(self, standard_user, stock_aapl):
        alert = PriceAlert.objects.create(
            user=standard_user,
            stock=stock_aapl,
            threshold_type='above',
            threshold_value=Decimal('150.00'),
            is_active=False
        )
        current_price = 175.00
        result = evaluate_stock_alerts(str(stock_aapl.id), current_price)
        assert result['evaluated'] == 0
        assert result['triggered'] == 0


@pytest.mark.django_db
class TestEvaluateAllAlerts:
    
    @patch('apps.notifications.tasks.evaluate_stock_alerts')
    def test_evaluates_all_stocks_with_active_alerts(self, mock_eval_task, 
                                                     standard_user, stock_aapl, stock_msft):
        # Create alerts for diffrent stocks
        PriceAlert.objects.create(
            user=standard_user, stock=stock_aapl,
            threshold_type='above', threshold_value=Decimal('150.00'),
            is_active=True
        )
        PriceAlert.objects.create(
            user=standard_user, stock=stock_msft,
            threshold_type='above', threshold_value=Decimal('300.00'),
            is_active=True
        )
        
        # Create price data
        from apps.pricing.models import StockPrice
        StockPrice.objects.create(stock=stock_aapl, price=Decimal('160.00'), timestamp=timezone.now())
        StockPrice.objects.create(stock=stock_msft, price=Decimal('310.00'), timestamp=timezone.now())
        
        evaluate_all_alerts()
        # Should trigger evaluation for both stocks
        assert mock_eval_task.delay.call_count == 2

@pytest.mark.django_db
class TestSendWebhookNotification:
    
    @patch('apps.notifications.tasks.requests')
    def test_sends_webhook_successfully(self, mock_requests):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_requests.post.return_value = mock_response
        
        webhook_url = 'https://example.com/webhook'
        payload = {'event': 'price_alert', 'price': '150.00'}
        
        result = send_webhook_notification(webhook_url, payload)
        assert result['success'] is True
        mock_requests.post.assert_called_once_with(
            webhook_url,
            json=payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )
    @patch('apps.notifications.tasks.requests')
    def test_handles_webhook_failure(self, mock_requests):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_requests.post.return_value = mock_response
        
        webhook_url = 'https://example.com/webhook'
        payload = {'event': 'test'}
        
        result = send_webhook_notification(webhook_url, payload)
        
        assert result['success'] is False

@pytest.mark.django_db
class TestCleanupOldNotifications:
    
    def test_deletes_old_read_notifications(self, standard_user):
        from datetime import timedelta
        now = timezone.now()
        
        # Create old read notification
        old_read = Notification.objects.create(
            user=standard_user,
            notification_type='info',
            title='Old',
            message='Old notification',
            is_read=True
        )
        old_read.created_at = now - timedelta(days=35)
        old_read.save()
        
        # Create recent read notification
        recent_read = Notification.objects.create(
            user=standard_user,
            notification_type='info',
            title='Recent',
            message='Recent notification',
            is_read=True
        )
        
        # Create old unread notification
        old_unread = Notification.objects.create(
            user=standard_user,
            notification_type='info',
            title='Unread',
            message='Unread notification',
            is_read=False
        )
        old_unread.created_at = now - timedelta(days=35)
        old_unread.save()
        
        result = cleanup_old_notifications()
        
        # Should only delete old read notifications
        assert not Notification.objects.filter(id=old_read.id).exists()
        assert Notification.objects.filter(id=recent_read.id).exists()
        assert Notification.objects.filter(id=old_unread.id).exists()