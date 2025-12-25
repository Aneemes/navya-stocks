import pytest
from decimal import Decimal
from django.utils import timezone
from unittest.mock import patch, MagicMock

from apps.pricing.models import StockPrice
from apps.pricing.tasks import fetch_stock_price, fetch_all_stock_prices, bulk_import_historical_prices

@pytest.mark.django_db
class TestFetchStockPriceTask:
    
    @patch('apps.pricing.tasks.PriceFetcherService')
    def test_fetch_price_success(self, mock_service, stock_aapl):
        mock_instance = mock_service.return_value
        mock_instance.fetch_price.return_value = {
            'price': Decimal('175.50'),
            'volume': 5000000,
            'timestamp': timezone.now()
        }
        result = fetch_stock_price(str(stock_aapl.id))
        assert result['success'] is True
        assert result['stock'] == 'AAPL'
        assert 'price' in result
        
        # Verify price was saved
        assert StockPrice.objects.filter(stock=stock_aapl).exists()

    @patch('apps.pricing.tasks.PriceFetcherService')
    def test_fetch_price_handles_api_failure(self, mock_service, stock_aapl):
        mock_instance = mock_service.return_value
        mock_instance.fetch_price.return_value = None
        result = fetch_stock_price(str(stock_aapl.id))
        assert result['success'] is False
        assert 'reason' in result

    def test_fetch_price_with_invalid_stock_id(self):
        fake_id = '00000000-0000-0000-0000-000000000000'
        result = fetch_stock_price(fake_id)
        assert result['success'] is False
        assert 'Stock not found' in result['reason']

    @patch('apps.pricing.tasks.PriceFetcherService')
    @patch('apps.pricing.tasks.cache')
    def test_fetch_price_invalidates_cache(self, mock_cache, mock_service, stock_aapl):
        mock_instance = mock_service.return_value
        mock_instance.fetch_price.return_value = {
            'price': Decimal('175.50'),
            'volume': 5000000,
            'timestamp': timezone.now()
        }
        fetch_stock_price(str(stock_aapl.id))
        # Verify cache was invalidated
        expected_key = f"stock:latest:{stock_aapl.id}"
        mock_cache.delete.assert_called_with(expected_key)

    @patch('apps.pricing.tasks.PriceFetcherService')
    @patch('apps.notifications.tasks.evaluate_stock_alerts')
    def test_fetch_price_triggers_alert_evaluation(self, mock_alert_task, mock_service, stock_aapl):
        mock_instance = mock_service.return_value
        price_value = Decimal('175.50')
        mock_instance.fetch_price.return_value = {
            'price': price_value,
            'volume': 5000000,
            'timestamp': timezone.now()
        }
        
        fetch_stock_price(str(stock_aapl.id))
        
        # Verify alert evaluation was triggered
        mock_alert_task.delay.assert_called_once()
        call_args = mock_alert_task.delay.call_args[0]
        assert str(stock_aapl.id) == str(call_args[0])
        assert float(price_value) == call_args[1]


@pytest.mark.django_db
class TestFetchAllStockPricesTask:
    @patch('apps.pricing.tasks.fetch_stock_price')
    def test_queues_tasks_for_all_active_stocks(self, mock_task, stock_aapl, stock_msft):
        fetch_all_stock_prices()
        # Should queue tasks for both active stocks
        assert mock_task.delay.call_count >= 2

    @patch('apps.pricing.tasks.fetch_stock_price')
    def test_skips_inactive_stocks(self, mock_task, stock_aapl):
        # Create inactive stock
        from apps.stocks.models import Stock
        inactive = Stock.objects.create(
            symbol='INACTIVE',
            name='Inactive Stock',
            exchange='NASDAQ',
            is_active=False
        )
        fetch_all_stock_prices()
        # Verify inactive stock was not queued
        queued_ids = [call[0][0] for call in mock_task.delay.call_args_list]
        assert str(stock_aapl.id) in queued_ids
        assert str(inactive.id) not in queued_ids


@pytest.mark.django_db
class TestBulkImportHistoricalPrices:
    def test_bulk_import_creates_prices(self, stock_aapl):
        now = timezone.now()
        price_data = [
            {'price': '150.00', 'volume': 1000000, 'timestamp': now - timezone.timedelta(days=i)}
            for i in range(5)
        ]
        result = bulk_import_historical_prices(str(stock_aapl.id), price_data)
        assert result['success'] is True
        assert result['imported'] >= 5
        assert StockPrice.objects.filter(stock=stock_aapl).count() >= 5

    def test_bulk_import_ignores_duplicates(self, stock_aapl):
        now = timezone.now()
        StockPrice.objects.create(
            stock=stock_aapl,
            price=Decimal('150.00'),
            timestamp=now
        )
        price_data = [
            {'price': '150.00', 'volume': 1000000, 'timestamp': now},
            {'price': '151.00', 'volume': 1000000, 'timestamp': now - timezone.timedelta(hours=1)}
        ]
        result = bulk_import_historical_prices(str(stock_aapl.id), price_data)
        assert result['success'] is True
        #Should only create one new record (duplicate ignored)