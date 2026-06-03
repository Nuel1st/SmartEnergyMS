from django.contrib import admin
from .models import Device, EnergyReading, UserThreshold, DeviceHardware


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'device_type',
        'desired_state',
        'actual_state',
        'is_online'
    )

    list_filter = (
        'device_type',
        'desired_state',
        'actual_state',
        'is_online'
    )

    search_fields = (
        'name',
        'hardware_id',
        'user__username'
    )


@admin.register(EnergyReading)
class EnergyReadingAdmin(admin.ModelAdmin):
    list_display = (
        'device',
        'power_usage',
        'energy_consumed',
        'timestamp'
    )

    list_filter = ('timestamp',)


@admin.register(UserThreshold)
class UserThresholdAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'daily_threshold',
        'weekly_threshold'
    )


@admin.register(DeviceHardware)
class DeviceHardwareAdmin(admin.ModelAdmin):
    list_display = (
        'hardware_id',
        'ip_address',
        'is_online',
        'is_offline',
        'last_seen'
    )