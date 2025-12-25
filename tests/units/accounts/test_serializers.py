import pytest

from apps.accounts.serializers import UserRegistrationSerializer, UserSerializer

@pytest.mark.django_db
class TestUserRegistrationSerializer:
    
    def test_valid_registration_data(self):
        data = {
            'email': 'newuser@test.com',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'full_name': 'New User',
            'timezone': 'America/New_York'
        }
        serializer = UserRegistrationSerializer(data=data)
        assert serializer.is_valid()
        user = serializer.save()
        assert user.email == 'newuser@test.com'
        assert user.check_password('SecurePass123!')

    def test_passwords_must_match(self):
        data = {
            'email': 'test@test.com',
            'password': 'pass123',
            'password_confirm': 'different',
            'full_name': 'Test'
        }
        serializer = UserRegistrationSerializer(data=data)
        assert not serializer.is_valid()
        assert 'password' in serializer.errors

    def test_email_validation(self):
        data = {
            'email': 'invalid-email',
            'password': 'pass123',
            'password_confirm': 'pass123',
            'full_name': 'Test'
        }
        serializer = UserRegistrationSerializer(data=data)
        assert not serializer.is_valid()
        assert 'email' in serializer.errors

@pytest.mark.django_db
class TestUserSerializer:
    def test_serializes_user_correctly(self, standard_user):
        serializer = UserSerializer(standard_user)
        assert serializer.data['email'] == standard_user.email
        assert serializer.data['full_name'] == standard_user.full_name
        assert 'password' not in serializer.data

    def test_readonly_fields_not_writable(self, standard_user):
        data = {
            'id': 'fake-id',
            'created_at': '2020-01-01T00:00:00Z',
            'email': 'newemail@test.com'
        }
        serializer = UserSerializer(standard_user, data=data, partial=True)
        assert serializer.is_valid()
        user = serializer.save()
        
        assert user.id == standard_user.id
        assert user.email == 'newemail@test.com'