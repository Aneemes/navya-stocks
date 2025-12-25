from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema

from .models import Stock
from .serializers import StockSerializer, StockCreateSerializer
from apps.accounts.permissions import IsAdmin
from common.mixins import StandardResponseMixin, CachedListMixin
from common.pagination import CursorPagination

@extend_schema(tags=['Stocks'])
class StockViewSet(StandardResponseMixin, CachedListMixin, viewsets.ModelViewSet):
    queryset = Stock.objects.active().order_by('symbol')
    serializer_class = StockSerializer
    pagination_class = CursorPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['exchange', 'currency', 'is_active']
    search_fields = ['symbol', 'name']
    ordering_fields = ['symbol', 'name', 'created_at']
    cache_key_prefix = 'stocks'
    cache_timeout = 300  # 5 minutes

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'create':
            return StockCreateSerializer
        return StockSerializer

    @action(detail=True, methods=['get'])
    def latest_price(self, request, pk=None):
        """Get latest price for a stock"""
        stock = self.get_object()
        from apps.pricing.models import StockPrice
        from apps.pricing.serializers import StockPriceSerializer
        
        latest = StockPrice.objects.latest_for_stock(stock)
        if not latest:
            return Response(
                {'detail': 'No price data available'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = StockPriceSerializer(latest)
        return Response({
            'data': serializer.data,
            'meta': {},
            'errors': []
        })
