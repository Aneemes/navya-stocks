from celery import shared_task
from django.utils import timezone
from django.core.cache import cache
from django.db import transaction
from .models import StockPrice
from apps.stocks.models import Stock
from .services import PriceFetcherService
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_stock_price(self, stock_id):
    """
    Fetch price for a single stock
    Idempotent and retries on failure
    """
    try:
        stock = Stock.objects.get(id=stock_id, is_active=True)
        service = PriceFetcherService()
        
        price_data = service.fetch_price(stock.symbol)
        
        if price_data:
            # Create price record
            stock_price = StockPrice.objects.create(
                stock=stock,
                price=price_data['price'],
                volume=price_data.get('volume', 0),
                source=StockPrice.Source.API,
                timestamp=price_data['timestamp']
            )
            
            # Invalidate cache
            cache_key = f"stock:latest:{stock.id}"
            cache.delete(cache_key)
            
            # Trigger alert evaluation
            from apps.notifications.tasks import evaluate_stock_alerts
            evaluate_stock_alerts.delay(stock.id, float(stock_price.price))
            
            logger.info(f"Fetched price for {stock.symbol}: {stock_price.price}")
            return {'success': True, 'stock': stock.symbol, 'price': str(stock_price.price)}
        
        return {'success': False, 'stock': stock.symbol, 'reason': 'No data returned'}
    
    except Stock.DoesNotExist:
        logger.error(f"Stock {stock_id} not found")
        return {'success': False, 'reason': 'Stock not found'}
    
    except Exception as exc:
        logger.error(f"Error fetching price for stock {stock_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def fetch_all_stock_prices():
    """
    Fetch prices for all active stocks
    Creates individual tasks for each stock
    """
    active_stocks = Stock.objects.filter(is_active=True).values_list('id', flat=True)
    
    for stock_id in active_stocks:
        fetch_stock_price.delay(str(stock_id))
    
    logger.info(f"Queued price fetch for {len(active_stocks)} stocks")
    return {'queued': len(active_stocks)}


@shared_task
def bulk_import_historical_prices(stock_id, price_data_list):
    """
    Bulk import historical price data
    Used for backfilling or large imports
    """
    try:
        stock = Stock.objects.get(id=stock_id)
        
        prices_to_create = []
        for data in price_data_list:
            prices_to_create.append(StockPrice(
                stock=stock,
                price=data['price'],
                volume=data.get('volume', 0),
                source=StockPrice.Source.API,
                timestamp=data['timestamp']
            ))
        
        with transaction.atomic():
            created = StockPrice.objects.bulk_create(
                prices_to_create,
                ignore_conflicts=True,
                batch_size=1000
            )
        
        logger.info(f"Imported {len(created)} historical prices for {stock.symbol}")
        return {'success': True, 'imported': len(created)}
    
    except Exception as exc:
        logger.error(f"Error importing historical prices: {exc}")
        raise