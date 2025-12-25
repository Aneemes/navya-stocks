# Stock Market Watchlist & Analytics Platform

This backend system is designed to handle high-volume concurrent requests from multiple users tracking stocks in real-time, with asynchronous processing to ensure responsiveness even under heavy load. The multi-tier approach prioritizes user experience by separating fast operations (watchlist CRUD) from slow operations (price updates, alert evaluation).

## Features

#### Multi-Tier User Management
- **JWT-based authentication with token rotation** - Prevents session hijacking and limits token exposure window. Refresh tokens can be revoked server-side. Note: could have some issue if used on browser, could add the tokens to http only cookies which is more secure.
- **Role-based access control (Admin, Premium, Standard)** - Implements least privilege principle. Different user tiers have different quotas and capabilities to manage resource costs and prevent abuse.
- **API key authentication for service-to-service** -Allows background jobs, third-party integrations, and microservices to authenticate without storing user credentials.
- **Soft deletion and user profile management** - Maintains data integrity and audit trails while allowing users to retain historical data.

### Advanced Features

#### Asynchronous Processing
- **Celery-based background jobs** - Prevents slow operations from blocking API requests. Users get immediate response while work happens in background.
- **Priority queue system** - Critical alerts (price updates triggering alerts) are processed within seconds. Non-critical work like analytics can wait minutes without user impact.
  ```
  Priority Queue: Price alerts (1-5 sec latency, SLA critical)
  Standard Queue: Price ingestion (30 sec latency)
  Low Priority: Reports/analytics (5+ min acceptable)
  ```
- **Periodic price ingestion** - Decouples external API calls from user requests. External APIs are rate-limited; using workers prevents cascading failures.
- **Rate-limited external API calls** - Protects against API rate limits and cost overruns. Implements exponential backoff to respect provider limits.

#### Multi-Layer Caching Strategy
**Why this architecture?** Different layers serve different purposes: L1 eliminates database queries for hot data, L2 shares cache across servers, L3 lets PostgreSQL's query cache handle optimization.

```
L1: Django QuerySet Cache (per-request) - Prevents duplicate queries in same request
L2: Redis Cache (shared, 5-15 min TTL) - Shared across all app servers
L3: Database Query Cache (PostgreSQL) - Handles query optimization
```

**Cache Keys Pattern** - Hierarchical keys allow partial invalidation without flushing entire cache.
```python
stock:latest:{symbol}                      # Invalidated on price update
stock:historical:{symbol}:{date_range}     # Invalidated on new historical data
watchlist:{user_id}:{watchlist_id}         # Invalidated on watchlist modifications
user:permissions:{user_id}                 # Invalidated on role changes
```

**Cache Invalidation Strategy** - Trade-off between consistency and performance. We accept 5-15 minute eventual consistency for frequently accessed data to reduce database load by 70-80%.

#### Performance Optimization
- **Cursor-based pagination** - Avoids the "offset problem" (slow for large page numbers). Cursor pagination is O(1) regardless of position.
- **Query optimization (select_related, prefetch_related)** - Reduces N+1 queries. Fetching a user with 10 watchlists uses 1 query (prefetch_related) instead of 11.
- **Database indexing strategy** - Makes WHERE/ORDER BY/JOIN operations O(log n) instead of O(n). Reduces query time from 500ms to 5ms for large tables.
- **Connection pooling** - Reusing connections reduces PostgreSQL connection overhead. Each new connection takes 50-100ms; pooling prevents this.

#### Task Queue Architecture
**Why not just do everything synchronously?**
- Synchronous: User waits for all operations. 100ms DB query + 200ms external API + 50ms email = 350ms latency per request.
- Asynchronous: User gets response immediately, work happens in background. User sees response in 10ms, work completes in parallel.

```
Task Patterns:
- Idempotent price updates: Duplicate protection via (timestamp, stock_id) unique constraint
- Exponential backoff: Prevents hammering failing APIs
- Dead letter queue: Failed tasks are retried with increasing delays, finally archived
```

### Design Assumptions

These assumptions drive architecture decisions:
- **Price data updates every 1-5 minutes** - Determines cache TTL (set to 5 min) and alert evaluation frequency
- **Users typically track 5-50 stocks** - Justifies pagination and in-memory filters
- **80% reads, 20% writes** - Optimizes for read performance; caching, indexes, replicas are justified
- **Alert evaluation within 30 seconds is acceptable** - No real-time guarantee needed; batch processing acceptable
- **Price history retention: 5 years** - Older data compressed; access patterns suggest diminishing utility beyond 2 years

