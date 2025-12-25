from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated

from .models import PriceAlert, Notification
from .serializers import PriceAlertSerializer, PriceAlertCreateSerializer, NotificationSerializer

from common.mixins import StandardResponseMixin

@extend_schema(tags=['Price Alerts'])
class PriceAlertViewSet(StandardResponseMixin, viewsets.ModelViewSet):
    serializer_class = PriceAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PriceAlert.objects.filter(user=self.request.user).select_related('stock')

    def get_serializer_class(self):
        if self.action == 'create':
            return PriceAlertCreateSerializer
        return PriceAlertSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate an alert"""
        alert = self.get_object()
        alert.is_active = False
        alert.save()
        
        return Response(PriceAlertSerializer(alert).data)

@extend_schema(tags=['Notifications'])
class NotificationViewSet(StandardResponseMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        updated = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True, read_at=timezone.now())
        
        return Response({'marked_read': updated})