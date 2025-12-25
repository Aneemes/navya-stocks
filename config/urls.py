from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenBlacklistView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from apps.accounts.views import UserViewSet, APIKeyViewSet, CustomTokenObtainView, LogoutView
from apps.stocks.views import StockViewSet
from apps.pricing.views import StockPriceViewSet
from apps.watchlists.views import WatchlistViewSet
from apps.notifications.views import PriceAlertViewSet, NotificationViewSet

# API Router
router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'api-keys', APIKeyViewSet, basename='apikey')
router.register(r'stocks', StockViewSet, basename='stock')
router.register(r'prices', StockPriceViewSet, basename='stockprice')
router.register(r'watchlists', WatchlistViewSet, basename='watchlist')
router.register(r'alerts', PriceAlertViewSet, basename='pricealert')
router.register(r'notifications', NotificationViewSet, basename='notification')

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API v1
    path('api/v1/', include(router.urls)),
    
    # Authentication
    path('api/v1/auth/login/', CustomTokenObtainView.as_view(), name='token_obtain'),
    path('api/v1/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/v1/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # path('api/v1/auth/register/', UserViewSet.as_view({'post': 'register'}), name='register'),
    path('api/v1/token/blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),

    # Health checks
    path('health/live/', include('health.urls.liveness')),
    path('health/ready/', include('health.urls.readiness')),
    
]

urlpatterns += [
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]