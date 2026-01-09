from rest_framework import serializers
from django.utils import timezone
from .models import Listing, Booking, Review


class ListingSerializer(serializers.ModelSerializer):
    host = serializers.ReadOnlyField(source='host.username')
    host_id = serializers.ReadOnlyField(source='host.id')

    class Meta:
        model = Listing
        fields = [
            'id', 'title', 'description', 'price_per_night',
            'location', 'max_guests', 'bedrooms', 'bathrooms',
            'created_at', 'updated_at', 'host', 'host_id', 'is_available'
        ]
        read_only_fields = ['created_at', 'updated_at', 'host', 'host_id']


class BookingSerializer(serializers.ModelSerializer):
    guest = serializers.ReadOnlyField(source='guest.username')
    guest_id = serializers.ReadOnlyField(source='guest.id')
    listing_title = serializers.ReadOnlyField(source='listing.title')
    listing_location = serializers.ReadOnlyField(source='listing.location')
    nights = serializers.SerializerMethodField()
    email_status = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'listing', 'listing_title', 'listing_location',
            'guest', 'guest_id', 'check_in', 'check_out',
            'total_price', 'created_at', 'updated_at', 'status',
            'confirmation_email_sent', 'email_sent_at',
            'nights', 'email_status'
        ]
        read_only_fields = [
            'guest', 'guest_id', 'total_price', 'created_at',
            'updated_at', 'status', 'confirmation_email_sent',
            'email_sent_at', 'email_status'
        ]

    def get_nights(self, obj):
        """Calculate number of nights for the booking."""
        if obj.check_in and obj.check_out:
            return (obj.check_out - obj.check_in).days
        return 0

    def get_email_status(self, obj):
        """Get human-readable email status."""
        if obj.confirmation_email_sent:
            return f'Sent at {obj.email_sent_at}' if obj.email_sent_at else 'Sent'
        return 'Pending'

    def validate(self, data):
        """Validate booking data."""
        # Ensure check-out is after check-in
        if 'check_in' in data and 'check_out' in data:
            if data['check_in'] >= data['check_out']:
                raise serializers.ValidationError({
                    'check_out': 'Check-out date must be after check-in date.'
                })
            
            # Ensure booking is not in the past
            if data['check_in'] < timezone.now().date():
                raise serializers.ValidationError({
                    'check_in': 'Check-in date cannot be in the past.'
                })

        # Calculate total price if listing is provided
        if 'listing' in data and 'check_in' in data and 'check_out' in data:
            listing = data['listing']
            nights = (data['check_out'] - data['check_in']).days
            if nights > 0:
                data['total_price'] = listing.price_per_night * nights

        return data


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source='booking.guest.username')
    booking_listing = serializers.ReadOnlyField(source='booking.listing.title')

    class Meta:
        model = Review
        fields = [
            'id', 'booking', 'booking_listing', 'rating',
            'comment', 'created_at', 'author'
        ]
        read_only_fields = ['created_at', 'author']
