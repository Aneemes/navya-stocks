import pytest
from rest_framework.exceptions import ValidationError

@pytest.mark.django_db
class TestSerializerValidation:
    
    def test_email_validation_rejects_invalid(self):
        """Test that invalid emails are rejected"""
        from apps.accounts.serializers import UserRegistrationSerializer
        
        invalid_emails = [
            'notanemail',
            '@example.com',
            'user@',
            'user name@example.com',
            'user@.com',
        ]
        
        for email in invalid_emails:
            serializer = UserRegistrationSerializer(data={
                'email': email,
                'password': 'ValidPass123!',
                'password_confirm': 'ValidPass123!',
                'full_name': 'Test User'
            })
            
            assert not serializer.is_valid(), f"Email '{email}' should be invalid"
            assert 'email' in serializer.errors

    def test_stock_symbol_normalization(self):
        """Test that stock symbols are normalized to uppercase"""
        from apps.stocks.serializers import StockCreateSerializer
        
        serializer = StockCreateSerializer(data={
            'symbol': 'lowercase',
            'name': 'Test Stock',
            'exchange': 'NASDAQ',
            'currency': 'USD'
        })
        
        assert serializer.is_valid()
        stock = serializer.save()
        assert stock.symbol == 'LOWERCASE'

    def test_price_threshold_must_be_positive(self):
        """Test that negative price thresholds are rejected"""
        from apps.notifications.serializers import PriceAlertCreateSerializer
        from tests.factories import StockFactory
        
        stock = StockFactory()
        
        serializer = PriceAlertCreateSerializer(data={
            'stock': str(stock.id),
            'threshold_type': 'above',
            'threshold_value': '-100.00',
            'notify_email': True
        })
        
        # Should reject negative threshold
        assert not serializer.is_valid()