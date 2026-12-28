"""Seed realistic sample data for the Car Rental Management System."""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import CustomerProfile, User
from bookings.models import Booking
from cars.models import Car, CarBrand, Review
from payments.models import Payment
from rentals.models import Rental


class Command(BaseCommand):
    help = "Populate database with sample brands, cars, users, bookings, payments, rentals, and reviews."

    def handle(self, *args, **options):
        self.stdout.write("Seeding DriveEase Car Rental data...")

        # 1. Users
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@driveease.local",
                "first_name": "System",
                "last_name": "Admin",
                "phone": "+1 555 010 0001",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("Admin@123")
            admin.save()

        customer1, c1_new = User.objects.get_or_create(
            username="ali",
            defaults={
                "email": "ali.khan@example.com",
                "first_name": "Ali",
                "last_name": "Khan",
                "phone": "+1 555 200 1001",
                "role": User.Role.CUSTOMER,
            },
        )
        if c1_new:
            customer1.set_password("Customer@123")
            customer1.save()
            CustomerProfile.objects.filter(user=customer1).update(
                city="Islamabad", address="House 14, Sector F-10", driver_license_number="DL-ISL-90812"
            )

        customer2, c2_new = User.objects.get_or_create(
            username="sara",
            defaults={
                "email": "sara.ahmed@example.com",
                "first_name": "Sara",
                "last_name": "Ahmed",
                "phone": "+1 555 200 1002",
                "role": User.Role.CUSTOMER,
            },
        )
        if c2_new:
            customer2.set_password("Customer@123")
            customer2.save()
            CustomerProfile.objects.filter(user=customer2).update(
                city="Lahore", address="Flat 4B, DHA Phase 5", driver_license_number="DL-LHR-44521"
            )

        # 2. Brands
        brand_defs = [
            ("Toyota", "Japan", "Reliable sedans and SUVs"),
            ("Honda", "Japan", "Comfortable and fuel-efficient vehicles"),
            ("BMW", "Germany", "Luxury performance sedans"),
            ("Tesla", "USA", "Modern all-electric vehicles"),
            ("Hyundai", "South Korea", "Stylish crossovers and compacts"),
            ("Mercedes-Benz", "Germany", "Executive comfort and engineering"),
        ]
        brands = {}
        for name, country, desc in brand_defs:
            brands[name], _ = CarBrand.objects.get_or_create(
                name=name, defaults={"country": country, "description": desc}
            )

        # 3. Cars
        car_defs = [
            ("Toyota", "Corolla Altis", "CR-2024-01", 2024, "White", Car.FuelType.PETROL, Car.Transmission.AUTOMATIC, 5, 12400, Decimal("55.00"), Car.Status.AVAILABLE, True, "Bluetooth, Rear Camera, Cruise Control, Apple CarPlay"),
            ("Honda", "Civic RS", "CR-2024-02", 2024, "Crystal Black", Car.FuelType.PETROL, Car.Transmission.AUTOMATIC, 5, 9800, Decimal("68.00"), Car.Status.AVAILABLE, True, "Turbo Engine, Sunroof, Lane Assist, Leather Seats"),
            ("Tesla", "Model 3 Long Range", "CR-2025-03", 2025, "Pearl White", Car.FuelType.ELECTRIC, Car.Transmission.AUTOMATIC, 5, 5200, Decimal("95.00"), Car.Status.AVAILABLE, True, "Autopilot, Fast Charging, Glass Roof, Premium Audio"),
            ("BMW", "5 Series 530i", "CR-2023-04", 2023, "Mineral Grey", Car.FuelType.HYBRID, Car.Transmission.AUTOMATIC, 5, 18900, Decimal("135.00"), Car.Status.RENTED, True, "Executive Interior, GPS, Heated Seats, 360 Camera"),
            ("Hyundai", "Tucson Hybrid", "CR-2024-05", 2024, "Deep Blue", Car.FuelType.HYBRID, Car.Transmission.AUTOMATIC, 5, 14300, Decimal("78.00"), Car.Status.AVAILABLE, True, "Panoramic Sunroof, AWD, Smart Trunk, Wireless Charging"),
            ("Toyota", "Fortuner Sigma", "CR-2023-06", 2023, "Silver", Car.FuelType.DIESEL, Car.Transmission.AUTOMATIC, 7, 26500, Decimal("110.00"), Car.Status.AVAILABLE, True, "4WD, 7-Seater, Dual AC, Off-Road Ready"),
            ("Mercedes-Benz", "C-Class C200", "CR-2024-07", 2024, "Obsidian Black", Car.FuelType.PETROL, Car.Transmission.AUTOMATIC, 5, 8100, Decimal("145.00"), Car.Status.AVAILABLE, False, "Ambient Lighting, MBUX Display, Memory Seats"),
            ("Honda", "BR-V i-VTEC", "CR-2022-08", 2022, "Modern Steel", Car.FuelType.PETROL, Car.Transmission.MANUAL, 7, 34200, Decimal("52.00"), Car.Status.MAINTENANCE, False, "7-Seater Family SUV, Rear AC Vents, Eco Mode"),
        ]
        cars = {}
        for brand_name, model, plate, year, color, fuel, trans, seats, mileage, price, status, featured, feats in car_defs:
            car, _ = Car.objects.get_or_create(
                registration_number=plate,
                defaults={
                    "brand": brands[brand_name],
                    "model_name": model,
                    "year": year,
                    "color": color,
                    "fuel_type": fuel,
                    "transmission": trans,
                    "seating_capacity": seats,
                    "mileage": mileage,
                    "daily_price": price,
                    "status": status,
                    "is_featured": featured,
                    "features": feats,
                    "description": f"Clean, regularly serviced {year} {brand_name} {model} available for daily, weekly, and corporate rentals.",
                },
            )
            cars[plate] = car

        # 4. Sample Bookings, Payments, Rental
        today = timezone.localdate()
        if not Booking.objects.exists():
            # Completed booking with paid receipt
            b1 = Booking(
                user=customer1,
                car=cars["CR-2024-01"],
                pickup_date=today - timedelta(days=20),
                return_date=today - timedelta(days=15),
                pickup_location="Airport Branch",
                return_location="Main City Branch",
                status=Booking.Status.COMPLETED,
                notes="Smooth business trip",
            )
            b1.recalculate_totals()
            b1.save()
            Payment.objects.create(
                booking=b1,
                amount=b1.total_amount,
                payment_method=Payment.Method.CARD,
                status=Payment.Status.PAID,
                card_last4="4242",
                paid_at=timezone.now() - timedelta(days=20),
                notes="Simulated seed payment",
            )
            Rental.objects.create(
                booking=b1,
                car=b1.car,
                checked_out_at=timezone.now() - timedelta(days=20),
                expected_return_date=b1.return_date,
                actual_return_date=b1.return_date,
                mileage_start=11800,
                mileage_end=12400,
                status=Rental.Status.RETURNED,
            )

            # Active rental
            b2 = Booking(
                user=customer2,
                car=cars["CR-2023-04"],
                pickup_date=today - timedelta(days=2),
                return_date=today + timedelta(days=3),
                pickup_location="Main City Branch",
                return_location="Main City Branch",
                status=Booking.Status.ACTIVE,
            )
            b2.recalculate_totals()
            b2.save()
            Payment.objects.create(
                booking=b2,
                amount=b2.total_amount,
                payment_method=Payment.Method.BANK_TRANSFER,
                status=Payment.Status.PAID,
                paid_at=timezone.now() - timedelta(days=2),
                notes="Simulated seed payment",
            )
            Rental.objects.create(
                booking=b2,
                car=b2.car,
                checked_out_at=timezone.now() - timedelta(days=2),
                expected_return_date=b2.return_date,
                mileage_start=18900,
                status=Rental.Status.ACTIVE,
            )

            # Pending booking
            b3 = Booking(
                user=customer1,
                car=cars["CR-2025-03"],
                pickup_date=today + timedelta(days=4),
                return_date=today + timedelta(days=7),
                pickup_location="Downtown Station",
                return_location="Downtown Station",
                status=Booking.Status.PENDING,
                notes="Requesting full charge on pickup",
            )
            b3.recalculate_totals()
            b3.save()

        # 5. Reviews
        Review.objects.get_or_create(
            car=cars["CR-2024-01"],
            user=customer1,
            defaults={"rating": 5, "comment": "Super clean Corolla, smooth drive, and quick pickup experience!"},
        )
        Review.objects.get_or_create(
            car=cars["CR-2023-04"],
            user=customer2,
            defaults={"rating": 5, "comment": "Luxury comfort and spotless interior. Highly recommended!"},
        )

        self.stdout.write(self.style.SUCCESS("Seed data created successfully!"))
        self.stdout.write("  Admin Login:    admin / Admin@123")
        self.stdout.write("  Customer Login: ali / Customer@123  or  sara / Customer@123")
