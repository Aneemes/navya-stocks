import uuid
from django.db import models

from apps.accounts.models import User
from apps.stocks.models import Stock
from apps.watchlists.models import WatchlistItem

class PriceAlert(models.Model):
    class ThresholdType(models.TextChoices):
        ABOVE = 'above', 'Price Above'
        BELOW = 'below', 'Price Below'
        PERCENTAGE_CHANGE = 'pct_change', 'Percentage Change'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        TRIGGERED = 'triggered', 'Triggered'
        EXPIRED = 'expired', 'Expired'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    watchlist_item = models.ForeignKey(
        WatchlistItem,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='alerts'
    )
    
    threshold_type = models.CharField(max_length=20, choices=ThresholdType.choices)
    threshold_value = models.DecimalField(max_digits=18, decimal_places=6)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    
    is_active = models.BooleanField(default=True)
    notify_email = models.BooleanField(default=True)
    notify_webhook = models.BooleanField(default=False)
    webhook_url = models.URLField(blank=True)
    
    triggered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'price_alerts'
        indexes = [
            models.Index(fields=['user', 'is_active', 'status']),
            models.Index(fields=['stock', 'is_active']),
        ]
        ordering = ['-created_at']

class Notification(models.Model):
    class NotificationType(models.TextChoices):
        ALERT = 'alert', 'Price Alert'
        SYSTEM = 'system', 'System Notification'
        INFO = 'info', 'Information'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NotificationType.choices)
    title = models.CharField(max_length=255)
    message = models.TextField()
    
    alert = models.ForeignKey(
        PriceAlert,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        indexes = [
            models.Index(fields=['user', 'is_read', '-created_at']),
        ]
        ordering = ['-created_at']