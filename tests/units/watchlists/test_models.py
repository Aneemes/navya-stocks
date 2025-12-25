import pytest
from django.db import IntegrityError
from apps.watchlists.models import Watchlist, WatchlistItem

@pytest.mark.django_db
class TestWatchlistModel:
    def test_create_watchlist(self, standard_user):
        watchlist = Watchlist.objects.create(
            user=standard_user,
            name='Tech Stocks'
        )
        assert watchlist.user == standard_user
        assert watchlist.name == 'Tech Stocks'
        assert watchlist.is_default is False

    def test_only_one_default_per_user(self, standard_user):
        first = Watchlist.objects.create(
            user=standard_user,
            name='First',
            is_default=True
        )
        second = Watchlist.objects.create(
            user=standard_user,
            name='Second',
            is_default=True
        )
        first.refresh_from_db()
        assert first.is_default is False
        assert second.is_default is True

    def test_user_name_must_be_unique(self, standard_user):
        Watchlist.objects.create(user=standard_user, name='Duplicated')
        
        with pytest.raises(IntegrityError):
            Watchlist.objects.create(user=standard_user, name='Duplicated')

    def test_for_user_manager(self, standard_user, premium_user):
        user1_watchlist = Watchlist.objects.create(user=standard_user, name='User1')
        user2_watchlist = Watchlist.objects.create(user=premium_user, name='User2')
        results = Watchlist.objects.for_user(standard_user) 
        assert user1_watchlist in results
        assert user2_watchlist not in results

@pytest.mark.django_db
class TestWatchlistItemModel:
    
    def test_create_watchlist_item(self, watchlist, stock_aapl):
        item = WatchlistItem.objects.create(
            watchlist=watchlist,
            stock=stock_aapl
        )
        assert item.watchlist == watchlist
        assert item.stock == stock_aapl

    def test_stock_unique_per_watchlist(self, watchlist, stock_aapl):
        WatchlistItem.objects.create(watchlist=watchlist, stock=stock_aapl)
        
        with pytest.raises(IntegrityError):
            WatchlistItem.objects.create(watchlist=watchlist, stock=stock_aapl)

    def test_alert_thresholds_stored_as_json(self, watchlist, stock_aapl):
        item = WatchlistItem.objects.create(
            watchlist=watchlist,
            stock=stock_aapl,
            alert_thresholds={'above': '200.00', 'below': '150.00'}
        )
        assert item.alert_thresholds['above'] == '200.00'
        assert item.alert_thresholds['below'] == '150.00'