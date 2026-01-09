from rest_framework import viewsets, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from .models import Listing, Booking, Review
from .serializers import ListingSerializer, BookingSerializer, ReviewSerializer
from .tasks import send_booking_confirmation_email
import logging
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

logger = logging.getLogger(__name__)

class ListingViewSet(viewsets.ModelViewSet):
    """
    A viewset that provides CRUD operations for Listings.
    """
    queryset = Listing.objects.all().order_by('-created_at')
    serializer_class = ListingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # Optional: Add custom swagger tags
    @swagger_auto_schema(tags=['Listings'])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Listings'])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Listings'])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Listings'])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Listings'])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Listings'])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class BookingViewSet(viewsets.ModelViewSet):
    """
    A viewset that provides CRUD operations for Bookings.
    Triggers email confirmation asynchronously upon creation.
    """
    queryset = Booking.objects.all().order_by('-created_at')
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Filter bookings to show only those belonging to the current user,
        unless user is staff.
        """
        user = self.request.user
        if user.is_staff:
            return Booking.objects.all()
        return Booking.objects.filter(guest=user)

    def perform_create(self, serializer):
        """
        Create a booking and trigger email confirmation asynchronously.
        """
        # Save booking with current user as guest
        booking = serializer.save(guest=self.request.user)
        
        # Trigger email confirmation asynchronously using Celery
        try:
            # Use delay() for asynchronous execution
            send_booking_confirmation_email.delay(booking.id)
            
            # Update booking status
            booking.confirmation_email_sent = True
            booking.save()
            
            logger.info(f'Email task triggered for booking {booking.id}')
            
        except Exception as e:
            logger.error(f'Failed to trigger email task for booking {booking.id}: {str(e)}')
            # Don't raise error - booking is saved, email can be retried

    def create(self, request, *args, **kwargs):
        """
        Create booking and return immediate response.
        Email is sent asynchronously.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Perform creation (includes email trigger)
        self.perform_create(serializer)
        
        # Return immediate success response
        return Response({
            'message': 'Booking created successfully! Confirmation email will be sent shortly.',
            'booking': serializer.data,
            'email_status': 'Email queued for delivery'
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def resend_confirmation(self, request, pk=None):
        """
        Resend confirmation email for a booking.
        """
        booking = self.get_object()
        
        # Check if user has permission to resend
        if not (request.user == booking.guest or request.user.is_staff):
            return Response(
                {'error': 'You do not have permission to resend this confirmation.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Trigger email resend
        send_booking_confirmation_email.delay(booking.id)
        
        return Response({
            'message': 'Confirmation email is being resent.',
            'booking_id': booking.id
        })

    @action(detail=False, methods=['get'])
    def my_bookings(self, request):
        """
        Get current user's bookings.
        """
        bookings = Booking.objects.filter(guest=request.user)
        serializer = self.get_serializer(bookings, many=True)
        return Response(serializer.data)


class ReviewViewSet(viewsets.ModelViewSet):
    """
    A viewset that provides CRUD operations for Reviews.
    """
    queryset = Review.objects.all().order_by('-created_at')
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
