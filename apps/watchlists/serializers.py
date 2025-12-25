from rest_framework import serializers

from .models import Watchlist, WatchlistItem
from apps.stocks.serializers import StockSerializer

class WatchlistItemSerializer(serializers.ModelSerializer):
    stock_details = StockSerializer(source='stock', read_only=True)
    latest_price = serializers.SerializerMethodField()

    class Meta:
        model = WatchlistItem
        fields = [
            'id', 'stock', 'stock_details', 'alert_thresholds',
            'notes', 'added_at', 'latest_price'
        ]
        read_only_fields = ['id', 'added_at']

    def get_latest_price(self, obj):
        from apps.pricing.models import StockPrice
        latest = StockPrice.objects.latest_for_stock(obj.stock)
        if latest:
            return str(latest.price)
        return None

class WatchlistSerializer(serializers.ModelSerializer):
    items = WatchlistItemSerializer(many=True, read_only=True)
    items_count = serializers.IntegerField(source='items.count', read_only=True)

    class Meta:
        model = Watchlist
        fields = [
            'id', 'name', 'is_default', 'items',
            'items_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

class WatchlistCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Watchlist
        fields = ['name', 'is_default']

class WatchlistItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WatchlistItem
        fields = ['stock', 'alert_thresholds', 'notes']

    def validate(self, attrs):
        watchlist = self.context.get('watchlist')
        
        if WatchlistItem.objects.filter(
            watchlist=watchlist,
            stock=attrs['stock']
        ).exists():
            raise serializers.ValidationError('Stock already exists in this watchlist')
        
        return attrs

class BulkWatchlistItemSerializer(serializers.Serializer):
    stock_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=50
    )