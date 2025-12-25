import uuid
import time
import logging

from django.core.cache import cache
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

class RequestIDMiddleware(MiddlewareMixin):
    """
    Add unique request ID for correlation and tracking
    """
    def process_request(self, request):
        request_id = request.META.get('HTTP_X_REQUEST_ID', str(uuid.uuid4()))
        request.request_id = request_id
        return None

    def process_response(self, request, response):
        if hasattr(request, 'request_id'):
            response['X-Request-ID'] = request.request_id
        return response

class LoggingMiddleware(MiddlewareMixin):
    """
    Structured logging for all requests
    """
    def process_request(self, request):
        request.start_time = time.time()
        return None

    def process_response(self, request, response):
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
            
            log_data = {
                'request_id': getattr(request, 'request_id', 'unknown'),
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
                'user': str(request.user) if request.user.is_authenticated else 'anonymous',
                'ip': self._get_client_ip(request)
            }
            
            logger.info('request_completed', extra=log_data)
        
        return response

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')

class RateLimitMiddleware(MiddlewareMixin):
    """
    Simple rate limiting based on user tier
    """
    def process_request(self, request):
        if not request.user.is_authenticated:
            return None
        
        # Get rate limit for user tier
        # requests per min
        rate_limits = {
            'standard': 10,
            'premium': 100,
            'admin': 1000
        }
        
        limit = rate_limits.get(request.user.account_tier, 10)
        cache_key = f"rate_limit:{request.user.id}:{int(time.time() / 60)}"
        
        current = cache.get(cache_key, 0)
        
        if current >= limit:
            from django.http import JsonResponse
            return JsonResponse(
                {
                    'errors': [{
                        'code': 'RATE_LIMIT_EXCEEDED',
                        'title': 'Rate Limit Exceeded',
                        'detail': f'You have exceeded the rate limit of {limit} requests per minute',
                        'status': 429
                    }]
                },
                status=429
            )
        
        cache.set(cache_key, current + 1, 60)
        return None