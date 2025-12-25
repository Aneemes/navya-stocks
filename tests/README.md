# Test Suite Documentation

## Structure

```
tests/
├── conftest.py              # Shared fixtures
├── factories.py             # Factory classes for test data
├── utils/
│   └── helpers.py          # Test utilities
├── unit/                   # Unit tests
│   ├── accounts/
│   │   ├── test_models.py
│   │   ├── test_managers.py
│   │   └── test_serializers.py
│   ├── stocks/
│   │   ├── test_models.py
│   │   ├── test_managers.py
│   │   └── test_serializers.py
│   ├── pricing/
│   │   └── test_models.py
│   ├── watchlists/
│   │   └── test_models.py
│   └── notifications/
│       └── test_models.py
├── integration/            # Integration tests
│   ├── test_authentication.py
│   ├── test_watchlist_workflow.py
│   ├── test_stock_operations.py
│   ├── test_price_alerts.py
│   └── test_historical_prices.py
├── tasks/                  # Background task tests
│   ├── test_pricing_tasks.py
│   └── test_notification_tasks.py
└── contract/              # API contract tests
    ├── test_api_contracts.py
    └── test_error_handling.py
```

## Running Tests

### All Tests
```bash
pytest
```

### By Type
```bash
pytest tests/unit/              # Unit tests only
pytest tests/integration/       # Integration tests only
pytest tests/contract/          # Contract tests only
pytest tests/tasks/            # Task tests only
```

### By Marker
```bash
pytest -m unit                 # All unit tests
pytest -m integration          # All integration tests
pytest -m "not slow"          # Exclude slow tests
```

### With Coverage
```bash
pytest --cov=apps --cov-report=html
open htmlcov/index.html
```

### Parallel Execution
```bash
pytest -n auto                # Use all CPU cores
```

## Writing Tests

### Unit Tests
- Test individual components in isolation
- Mock external dependencies
- Fast execution (< 100ms per test)
- No database hits when possible

Example:
```python
def test_user_is_premium_returns_correct_value():
    user = User(account_tier=User.AccountTier.PREMIUM)
    assert user.is_premium() is True
```

### Integration Tests
- Test multiple components working together
- Use real database
- Test complete workflows
- Verify side effects

Example:
```python
def test_complete_watchlist_creation_flow(api_client, user, stock):
    api_client.force_authenticate(user=user)
    # Create watchlist
    # Add stocks
    # Verify results
```

### Contract Tests
- Verify API response structure
- Check required fields
- Validate data types
- Ensure consistency

Example:
```python
def test_stock_list_response_structure(api_client, user):
    response = api_client.get('/api/v1/stocks/')
    assert 'data' in response.data
    assert 'meta' in response.data
```

## Fixtures

### Common Fixtures (conftest.py)
- `api_client`: REST framework test client
- `standard_user`: Regular user
- `premium_user`: Premium tier user
- `admin_user`: Admin user
- `stock_aapl`: Apple stock
- `watchlist`: Empty watchlist
- `populated_watchlist`: Watchlist with stocks

### Using Fixtures
```python
def test_something(api_client, standard_user, stock_aapl):
    api_client.force_authenticate(user=standard_user)
    # Test logic here
```

## Factories

Use factories for creating test data:

```python
from tests.factories import UserFactory, StockFactory

def test_with_factories():
    user = UserFactory()
    stock = StockFactory(symbol='TEST')
```

## Best Practices

1. **One assertion concept per test**
   - Test one thing at a time
   - Use descriptive test names

2. **Arrange-Act-Assert pattern**
   ```python
   def test_example():
       # Arrange
       user = UserFactory()
       
       # Act
       result = user.is_premium()
       
       # Assert
       assert result is True
   ```

3. **Use fixtures for setup**
   - Keep tests DRY
   - Share common setup

4. **Mock external services**
   - Don't make real API calls
   - Use `@patch` decorator

5. **Test edge cases**
   - Empty inputs
   - Null values
   - Boundary conditions