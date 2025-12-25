import time
import logging
import requests
from decimal import Decimal
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

class PriceFetcherService:
    """
    Service to fetch stock prices from external API
    Implements rate limiting and graceful fallback
    """
    
    def __init__(self):
        self.api_url = settings.STOCK_API_URL
        self.api_key = settings.STOCK_API_KEY
        self.rate_limit_delay = 0.2  # 200ms between requests
        self.last_request_time = 0

    def fetch_price(self, symbol):
        """
        Fetch current price for a stock symbol
        Returns dict with price and timestamp or None on failure
        """
        try:
            # Rate limiting
            elapsed = time.time() - self.last_request_time
            if elapsed < self.rate_limit_delay:
                time.sleep(self.rate_limit_delay - elapsed)
            
            # Make API request
            response = requests.get(
                f"{self.api_url}/quote/{symbol}",
                headers={'X-API-Key': self.api_key},
                timeout=10
            )
            
            self.last_request_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'price': Decimal(str(data['price'])),
                    'volume': int(data.get('volume', 0)),
                    'timestamp': timezone.now()
                }
            elif response.status_code == 429:
                logger.warning(f"Rate limited when fetching {symbol}")
                return None
            else:
                logger.error(f"API error for {symbol}: {response.status_code}")
                return None
        
        except requests.RequestException as e:
            logger.error(f"Network error fetching {symbol}: {e}")
            return None
        except (ValueError, KeyError) as e:
            logger.error(f"Invalid data format for {symbol}: {e}")
            return None

    def fetch_historical(self, symbol, start_date, end_date):
        """
        Fetch historical price data
        Returns list of price data points
        """
        try:
            response = requests.get(
                f"{self.api_url}/historical/{symbol}",
                params={
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                },
                headers={'X-API-Key': self.api_key},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()['data']
            return []
        
        except Exception as e:
            logger.error(f"Error fetching historical data for {symbol}: {e}")
            return []