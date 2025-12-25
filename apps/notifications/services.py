import logging
from decimal import Decimal
from django.conf import settings
from django.core.mail import send_mail

from .models import Notification

logger = logging.getLogger(__name__)

class AlertEvaluatorService:
    """
    Service to evaluate if price alerts should trigger
    """
    
    def should_trigger(self, alert, current_price):
        """
        Determine if an alert should trigger based on current price
        """
        threshold = alert.threshold_value
        current_price = Decimal(str(current_price))
        
        if alert.threshold_type == 'above':
            return current_price >= threshold
        
        elif alert.threshold_type == 'below':
            return current_price <= threshold
        
        elif alert.threshold_type == 'pct_change':
            # Would need historical price to calculate percentage change
            # Simplified implementation
            return False
        
        return False

class NotificationService:
    """
    Service to send notifications
    """
    
    def send_alert_notification(self, alert, current_price):
        """
        Send notification for triggered alert
        """
        # Create in-app notification
        notification = Notification.objects.create(
            user=alert.user,
            notification_type=Notification.NotificationType.ALERT,
            title=f"Price Alert: {alert.stock.symbol}",
            message=f"{alert.stock.symbol} is now ${current_price}. "
                   f"Your alert threshold was ${alert.threshold_value}.",
            alert=alert
        )
        
        # Send email if enabled
        if alert.notify_email:
            self.send_email_notification(alert, current_price)
        
        # Send webhook if enabled
        if alert.notify_webhook and alert.webhook_url:
            self.send_webhook(alert, current_price)
        
        return notification

    def send_email_notification(self, alert, current_price):
        """
        Send email notification
        """
        try:
            subject = f"Price Alert Triggered: {alert.stock.symbol}"
            message = f"""
            Your price alert for {alert.stock.symbol} has been triggered!
            
            Current Price: ${current_price}
            Alert Threshold: ${alert.threshold_value}
            Alert Type: {alert.get_threshold_type_display()}
            
            This alert has been automatically deactivated.
            """
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [alert.user.email],
                fail_silently=False
            )
            
            logger.info(f"Email sent to {alert.user.email} for alert {alert.id}")
        
        except Exception as e:
            logger.error(f"Error sending email for alert {alert.id}: {e}")

    def send_webhook(self, alert, current_price):
        """
        Queue webhook notification
        """
        payload = {
            'event': 'price_alert_triggered',
            'stock_symbol': alert.stock.symbol,
            'current_price': str(current_price),
            'threshold_value': str(alert.threshold_value),
            'threshold_type': alert.threshold_type,
            'triggered_at': alert.triggered_at.isoformat()
        }
        
        from .tasks import send_webhook_notification

        send_webhook_notification.delay(alert.webhook_url, payload)