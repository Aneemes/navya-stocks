import logging
from django.http import JsonResponse
from django.urls import path
from django.db import connection
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)

def readiness_check(request):
    """
    Readiness probe: Is the application ready to serve traffic?
    Checks all critical dependencies and returns their health status.
    In development, some checks may be optional.
    """
    checks = {}
    is_dev = settings.DEBUG
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks['database'] = {'status': 'healthy', 'critical': True}
    except Exception as e:
        logger.error(f"Database check failed: {str(e)}")
        checks['database'] = {'status': 'unhealthy', 'critical': True, 'error': str(e)}
    
    try:
        cache.set('health_check', 'ok', 1)
        value = cache.get('health_check')
        if value == 'ok':
            checks['cache'] = {'status': 'healthy', 'critical': True}
        else:
            raise Exception("Cache get/set mismatch")
    except Exception as e:
        logger.error(f"Cache check failed: {str(e)}")
        checks['cache'] = {'status': 'unhealthy', 'critical': True, 'error': str(e)}
    
    try:
        from celery import current_app
        inspect = current_app.control.inspect()
        
        # Use a timeout to avoid hanging
        stats = inspect.stats(timeout=2)
        
        if stats:
            checks['celery'] = {
                'status': 'healthy',
                'critical': not is_dev,
                'workers': len(stats)
            }
        else:
            msg = 'No workers available'
            if is_dev:
                logger.warning(f"Celery check: {msg}")
                checks['celery'] = {'status': 'warning', 'critical': False, 'message': msg}
            else:
                raise Exception(msg)
    except Exception as e:
        logger.warning(f"Celery check failed: {str(e)}")
        checks['celery'] = {
            'status': 'unhealthy',
            'critical': not is_dev,
            'error': str(e)
        }
    
    critical_healthy = all(
        check.get('status') == 'healthy'
        for check in checks.values()
        if check.get('critical', False)
    )
    
    all_healthy = all(check.get('status') == 'healthy' for check in checks.values())
    
    if critical_healthy:
        status = 'ready'
        status_code = 200
    else:
        status = 'not_ready'
        status_code = 503
    
    response_data = {
        'status': status,
        'checks': checks,
        'environment': 'development' if is_dev else 'production',
    }
    
    logger.info(f"Readiness check: {status} ({status_code})")
    
    return JsonResponse(response_data, status=status_code)

urlpatterns = [
    path('', readiness_check, name='readiness'),
]