## Architecture

![ High Level Architecture ](docs/high_lvl_architecture.png)

### Key Architectural Decisions & Rationale

#### 1. **Separation of Concerns: Domain-Driven Microservices**
```
accounts/   - Identity & auth (evolve independently)
stocks/     - Master data (can become separate service)
pricing/    - Time-series data (scales independently)
watchlists/ - User customization (high write volume)
notifications/ - Async messaging (can queue/batch)
```

#### 2. **Asynchronous Processing for Heavy Lifting**
- Price updates: External API (100ms) → Cache → Users get instant response
- Alert evaluation: Every minute, all alerts evaluated in background, users notified async
- Email notifications: Batched and sent in background

 Keeps request-response cycle < 50ms. Users never wait for external systems.

#### 3. **Multi-Layer Caching with Intelligent Invalidation**
Event-driven invalidation:
```python
# When stock price updates:
- Invalidate: stock:latest:{symbol}
- Invalidate: stock:historical:{symbol}:* (all date ranges)
- Keep valid: watchlist:{user_id}:{watchlist_id} (not affected by price)

# When watchlist changes:
- Invalidate: watchlist:{user_id}:{watchlist_id}
- Keep valid: stock prices (not affected by watchlist)
```
 Partial invalidation keeps cache hit rate > 90% while ensuring consistency.

#### 4. **Stateless API Design**
No server-side sessions. Auth via JWT tokens. Allows any server to handle any request.
 Enables horizontal scaling. If one server goes down, load balancer routes to another. No session loss.

#### 5. **Event-Driven Cross-App Communication**
Django signals instead of direct imports:
```python
# In pricing/models.py
post_save.connect(invalidate_cache, sender=StockPrice)
post_save.connect(evaluate_alerts, sender=StockPrice)

# Instead of: from notifications.tasks import evaluate_alerts
```
 Loose coupling. Notifications app can be rewritten/replaced without touching pricing.

## Tech Stack & Why These Choices

- **Django 5.2 + DRF** - Most mature framework for business logic + REST APIs. Ecosystem is massive.
- **PostgreSQL 15** - ACID compliance, complex queries, JSON support. Trade-off: not schemaless like MongoDB, but data integrity is worth it.
- **Redis 7** - Fast cache (sub-millisecond), task queue, real-time operations. Alternative would be RabbitMQ, but Redis is simpler for small-medium teams.
- **Celery** - Handles asynchronous task processing. Could use AWS SQS, but self-hosted Celery is cheaper for on-premise.
- **drf-spectacular** - Auto-generates OpenAPI 3.0 schema. Prevents API docs from going stale.
- **Docker** - Environment parity across dev/test/prod. No "works on my machine" issues.

## Quick Start

### Prerequisites

- Docker & Docker Compose (recommended) or Python 3.11+, PostgreSQL 15+, Redis 7+
- Git

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourorg/stock-platform.git
cd stock-platform
```

2. **Create environment file**
```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Start services with Docker Compose**
```bash
docker-compose up -d
```

This starts:
- Django app (port 8000)
- PostgreSQL database
- Redis cache
- Celery worker (processes background jobs)
- Celery beat (schedules periodic tasks)

4. **Run migrations**
```bash
docker-compose exec web python manage.py migrate
```

5. **Create superuser**
```bash
docker-compose exec web python manage.py createsuperuser
```

6. **Access the application**
- **API Docs**: http://localhost:8000/api/docs/ (interactive Swagger UI)
- **REST API**: http://localhost:8000/api/v1/

## Testing

### Run All Tests
```bash
pytest 
```

## Performance & Scalability

### Horizontal Scaling Strategy

**Stateless API Servers**: Add load balancer + multiple app instances
- Current: 1 server × 100 req/sec = 100 total RPS
- Scaled: 10 servers × 100 req/sec = 1000 total RPS
- Each server is identical, any can handle any request

**Independent Celery Workers**: Separate worker nodes for background jobs
- Prevents worker backlog from impacting user-facing API
- Different worker types can be scaled independently:
  - Price workers (CPU-heavy) can have more workers
  - Email workers (I/O-heavy) can use fewer workers

