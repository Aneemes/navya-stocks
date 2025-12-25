import pytest

from apps.stocks.models import Stock
from apps.stocks.serializers import StockSerializer, StockCreateSerializer

@pytest.mark.django_db
class TestStockSerializer:
    def test_serializes_stock_with_latest_price(self, stock_aapl, sample_prices):
        serializer = StockSerializer(stock_aapl)
        
        assert serializer.data['symbol'] == 'AAPL'
        assert serializer.data['name'] == 'Apple Inc.'
        assert 'latest_price' in serializer.data
        assert serializer.data['latest_price'] is not None

    def test_serializes_stock_without_price(self, stock_msft):
        serializer = StockSerializer(stock_msft)
        
        assert serializer.data['latest_price'] is None

@pytest.mark.django_db
class TestStockCreateSerializer:
    def test_creates_stock_with_uppercase_symbol(self):
        data = {
            'symbol': 'googl',
            'name': 'Alphabet Inc.',
            'exchange': 'NASDAQ',
            'currency': 'USD'
        }
        serializer = StockCreateSerializer(data=data)
        assert serializer.is_valid()
        stock = serializer.save()
        assert stock.symbol == 'GOOGL'

    def test_validates_required_fields(self):
        data = {'symbol': 'TEST'}
        serializer = StockCreateSerializer(data=data)
        
        assert not serializer.is_valid()
        assert 'name' in serializer.errors
        assert 'exchange' in serializer.errors