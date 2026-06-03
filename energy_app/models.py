from django.db import models
from django.contrib.auth.models import User
import uuid

# ==================Actual models for the  Hardware App=================


class Device(models.Model):
    DEVICE_TYPES = [
        ('bulb', 'Bulb'),
        ('fan', 'Fan'),
        ('ac', 'Air Conditioner'),
        ('tv', 'Television'),
        ('socket', 'Socket'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    # identity
    name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES)

    # power model
    power_rating = models.FloatField()

    # command state (from dashboard)
    desired_state = models.BooleanField(default=False)

    # physical state (ESP32 reports this)
    actual_state = models.BooleanField(default=False)

    # hardware identity
    hardware_id = models.CharField(max_length=100, unique=True)

    # security (VERY IMPORTANT for ESP32)
    device_secret = models.CharField(max_length=128)

    # connectivity
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.hardware_id})"
    
    def save(self, *args, **kwargs):
        if not self.device_secret:
            self.device_secret = secrets.token_hex(32)
        super().save(*args, **kwargs)


class EnergyReading(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='readings')

    power_usage = models.FloatField()      # Watts
    energy_consumed = models.FloatField()  # Wh

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.device.name} - {self.power_usage}W"


class UserThreshold(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    daily_threshold = models.FloatField(default=10.0, help_text="kWh per day")
    weekly_threshold = models.FloatField(default=70.0, help_text="kWh per week")


class DeviceHardware(models.Model):
    hardware_id = models.CharField(max_length=100, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    last_seen = models.DateTimeField(null=True, blank=True)  
    is_online = models.BooleanField(default=False)
 
    is_offline =  models.BooleanField(default=False)

# models.py
# device_secret = models.CharField(max_length=128, unique=True, null=True, blank=True)

 