import pytest
from django.utils import timezone
from django.db import IntegrityError

from apps.accounts.models import User

@pytest.mark.django_db
class TestUserModel:
    
    def test_create_standard_user(self):
        user = User.objects.create_user(
            email='john@example.com',
            password='securepass123',
            full_name='John Doe'
        )
        
        assert user.email == 'john@example.com'
        assert user.full_name == 'John Doe'
        assert user.account_tier == User.AccountTier.STANDARD
        assert user.is_active is True
        assert user.check_password('securepass123')
        assert not user.is_staff
        assert not user.is_superuser

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email='admin@example.com',
            password='adminpass123',
            full_name='Admin User'
        )
        
        assert admin.is_staff is True
        assert admin.is_superuser is True
        assert admin.account_tier == User.AccountTier.ADMIN

    def test_email_must_be_unique(self):
        User.objects.create_user(
            email='duplicate@test.com',
            password='pass123',
            full_name='First User'
        )
        
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                email='duplicate@test.com',
                password='pass456',
                full_name='Second User'
            )

    def test_soft_delete_marks_user_inactive(self, standard_user):
        assert standard_user.is_active is True
        assert standard_user.deleted_at is None
        
        standard_user.soft_delete()
        
        assert standard_user.is_active is False
        assert standard_user.deleted_at is not None
        assert isinstance(standard_user.deleted_at, timezone.datetime)

    def test_is_premium_returns_correct_value(self):
        standard = User.objects.create_user(
            email='std@test.com',
            password='pass',
            full_name='Standard',
            account_tier=User.AccountTier.STANDARD
        )
        premium = User.objects.create_user(
            email='prem@test.com',
            password='pass',
            full_name='Premium',
            account_tier=User.AccountTier.PREMIUM
        )
        admin = User.objects.create_superuser(
            email='adm@test.com',
            password='pass',
            full_name='Admin'
        )
        
        assert standard.is_premium() is False
        assert premium.is_premium() is True
        assert admin.is_premium() is True

    def test_active_manager_excludes_deleted_users(self):
        active_user = User.objects.create_user(
            email='active@test.com',
            password='pass',
            full_name='Active'
        )
        deleted_user = User.objects.create_user(
            email='deleted@test.com',
            password='pass',
            full_name='Deleted'
        )
        deleted_user.soft_delete()
        
        active_users = User.objects.active()
        
        assert active_user in active_users
        assert deleted_user not in active_users