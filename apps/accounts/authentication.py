from django.utils import timezone
from rest_framework import authentication, exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import APIKey

class APIKeyAuthentication(authentication.BaseAuthentication):
    """
    API Key authentication for service-to-service communication
    """
    def authenticate(self, request):
        api_key = request.META.get('HTTP_X_API_KEY')
        if not api_key:
            return None
        try:
            key_obj = APIKey.objects.select_related('user').get(
                key=api_key,
                is_active=True
            )
            if key_obj.expires_at and key_obj.expires_at < timezone.now():
                raise exceptions.AuthenticationFailed('API key expired')
            
            key_obj.last_used_at = timezone.now()
            key_obj.save(update_fields=['last_used_at'])
            
            return (key_obj.user, key_obj)
        
        except APIKey.DoesNotExist:
            raise exceptions.AuthenticationFailed('Invalid API key')

class HybridAuthentication(authentication.BaseAuthentication):
    """
    Supports both JWT and API Key authentication
    """
    def authenticate(self, request):
        # Try API Key first
        api_key_auth = APIKeyAuthentication()
        result = api_key_auth.authenticate(request)
        if result:
            return result
        
        # Fall back to JWT
        jwt_auth = JWTAuthentication()
        return jwt_auth.authenticate(request)