import uuid
from django.db import models
from django.core.validators import MinValueValidator

from apps.stocks.models import Stock

class StockPriceManager(models.Manager):
    def latest_for_stock(self, stock):
        return self.filter(stock=stock).order_by('-timestamp').first()

    def latest_for_stock_id(self, stock_id):
        return self.filter(stock_id=stock_id).order_by('-timestamp').first()

    def historical_range(self, stock, start_date, end_date):
        return self.filter(
            stock=stock,
            timestamp__gte=start_date,
            timestamp__lte=end_date
        ).order_by('timestamp')

    def bulk_create_safe(self, prices):
        """Bulk create with duplicate protection"""
        return self.bulk_create(prices, ignore_conflicts=True, batch_size=1000)

class StockPrice(models.Model):
    class Source(models.TextChoices):
        API = 'api', 'External API'
        MANUAL = 'manual', 'Manual Entry'
        WEBHOOK = 'webhook', 'Webhook'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='prices')
    price = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        validators=[MinValueValidator(0.000001)]
    )
    volume = models.BigIntegerField(default=0, validators=[MinValueValidator(0)])
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.API)
    timestamp = models.DateTimeField(db_index=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StockPriceManager()

    class Meta:
        db_table = 'stock_prices'
        indexes = [
            models.Index(fields=['stock', '-timestamp']),
            models.Index(fields=['timestamp']),
        ]
        unique_together = [['stock', 'timestamp', 'source']]
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.stock.symbol} @ {self.price} ({self.timestamp})"
