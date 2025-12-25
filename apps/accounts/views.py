import secrets
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework.views import APIView
from django.contrib.auth import get_user_model

from .serializers import (
    UserSerializer, UserRegistrationSerializer,
    CustomTokenObtainPairSerializer, APIKeySerializer, LogoutSerializer
)
from .models import APIKey
from common.mixins import StandardResponseMixin

User = get_user_model()

@extend_schema(tags=['Authentication'])
class CustomTokenObtainView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@extend_schema(tags=['Authentication'])
class LogoutView(StandardResponseMixin, APIView):
    """
    Logout endpoint.
    
    Request body:
    {
        "refresh": "your_refresh_token"
    }
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LogoutSerializer
    
    @extend_schema(
        request=LogoutSerializer,
        responses={200: None},
        description="Logout by blacklisting the refresh token"
    )
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            refresh_token = serializer.validated_data['refresh']
            
            # Blacklist the token
            token = RefreshToken(refresh_token)
            token.blacklist()
            
            return Response(
                {'detail': 'Successfully logged out'},
                status=status.HTTP_200_OK
            )
        
        except TokenError as e:
            return Response(
                {'detail': f'Invalid token: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'detail': f'Logout failed: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

@extend_schema(tags=['Users'])
class UserViewSet(StandardResponseMixin, viewsets.ModelViewSet):
    queryset = User.objects.active()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_admin():
            return User.objects.all()
        return User.objects.filter(id=self.request.user.id)

    @action(detail=False, methods=['get'])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @extend_schema(request=UserRegistrationSerializer, responses={201: UserSerializer}, tags=['Authentication'])
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED
        )

@extend_schema(tags=['API Keys'])
class APIKeyViewSet(StandardResponseMixin, viewsets.ModelViewSet):
    serializer_class = APIKeySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        api_key = f"sk_{secrets.token_urlsafe(32)}"
        serializer.save(user=self.request.user, key=api_key)