"""
Celery configuration for ALX Travel App
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alx_travel_app.settings')

# Create Celery app instance
app = Celery('alx_travel_app')

# Load configuration from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()

# Optional: Configure Celery Beat schedule
app.conf.beat_schedule = {
    # Send pending notifications every 10 minutes
    'send-pending-notifications': {
        'task': 'listings.tasks.send_pending_notifications',
        'schedule': 600.0,  # Every 10 minutes (600 seconds)
    },
    # Cleanup old pending bookings daily at 3 AM
    'cleanup-old-bookings': {
        'task': 'listings.tasks.cleanup_old_pending_bookings',
        'schedule': crontab(hour=3, minute=0),  # Daily at 3:00 AM
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """
    Debug task to test Celery is working
    """
    print(f'Request: {self.request!r}')
    return 'Debug task completed'
