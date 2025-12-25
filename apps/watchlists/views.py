from django.db import transaction
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema

from apps.stocks.models import Stock
from .models import Watchlist, WatchlistItem
from common.mixins import StandardResponseMixin
from apps.accounts.permissions import WatchlistPermission, IsOwnerOrAdmin
from .serializers import (
    WatchlistSerializer, WatchlistCreateSerializer, WatchlistItemSerializer, 
    WatchlistItemCreateSerializer, BulkWatchlistItemSerializer
)

@extend_schema(tags=['Watchlists'])
class WatchlistViewSet(StandardResponseMixin, viewsets.ModelViewSet):
    serializer_class = WatchlistSerializer
    permission_classes = [IsAuthenticated, WatchlistPermission]

    def get_queryset(self):
        if self.request.user.is_admin():
            return Watchlist.objects.with_items()
        return Watchlist.objects.for_user(self.request.user)

    def get_serializer_class(self):
        if self.action == 'create':
            return WatchlistCreateSerializer
        return WatchlistSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def add_stock(self, request, pk=None):
        """Add a stock to watchlist"""
        watchlist = self.get_object()
        serializer = WatchlistItemCreateSerializer(
            data=request.data,
            context={'watchlist': watchlist}
        )
        serializer.is_valid(raise_exception=True)
        
        item = serializer.save(watchlist=watchlist)
        
        return Response(
            WatchlistItemSerializer(item).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def bulk_add_stocks(self, request, pk=None):
        """Bulk add stocks to watchlist"""
        watchlist = self.get_object()
        serializer = BulkWatchlistItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        stock_ids = serializer.validated_data['stock_ids']
        stocks = Stock.objects.filter(id__in=stock_ids, is_active=True)
        existing_stock_ids = set(
            watchlist.items.values_list('stock_id', flat=True)
        )
        
        items_to_create = [
            WatchlistItem(watchlist=watchlist, stock=stock)
            for stock in stocks
            if stock.id not in existing_stock_ids
        ]
        
        with transaction.atomic():
            created_items = WatchlistItem.objects.bulk_create(items_to_create)
        
        return Response(
            {
                'added': len(created_items),
                'already_exists': len(stock_ids) - len(created_items)
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def remove_stock(self, request, pk=None):
        """Remove a stock from watchlist"""
        watchlist = self.get_object()
        stock_id = request.data.get('stock_id')
        
        if not stock_id:
            return Response(
                {'detail': 'stock_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        deleted_count, _ = WatchlistItem.objects.filter(
            watchlist=watchlist,
            stock_id=stock_id
        ).delete()
        
        if deleted_count == 0:
            return Response(
                {'detail': 'Stock not found in watchlist'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # return Response(status=status.HTTP_204_NO_CONTENT)
        #         {'detail': 'Stock not found in watchlist'},
        #         status=status.HTTP_404_NOT_FOUND
        #     )
        
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def items(self, request, pk=None):
        """Get watchlist items with pagination"""
        watchlist = self.get_object()
        items = watchlist.items.select_related('stock').all()
        page = self.paginate_queryset(items)
        serializer = WatchlistItemSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)