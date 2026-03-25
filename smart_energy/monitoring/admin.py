from django.contrib import admin
from .models import Device, EnergyReading, Alert

admin.site.register(Device)
admin.site.register(EnergyReading)
admin.site.register(Alert)