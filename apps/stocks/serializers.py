from rest_framework import serializers

from .models import Stock
from apps.pricing.models import StockPrice

class StockSerializer(serializers.ModelSerializer):
    latest_price = serializers.SerializerMethodField()

    class Meta:
        model = Stock
        fields = [
            'id', 'symbol', 'name', 'exchange',
            'currency', 'is_active', 'metadata',
            'latest_price', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_latest_price(self, obj):
        latest = StockPrice.objects.latest_for_stock(obj)
        if latest:
            return {
                'price': str(latest.price),
                'timestamp': latest.timestamp,
                'source': latest.source
            }
        return None

class StockCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stock
        fields = ['symbol', 'name', 'exchange', 'currency', 'metadata']

    def validate_symbol(self, value):
        return value.upper()