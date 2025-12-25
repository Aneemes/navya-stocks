import logging
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone

logger = logging.getLogger(__name__)

def liveness_check(request):
    """
    Liveness probe: Is the application running?
    Returns 200 if the app is alive and can handle requests.
    """
    try:
        return JsonResponse({
            'status': 'alive',
            'timestamp': timezone.now().isoformat(),
        }, status=200)
    except Exception as e:
        logger.error(f"Liveness check failed: {str(e)}")
        return JsonResponse({
            'status': 'dead',
            'error': str(e),
        }, status=500)

urlpatterns = [
    path('', liveness_check, name='liveness'),
]