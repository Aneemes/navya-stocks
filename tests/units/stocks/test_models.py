import pytest
from django.db import IntegrityError

from apps.stocks.models import Stock

@pytest.mark.django_db
class TestStockModel:
    
    def test_create_stock(self):
        stock = Stock.objects.create(
            symbol='GOOGL',
            name='Alphabet Inc.',
            exchange=Stock.Exchange.NASDAQ,
            currency='USD'
        )
        
        assert stock.symbol == 'GOOGL'
        assert stock.name == 'Alphabet Inc.'
        assert stock.exchange == 'NASDAQ'
        assert stock.currency == 'USD'
        assert stock.is_active is True

    def test_symbol_must_be_unique(self, stock_aapl):
        with pytest.raises(IntegrityError):
            Stock.objects.create(
                symbol='AAPL',
                name='Another Apple',
                exchange=Stock.Exchange.NYSE
            )

    def test_active_manager(self):
        active = Stock.objects.create(
            symbol='ACTIVE',
            name='Active Stock',
            exchange=Stock.Exchange.NASDAQ,
            is_active=True
        )
        inactive = Stock.objects.create(
            symbol='INACTIVE',
            name='Inactive Stock',
            exchange=Stock.Exchange.NASDAQ,
            is_active=False
        )
        
        active_stocks = Stock.objects.active()
        
        assert active in active_stocks
        assert inactive not in active_stocks

    def test_by_exchange_manager(self):
        nasdaq_stock = Stock.objects.create(
            symbol='NASDAQ1',
            name='NASDAQ Stock',
            exchange=Stock.Exchange.NASDAQ
        )
        nyse_stock = Stock.objects.create(
            symbol='NYSE1',
            name='NYSE Stock',
            exchange=Stock.Exchange.NYSE
        )
        
        nasdaq_stocks = Stock.objects.by_exchange('NASDAQ')
        
        assert nasdaq_stock in nasdaq_stocks
        assert nyse_stock not in nasdaq_stocks

    def test_metadata_field_accepts_json(self):
        stock = Stock.objects.create(
            symbol='META',
            name='Meta Stock',
            exchange=Stock.Exchange.NASDAQ,
            metadata={'sector': 'Technology', 'market_cap': '2.5T'}
        )
        
        assert stock.metadata['sector'] == 'Technology'
        assert stock.metadata['market_cap'] == '2.5T'