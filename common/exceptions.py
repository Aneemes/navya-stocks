import logging

from rest_framework.views import exception_handler
from rest_framework.exceptions import NotAuthenticated

logger = logging.getLogger(__name__)

class DomainException(Exception):
    """Base exception for domain-specific errors"""
    def __init__(self, code, message, status_code=400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class WatchlistLimitExceeded(DomainException):
    def __init__(self):
        super().__init__(
            'WATCHLIST_001',
            'Watchlist limit exceeded for your account tier',
            403
        )

class StockAlreadyInWatchlist(DomainException):
    def __init__(self):
        super().__init__(
            'WATCHLIST_002',
            'Stock already exists in this watchlist',
            409
        )

class InvalidPriceData(DomainException):
    def __init__(self, reason):
        super().__init__(
            'PRICING_001',
            f'Invalid price data: {reason}',
            400
        )

def custom_exception_handler(exc, context):
    """
    Custom exception handler for standardized error responses
    """
    response = exception_handler(exc, context)
    request = context.get('request')
    request_id = getattr(request, 'request_id', 'unknown') if request else 'unknown'
    
    if response is not None:
        # Handle domain exceptions
        if isinstance(exc, DomainException):
            response.data = {
                'data': None,
                'meta': {
                    'request_id': request_id
                },
                'errors': [{
                    'code': exc.code,
                    'title': exc.message,
                    'detail': exc.message,
                    'status': exc.status_code
                }]
            }
            response.status_code = exc.status_code
        else:
            # Check if this is an unauthenticated access to protected resource
            if response.status_code == 403 and isinstance(exc, NotAuthenticated):
                response.status_code = 401
            
            # Standardizing DRF errors
            errors = []
            if isinstance(response.data, dict):
                for field, messages in response.data.items():
                    if isinstance(messages, list):
                        for message in messages:
                            errors.append({
                                'code': f'VALIDATION_{field.upper()}',
                                'title': 'Validation Error',
                                'detail': str(message),
                                'field': field,
                                'status': response.status_code
                            })
            
            response.data = {
                'data': None,
                'meta': {
                    'request_id': request_id
                },
                'errors': errors if errors else [{'detail': str(exc)}]
            }
    
    # Log errors
    if response and response.status_code >= 500:
        logger.error(
            f"Server error: {exc}",
            extra={'request_id': request_id}
        )
    
    return response