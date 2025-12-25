import logging
import requests
from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from django.db.models import Q
from .models import PriceAlert, Notification
from .services import AlertEvaluatorService
from .services import NotificationService

logger = logging.getLogger(__name__)

@shared_task
def evaluate_stock_alerts(stock_id, current_price):
    """
    Evaluate all active alerts for a stock when price updates
    """
    try:
        alerts = PriceAlert.objects.filter(
            stock_id=stock_id,
            is_active=True,
            status=PriceAlert.Status.ACTIVE
        ).select_related('user', 'stock')
        
        evaluator = AlertEvaluatorService()
        notification_service = NotificationService()
        
        triggered_alerts = []
        
        for alert in alerts:
            if evaluator.should_trigger(alert, current_price):
                # Mark alert as triggered
                alert.status = PriceAlert.Status.TRIGGERED
                alert.triggered_at = timezone.now()
                alert.is_active = False
                alert.save()
                
                # Send notifications
                notification_service.send_alert_notification(alert, current_price)
                triggered_alerts.append(alert.id)
                
                logger.info(f"Alert {alert.id} triggered for {alert.stock.symbol}")
        
        return {
            'evaluated': len(alerts),
            'triggered': len(triggered_alerts)
        }
    
    except Exception as exc:
        logger.error(f"Error evaluating alerts for stock {stock_id}: {exc}")
        raise

@shared_task
def evaluate_all_alerts():
    """
    Periodic task to evaluate all active alerts
    Runs every minute to catch any missed evaluations
    """
    from apps.pricing.models import StockPrice
    
    active_alerts = PriceAlert.objects.filter(
        is_active=True,
        status=PriceAlert.Status.ACTIVE
    ).select_related('stock', 'user').values_list('stock_id', flat=True).distinct()
    
    for stock_id in active_alerts:
        latest_price = StockPrice.objects.latest_for_stock_id(stock_id)
        if latest_price:
            evaluate_stock_alerts.delay(str(stock_id), float(latest_price.price))
    
    return {'evaluated_stocks': len(active_alerts)}

@shared_task
def send_webhook_notification(webhook_url, payload):
    """
    Send webhook notification asynchronously
    """
    try:
        response = requests.post(
            webhook_url,
            json=payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )
        if response.status_code in [200, 201, 204]:
            logger.info(f"Webhook sent successfully to {webhook_url}")
            return {'success': True}
        else:
            logger.warning(f"Webhook failed with status {response.status_code}")
            return {'success': False, 'status': response.status_code}
    
    except Exception as e:
        logger.error(f"Error sending webhook to {webhook_url}: {e}")
        raise

@shared_task
def cleanup_old_notifications():
    """
    Clean up old read notifications (older than 30 days)
    """
    cutoff_date = timezone.now() - timedelta(days=30)
    
    deleted_count, _ = Notification.objects.filter(
        is_read=True,
        created_at__lt=cutoff_date
    ).delete()
    
    logger.info(f"Cleaned up {deleted_count} old notifications")
    return {'deleted': deleted_count}