import uuid
from django.db import models

from apps.accounts.models import User
from apps.stocks.models import Stock

class WatchlistManager(models.Manager):
    def for_user(self, user):
        return self.filter(user=user).prefetch_related('items__stock')

    def with_items(self):
        return self.select_related('user').prefetch_related('items__stock')

class Watchlist(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='watchlists')
    name = models.CharField(max_length=255)
    is_default = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = WatchlistManager()

    class Meta:
        db_table = 'watchlists'
        indexes = [
            models.Index(fields=['user', 'is_default']),
        ]
        unique_together = [['user', 'name']]
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.name}"

    def save(self, *args, **kwargs):
        # Ensure only one default watchlist per user
        if self.is_default:
            Watchlist.objects.filter(user=self.user, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

class WatchlistItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE, related_name='items')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    
    alert_thresholds = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)
    
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'watchlist_items'
        unique_together = [['watchlist', 'stock']]
        indexes = [
            models.Index(fields=['watchlist', 'added_at']),
        ]
        ordering = ['added_at']

    def __str__(self):
        return f"{self.watchlist.name} - {self.stock.symbol}"