**Database Read Replicas**: For analytics queries
- All writes go to primary
- Heavy analytics/historical queries go to read replicas
- Prevents analytics from locking the database

### Vertical Optimizations

#### Query Result Streaming
Large exports don't load entire dataset into memory:
```python
def export_prices(stock_id, format='csv'):
    # Streams results instead of loading all into memory
    queryset = StockPrice.objects.filter(stock_id=stock_id).values()
    for row in queryset.iterator(chunk_size=1000):
        yield format_row(row)
```

#### Batch Operations
```python
# Instead of: for stock in stocks: watchlist.items.add(stock)
# Do: WatchlistItem.objects.bulk_create([...])
# This: 1 query instead of 50, atomically
```

### Database Optimization

#### 1. Indexes
```sql
CREATE INDEX idx_stock_price_lookup 
  ON stock_prices(stock_id, timestamp DESC);
  -- Speeds up "latest price for stock" queries from O(n) to O(log n)

CREATE INDEX idx_watchlist_user 
  ON watchlists(user_id, is_default);
  -- User's default watchlist lookup is instant

CREATE INDEX idx_alert_evaluation 
  ON price_alerts(stock_id, is_active, status);
  -- Background job evaluating "which stocks need alert eval" is O(log n)
```

#### 2. Partitioning
```sql
CREATE TABLE stock_prices_2024_01 PARTITION OF stock_prices
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```
 Newer partitions have better cache locality (higher hit rate). Older partitions can be compressed or archived to cold storage. Queries filtering on date automatically use correct partition (partition pruning).

#### 3. Connection Pooling
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'CONN_MAX_AGE': 600,  # Reuse connections for 10 minutes
        # In production: Use PgBouncer for 1000+ connections
    }
}
```
 Creating new DB connection takes 50-100ms. Pooling amortizes this cost.

## Security

### Authentication & Authorization

#### Multi-Layer Security
1. **JWT Tokens** - Short-lived (15 min access, 7 day refresh)
   - If stolen, exposure window is limited
   - Refresh tokens can be revoked server-side
   - Stateless auth enables horizontal scaling

2. **API Keys** - HMAC-signed for service-to-service
   - Allows background jobs and integrations to authenticate without user passwords
   - Can be rotated without affecting user sessions

3. **Rate Limiting** - Per user tier via Redis sliding window
   - Prevents abuse, DDoS mitigation, controls cost

#### Authorization Model (Hierarchy)
```
Admin > Premium > Standard

Admin:
  - Unlimited API calls
  - Manage stocks
  - View all users

Premium ($9.99/mo):
  - 100 API calls/minute
  - 10 watchlists
  - 1 year price history
  - Email support

Standard (Free):
  - 10 API calls/minute
  - 1 watchlist
  - 30 days price history
  - Community support
```
 Tiering monetizes the service while keeping basic functionality free. Usage limits incentivize upgrades.

### Rate Limiting Implementation

Enforced via Redis-backed middleware:
```python
# User makes 11 requests in 60 seconds, tier limit is 10/min
# 11th request: HTTP 429 Too Many Requests
# Redis tracks: user_id → request_count, expires in 60 sec
```

**Why this approach?**
- Redis: Sub-millisecond lookups
- Sliding window: Fairer than bucket-based (allows 10 requests at 0:59 and 10 more at 1:01)
- Distributed: Works across multiple servers

### Data Protection

- Passwords: Hashed with PBKDF2
- API Keys: HMAC-signed + encrypted at rest
- HTTPS only in production
- CORS configured to specific origins
- CSRF protection on state-changing operations

## Monitoring & Observability

### Health Checks

```http
GET /health/live/    # Liveness probe (am I running?)
GET /health/ready/   # Readiness probe (can I handle traffic?)
```

 Kubernetes/container orchestrators use these to:
- Restart hung services automatically
- Drain traffic from degraded instances
- Perform rolling updates safely

### Structured Logging

All events logged as JSON with correlation IDs:
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "uuid",
  "action": "price_updated",
  "stock_symbol": "AAPL",
  "price": "150.00",
  "duration_ms": 145
}
```

- Correlation IDs trace requests across multiple services
- JSON format enables log aggregation tools (ELK, Datadog)
- Metrics (duration_ms) enable performance monitoring
