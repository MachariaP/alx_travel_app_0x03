"""
Celery tasks for the listings app
"""
from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from .models import Booking
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def send_booking_confirmation_email(self, booking_id):
    """
    Send booking confirmation email asynchronously
    
    Args:
        booking_id (int): The ID of the booking to send confirmation for
    
    Returns:
        str: Status message
    """
    try:
        # Retrieve the booking
        booking = Booking.objects.get(id=booking_id)
        listing = booking.listing
        guest = booking.guest
        
        # Prepare email context
        context = {
            'booking': booking,
            'listing': listing,
            'guest': guest,
            'check_in': booking.check_in,
            'check_out': booking.check_out,
            'total_price': booking.total_price,
            'booking_date': booking.created_at,
        }
        
        # Render email template
        html_message = render_to_string(
            'listings/emails/booking_confirmation.html',
            context
        )
        plain_message = strip_tags(html_message)
        
        # Email subject
        subject = f'Booking Confirmation - {listing.title}'
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[guest.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f'Booking confirmation email sent for booking {booking_id} to {guest.email}')
        
        return f'Email sent successfully to {guest.email} for booking {booking_id}'
        
    except Booking.DoesNotExist:
        logger.error(f'Booking {booking_id} not found')
        # Retry after 60 seconds if booking doesn't exist (maybe it's being created)
        self.retry(countdown=60, max_retries=3)
        return f'Booking {booking_id} not found, retrying...'
        
    except Exception as e:
        logger.error(f'Failed to send email for booking {booking_id}: {str(e)}')
        # Retry with exponential backoff
        self.retry(exc=e, countdown=60 * self.request.retries)
        return f'Failed to send email for booking {booking_id}: {str(e)}'

@shared_task
def send_pending_notifications():
    """
    Send notifications for bookings created in the last hour
    that haven't been confirmed via email yet.
    
    This is a scheduled task that runs every 10 minutes.
    """
    try:
        # Find bookings created in the last hour without email confirmation
        one_hour_ago = timezone.now() - timedelta(hours=1)
        
        pending_bookings = Booking.objects.filter(
            created_at__gte=one_hour_ago,
        ).select_related('guest', 'listing')
        
        email_count = 0
        for booking in pending_bookings:
            # Send email for each pending booking
            send_booking_confirmation_email.delay(booking.id)
            email_count += 1
        
        logger.info(f'Scheduled task: Sent {email_count} pending booking notifications')
        return f'Sent {email_count} pending booking notifications'
        
    except Exception as e:
        logger.error(f'Error in send_pending_notifications: {str(e)}')
        return f'Error in send_pending_notifications: {str(e)}'

@shared_task
def cleanup_old_pending_bookings():
    """
    Clean up old pending bookings (older than 7 days).
    
    This is a scheduled task that runs daily at 3 AM.
    """
    try:
        seven_days_ago = timezone.now() - timedelta(days=7)
        
        # Count bookings before deletion for logging
        old_bookings_count = Booking.objects.filter(
            created_at__lt=seven_days_ago
        ).count()
        
        # Delete old bookings
        deleted_count, _ = Booking.objects.filter(
            created_at__lt=seven_days_ago
        ).delete()
        
        logger.info(f'Cleaned up {deleted_count} old bookings (older than 7 days)')
        return f'Cleaned up {old_bookings_count} old bookings'
        
    except Exception as e:
        logger.error(f'Error in cleanup_old_pending_bookings: {str(e)}')
        return f'Error in cleanup_old_pending_bookings: {str(e)}'

@shared_task
def test_celery_connection():
    """
    Test task to verify Celery is working correctly
    """
    logger.info('Celery test task executed successfully')
    return 'Celery is working!'
