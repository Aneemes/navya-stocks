import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', os.environ.get('DJANGO_SETTINGS_MODULE', 'config.settings.dev'))

app = Celery('stock_platform')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Celery Beat Schedules
app.conf.beat_schedule = {
    'fetch-stock-prices-every-5-minutes': {
        'task': 'apps.pricing.tasks.fetch_all_stock_prices',
        'schedule': crontab(minute='*/5'),
        'options': {'queue': 'priority'}
    },
    'evaluate-price-alerts-every-minute': {
        'task': 'apps.notifications.tasks.evaluate_all_alerts',
        'schedule': crontab(minute='*'),
        'options': {'queue': 'priority'}
    },
    'cleanup-old-notifications': {
        'task': 'apps.notifications.tasks.cleanup_old_notifications',
        'schedule': crontab(hour=2, minute=0),
        'options': {'queue': 'low_priority'}
    },
}
