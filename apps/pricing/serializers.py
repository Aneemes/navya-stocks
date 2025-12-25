from rest_framework import serializers

from .models import StockPrice
from apps.stocks.serializers import StockSerializer

class StockPriceSerializer(serializers.ModelSerializer):
    stock_details = StockSerializer(source='stock', read_only=True)
    class Meta:
        model = StockPrice
        fields = [
            'id', 'stock', 'stock_details', 'price',
            'volume', 'source', 'timestamp', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class StockPriceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockPrice
        fields = ['stock', 'price', 'volume', 'source', 'timestamp']

    def validate(self, attrs):
        exists = StockPrice.objects.filter(
            stock=attrs['stock'],
            timestamp=attrs['timestamp'],
            source=attrs['source']
        ).exists()
        if exists:
            raise serializers.ValidationError('Price already exists for this timestamp and source')
        return attrs

class HistoricalPriceQuerySerializer(serializers.Serializer):
    symbol = serializers.CharField(required=True)
    start_date = serializers.DateTimeField(required=True)
    end_date = serializers.DateTimeField(required=True)
    aggregation = serializers.ChoiceField(
        choices=['raw', 'daily', 'weekly', 'monthly'],
        default='raw'
    )

    def validate(self, attrs):
        if attrs['start_date'] >= attrs['end_date']:
            raise serializers.ValidationError('start_date must be before end_date')
        return attrs