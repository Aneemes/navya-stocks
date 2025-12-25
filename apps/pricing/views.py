import datetime
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Min, Max, Avg, StdDev
from drf_spectacular.utils import extend_schema

from .models import StockPrice
from .serializers import (
    StockPriceSerializer, StockPriceCreateSerializer,
    HistoricalPriceQuerySerializer
)
from apps.stocks.models import Stock
from apps.accounts.permissions import IsAdmin
from common.mixins import StandardResponseMixin
from common.pagination import CursorPagination

@extend_schema(tags=['Stock Prices'])
class StockPriceViewSet(StandardResponseMixin, viewsets.ModelViewSet):
    queryset = StockPrice.objects.select_related('stock').all()
    serializer_class = StockPriceSerializer
    pagination_class = CursorPagination
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsAdmin()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == 'create':
            return StockPriceCreateSerializer
        return StockPriceSerializer

    @action(detail=False, methods=['post'])
    def historical(self, request):
        """
        Get historical prices with optional aggregation
        Premium feature: Standard users limited to 30 days
        """
        query_serializer = HistoricalPriceQuerySerializer(data=request.data)
        query_serializer.is_valid(raise_exception=True)
        
        symbol = query_serializer.validated_data['symbol']
        start_date = query_serializer.validated_data['start_date']
        end_date = query_serializer.validated_data['end_date']
        aggregation = query_serializer.validated_data['aggregation']
        
        # Check date range limits for non-premium users
        if not request.user.is_premium():
            max_days = 30
            if (end_date - start_date).days > max_days:
                return Response(
                    {'detail': f'Standard users can only query up to {max_days} days of history'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        try:
            stock = Stock.objects.get(symbol=symbol)
        except Stock.DoesNotExist:
            return Response(
                {'detail': 'Stock not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        prices = StockPrice.objects.historical_range(stock, start_date, end_date)
        
        if aggregation == 'raw':
            page = self.paginate_queryset(prices)
            serializer = StockPriceSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        aggregated = self._aggregate_prices(prices, aggregation)
        return Response(aggregated)

    def _aggregate_prices(self, prices, aggregation):
        """Aggregate price data by time period"""
        agg_data = prices.aggregate(
            min_price=Min('price'),
            max_price=Max('price'),
            avg_price=Avg('price'),
            volatility=StdDev('price')
        )
        
        return {
            'aggregation_type': aggregation,
            'min_price': agg_data['min_price'],
            'max_price': agg_data['max_price'],
            'avg_price': agg_data['avg_price'],
            'volatility': agg_data['volatility'],
            'data_points': prices.count()
        }

    @action(detail=False, methods=['post'], permission_classes=[IsAdmin])
    def bulk_create(self, request):
        """Bulk create stock prices (admin only)"""
        serializer = StockPriceCreateSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        
        prices = [StockPrice(**item) for item in serializer.validated_data]
        created = StockPrice.objects.bulk_create_safe(prices)
        
        return Response(
            {'created': len(created)},
            status=status.HTTP_201_CREATED
        )