from rest_framework import permissions
from rest_framework.exceptions import NotAuthenticated

class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_admin()

class IsPremiumUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_premium()

class IsOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin():
            return True
        
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False

class WatchlistPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated()
        
        # Check watchlist creation limits
        if view.action == 'create':
            watchlist_count = request.user.watchlists.count()
            
            if request.user.account_tier == 'standard' and watchlist_count >= 1:
                self.message = 'Standrd user can only create of 1 watchlist'
                return False
            
            if request.user.account_tier == 'premium' and watchlist_count >= 10:
                self.message = 'Premium user can create maximum of 10 watchlists'
                return False
        
        return True

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user or request.user.is_admin()