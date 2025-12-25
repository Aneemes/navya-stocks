from rest_framework import serializers
from .models import PriceAlert, Notification

class PriceAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceAlert
        fields = [
            'id', 'stock', 'watchlist_item', 'threshold_type',
            'threshold_value', 'status', 'is_active',
            'notify_email', 'notify_webhook', 'webhook_url',
            'triggered_at', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'status', 'triggered_at', 'created_at']

class PriceAlertCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceAlert
        fields = [
            'id', 'stock', 'watchlist_item', 'threshold_type',
            'threshold_value', 'status', 'is_active', 'created_at',
            'notify_email', 'notify_webhook', 'webhook_url', 'expires_at'
        ]
        read_only_fields = ['id', 'status', 'is_active', 'created_at']

    def validate_threshold_value(self, value):
        if value <= 0:
            raise serializers.ValidationError('Threshold value must be positive')
        return value

    def validate(self, attrs):
        if attrs.get('notify_webhook') and not attrs.get('webhook_url'):
            raise serializers.ValidationError('webhook_url is required when notify_webhook is True')
        return attrs

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'title', 'message',
            'alert', 'is_read', 'read_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']