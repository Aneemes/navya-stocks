import pytest
from apps.stocks.models import Stock

@pytest.mark.django_db
class TestStockManager:
    
    def test_active_returns_only_active_stocks(self):
        active1 = Stock.objects.create(symbol='A1', name='A1', exchange='NASDAQ')
        active2 = Stock.objects.create(symbol='A2', name='A2', exchange='NASDAQ')
        inactive = Stock.objects.create(
            symbol='I1', name='I1', exchange='NASDAQ', is_active=False
        )
        
        results = list(Stock.objects.active())
        
        assert len(results) >= 2
        assert active1 in results
        assert active2 in results
        assert inactive not in results

    def test_by_exchange_filters_correctly(self):
        nasdaq1 = Stock.objects.create(symbol='N1', name='N1', exchange='NASDAQ')
        nasdaq2 = Stock.objects.create(symbol='N2', name='N2', exchange='NASDAQ')
        nyse1 = Stock.objects.create(symbol='Y1', name='Y1', exchange='NYSE')
        
        nasdaq_results = list(Stock.objects.by_exchange('NASDAQ'))
        
        assert nasdaq1 in nasdaq_results
        assert nasdaq2 in nasdaq_results
        assert nyse1 not in nasdaq_results

    def test_by_exchange_excludes_inactive(self):
        active = Stock.objects.create(symbol='ACT', name='ACT', exchange='NASDAQ')
        inactive = Stock.objects.create(
            symbol='INACT', name='INACT', exchange='NASDAQ', is_active=False
        )
        
        results = list(Stock.objects.by_exchange('NASDAQ'))
        
        assert active in results
        assert inactive not in results