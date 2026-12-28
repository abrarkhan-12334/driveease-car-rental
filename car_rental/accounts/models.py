from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


phone_validator = RegexValidator(
    regex=r"^[0-9+\-\s()]{7,20}$",
    message="Enter a valid phone number (7 to 20 digits).",
)


class User(AbstractUser):
    """Custom User model supporting role-based access (Admin & Customer)."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        CUSTOMER = "CUSTOMER", "Customer"

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    role = models.CharField(
        max_length=15,
        choices=Role.choices,
        default=Role.CUSTOMER,
        db_index=True,
    )

    class Meta:
        db_table = "users"
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_admin_user(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser or self.is_staff

    @property
    def is_customer_user(self) -> bool:
        return not self.is_admin_user

    def save(self, *args, **kwargs):
        # Superusers automatically get the Admin role
        if self.is_superuser:
            self.role = self.Role.ADMIN
            self.is_staff = True
        super().save(*args, **kwargs)


class CustomerProfile(models.Model):
    """Extended profile details for registered users."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, default="Pakistan")
    date_of_birth = models.DateField(null=True, blank=True)
    driver_license_number = models.CharField(max_length=60, blank=True)
    driver_license_expiry = models.DateField(null=True, blank=True)
    id_document_number = models.CharField(max_length=60, blank=True, help_text="CNIC / Passport number")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customer_profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"
