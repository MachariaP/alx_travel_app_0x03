"""
Management command to test Celery email task
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from listings.models import Listing, Booking
from listings.tasks import send_booking_confirmation_email, test_celery_connection
from datetime import date, timedelta
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

class Command(BaseCommand):
    help = 'Test the Celery email task functionality'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Create test listing and booking if none exist'
        )
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Test Celery connection only'
        )
        parser.add_argument(
            '--booking-id',
            type=int,
            help='Specific booking ID to test'
        )

    def handle(self, *args, **options):
        
        if options['test_connection']:
            self.stdout.write(self.style.SUCCESS('Testing Celery connection...'))
            result = test_celery_connection.delay()
            self.stdout.write(self.style.SUCCESS(f'Task sent with ID: {result.id}'))
            self.stdout.write('Check Celery worker logs for task execution.')
            return
        
        booking_id = options['booking_id']
        
        if booking_id:
            try:
                booking = Booking.objects.get(id=booking_id)
                self.stdout.write(self.style.SUCCESS(f'Found booking #{booking_id}'))
            except Booking.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Booking #{booking_id} not found'))
                return
        else:
            # Try to find an existing booking
            booking = Booking.objects.first()
            
            if not booking and options['create_test_data']:
                self.stdout.write(self.style.WARNING('No bookings found. Creating test data...'))
                booking = self.create_test_booking()
            elif not booking:
                self.stdout.write(self.style.ERROR('No bookings found. Use --create-test-data to create one.'))
                return
        
        self.stdout.write(self.style.SUCCESS('Testing email task...'))
        self.stdout.write(f'Booking ID: {booking.id}')
        self.stdout.write(f'Guest: {booking.guest.username} ({booking.guest.email})')
        self.stdout.write(f'Listing: {booking.listing.title}')
        
        # Send the email task
        result = send_booking_confirmation_email.delay(booking.id)
        
        self.stdout.write(self.style.SUCCESS(f'Email task triggered successfully!'))
        self.stdout.write(f'Celery Task ID: {result.id}')
        self.stdout.write(f'Booking will be updated when email is sent.')

    def create_test_booking(self):
        """Create a test booking if none exist."""
        try:
            # Get or create test user
            user, created = User.objects.get_or_create(
                username='testuser',
                defaults={
                    'email': 'test@example.com',
                    'first_name': 'Test',
                    'last_name': 'User'
                }
            )
            if created:
                user.set_password('testpass123')
                user.save()
            
            # Get or create test listing
            listing, created = Listing.objects.get_or_create(
                title='Test Beach Villa',
                defaults={
                    'description': 'Beautiful beachfront villa with ocean view',
                    'price_per_night': 150.00,
                    'location': 'Mombasa, Kenya',
                    'max_guests': 4,
                    'bedrooms': 2,
                    'bathrooms': 2,
                    'host': user,
                    'is_available': True
                }
            )
            
            # Create test booking
            booking = Booking.objects.create(
                listing=listing,
                guest=user,
                check_in=date.today() + timedelta(days=7),
                check_out=date.today() + timedelta(days=14),
                total_price=1050.00,
                status='confirmed'
            )
            
            self.stdout.write(self.style.SUCCESS(f'Created test booking #{booking.id}'))
            return booking
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to create test data: {str(e)}'))
            return None
