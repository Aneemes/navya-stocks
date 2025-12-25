import uuid
from rest_framework.response import Response
from django.core.cache import cache

class StandardResponseMixin:
    """
    Mixin to provide standardized API responses
    """
    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        
        # Add request ID for correlation
        request_id = getattr(request, 'request_id', str(uuid.uuid4()))
        
        # Wrap response in standard envelope
        if hasattr(response, 'data') and isinstance(response.data, dict):
            if 'data' not in response.data and 'errors' not in response.data:
                response.data = {
                    'data': response.data,
                    'meta': {
                        'request_id': request_id,
                        'timestamp': self._get_timestamp()
                    },
                    'errors': []
                }
        
        return response

    def _get_timestamp(self):
        from django.utils import timezone
        return timezone.now().isoformat()

class CachedListMixin:
    """
    Mixin to cache list responses
    """
    cache_key_prefix = 'list'
    cache_timeout = 300  # 5 minutes

    def list(self, request, *args, **kwargs):
        if not hasattr(self, 'cache_key_prefix'):
            return super().list(request, *args, **kwargs)
        
        # Generate cache key from query params
        cache_key = self._generate_cache_key(request)
        cached_response = cache.get(cache_key)
        
        if cached_response:
            return Response(cached_response)
        
        response = super().list(request, *args, **kwargs)
        
        if response.status_code == 200:
            cache.set(cache_key, response.data, self.cache_timeout)
        
        return response

    def _generate_cache_key(self, request):
        params = sorted(request.query_params.items())
        params_str = '&'.join([f"{k}={v}" for k, v in params])
        return f"{self.cache_key_prefix}:{params_str}"