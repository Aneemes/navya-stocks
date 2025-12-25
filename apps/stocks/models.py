import uuid
from django.db import models
from django.core.validators import MinValueValidator

class StockManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)

    def by_exchange(self, exchange):
        return self.filter(exchange=exchange, is_active=True)

class Stock(models.Model):
    class Exchange(models.TextChoices):
        NYSE = 'NYSE', 'New York Stock Exchange'
        NASDAQ = 'NASDAQ', 'NASDAQ'
        LSE = 'LSE', 'London Stock Exchange'
        TSE = 'TSE', 'Tokyo Stock Exchange'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    symbol = models.CharField(max_length=10, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    exchange = models.CharField(max_length=20, choices=Exchange.choices)
    currency = models.CharField(max_length=3, default='USD')
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StockManager()

    class Meta:
        db_table = 'stocks'
        indexes = [
            models.Index(fields=['symbol', 'is_active']),
            models.Index(fields=['exchange', 'is_active']),
        ]
        ordering = ['symbol']

    def __str__(self):
        return f"{self.symbol} - {self.name}"