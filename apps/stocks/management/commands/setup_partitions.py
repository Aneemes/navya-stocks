from datetime import datetime, timedelta
from django.db import connection
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Create monthly partitions for stock_prices table'

    def add_arguments(self, parser):
        parser.add_argument(
            '--months',
            type=int,
            default=12,
            help='Number of months to create partitions for (future and past)'
        )

    def handle(self, *args, **options):
        months = options['months']
        current_date = datetime.now()
        
        with connection.cursor() as cursor:
            for i in range(-months, months + 1):
                date = current_date + timedelta(days=30 * i)
                partition_name = f"stock_prices_{date.strftime('%Y_%m')}"
                start_date = date.replace(day=1)
                
                if date.month == 12:
                    end_date = date.replace(year=date.year + 1, month=1, day=1)
                else:
                    end_date = date.replace(month=date.month + 1, day=1)
                
                # Create partition
                try:
                    cursor.execute(f"""
                        CREATE TABLE IF NOT EXISTS {partition_name}
                        PARTITION OF stock_prices
                        FOR VALUES FROM ('{start_date}') TO ('{end_date}')
                    """)
                    
                    # Create index
                    cursor.execute(f"""
                        CREATE INDEX IF NOT EXISTS {partition_name}_stock_time_idx
                        ON {partition_name} (stock_id, timestamp DESC)
                    """)
                    
                    self.stdout.write(
                        self.style.SUCCESS(f'Created partition {partition_name}')
                    )
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f'Partition {partition_name} may already exist: {e}')
                    )