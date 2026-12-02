from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('PATIENT', 'Patient'),
        ('PHARMACY', 'Pharmacy Owner / Superintendent'),
        ('ADMIN', 'Platform Admin'),
    )
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='PATIENT', db_index=True)
    phone_number = models.CharField(max_length=15, unique=True)
    display_name = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        label = self.display_name or self.username
        return f"{label} ({self.role})"
