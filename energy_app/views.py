from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Sum

from datetime import timedelta

from .models import Device, EnergyReading, UserThreshold
from .serializers import DeviceSerializer, EnergyReadingSerializer

import json
import csv
import io

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet

import matplotlib.pyplot as plt


from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


# ================= AUTH =================
def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserThreshold.objects.get_or_create(user=user)
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'energy_app/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            login(request, user)
            return redirect('dashboard')
    return render(request, 'energy_app/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# ================= DASHBOARD =================
@login_required
def dashboard(request):
    devices = Device.objects.filter(user=request.user)

    today = timezone.now().date()
    readings = EnergyReading.objects.filter(
        device__user=request.user,
        timestamp__date=today
    )

    total_wh = readings.aggregate(total=Sum('energy_consumed'))['total'] or 0

    return render(request, 'energy_app/dashboard.html', {
        'devices': devices,
        'total_daily': round(total_wh / 1000, 2),
    })


@login_required
def devices_view(request):
    devices = Device.objects.filter(user=request.user)
    return render(request, 'energy_app/devices.html', {'devices': devices})


# ================= API =================


@login_required
@require_http_methods(["GET", "POST"])
def api_devices(request):
    if request.method == 'GET':
        devices = Device.objects.filter(user=request.user)
        serializer = DeviceSerializer(devices, many=True)
        return JsonResponse({'devices': serializer.data})

    data = json.loads(request.body)

    device = Device.objects.create(
        user=request.user,
        name=data['name'],
        device_type=data['device_type'],
        power_rating=data['power_rating'],
        desired_state=data.get('desired_state', False),
    )

    return JsonResponse({
        "id": str(device.id),
        "name": device.name,
        "desired_state": device.desired_state
    })

@login_required
@require_http_methods(["POST"])
def api_toggle_device(request, device_id):

    try:
        device = Device.objects.get(id=device_id, user=request.user)

        # 1. Toggle COMMAND (not actual hardware state)
        device.desired_state = not device.desired_state
        device.save()

        # 2. WebSocket broadcast to update dashboard in real-time
        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            "dashboard",
            {
                "type": "device_status",
                "data": {
                    "device_id": str(device.id),
                    "desired_state": device.desired_state,
                    "actual_state": device.actual_state
                }
            }
        )

        # 3. IMPORTANT: return correct field
        return JsonResponse({
            "device_id": str(device.id),
            "desired_state": device.desired_state,
            "actual_state": device.actual_state
        })

    except Device.DoesNotExist:
        return JsonResponse({"error": "Device not found"}, status=404)


# ================= API DATA =================


@login_required
def api_energy_data(request):

    readings = EnergyReading.objects.filter(
        device__user=request.user,
        device__actual_state=True
    ).order_by('-timestamp')[:20]

    serializer = EnergyReadingSerializer(readings, many=True)

    return JsonResponse({
        'readings': serializer.data
    })


@login_required
def api_total_usage(request):
    start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)

    readings = EnergyReading.objects.filter(
        device__user=request.user,
        timestamp__gte=start
    )

    total_wh = readings.aggregate(total=Sum('energy_consumed'))['total'] or 0

    insights = generate_insights(request.user)

    return JsonResponse({
        'total_kwh': round(total_wh / 1000, 3),
        'insights': insights
    })

    
# ================= Reports =================

@login_required
def export_report(request):
    """
    Export today's energy usage as CSV
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="energy_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Device', 'Power (W)', 'Energy (Wh)', 'Time'])

    today = timezone.now().date()

    readings = EnergyReading.objects.filter(
        device__user=request.user,
        timestamp__date=today
    ).select_related('device')

    for r in readings:
        writer.writerow([
            r.device.name,
            r.power_usage,
            r.energy_consumed,
            r.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        ])

    return response



@login_required
def export_pdf(request):
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    elements.append(Paragraph("Smart Energy Report", styles['Title']))
    elements.append(Spacer(1, 10))

    # Get today's data
    today = timezone.now().date()

    readings = EnergyReading.objects.filter(
        device__user=request.user,
        timestamp__date=today
    ).order_by('timestamp')

    total_wh = sum(r.energy_consumed for r in readings)
    total_kwh = total_wh / 1000

    elements.append(Paragraph(f"Total Energy: {round(total_kwh, 2)} kWh", styles['Normal']))
    elements.append(Spacer(1, 10))

    # Table
    data = [["Device", "Power (W)", "Energy (Wh)", "Time"]]

    for r in readings:
        data.append([
            r.device.name,
            r.power_usage,
            r.energy_consumed,
            r.timestamp.strftime('%H:%M:%S')
        ])

    table = Table(data)
    table.setStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.red),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ])

    elements.append(table)

    # 📊 Chart
    times = [r.timestamp.strftime('%H:%M') for r in readings]
    energy = [r.energy_consumed for r in readings]

    if times:
        plt.figure()
        plt.plot(times, energy)
        plt.xticks(rotation=45)

        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png')
        plt.close()

        from reportlab.platypus import Image
        img_buffer.seek(0)
        elements.append(Spacer(1, 20))
        elements.append(Image(img_buffer))

    doc.build(elements)

    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')


# ================= api_weekly_summary =================

@login_required
def api_weekly_summary(request):
    today = timezone.now()
    week_ago = today - timedelta(days=7)

    readings = EnergyReading.objects.filter(
        device__user=request.user,
        timestamp__gte=week_ago
    )

    total_wh = readings.aggregate(total=Sum('energy_consumed'))['total'] or 0

    return JsonResponse({
        'weekly_kwh': round(total_wh / 1000, 2)
    })


# ================= Generating Insights =================

def generate_insights(user):
    today = timezone.now().date()

    readings = EnergyReading.objects.filter(
        device__user=user,
        timestamp__date=today
    )

    total_wh = readings.aggregate(total=Sum('energy_consumed'))['total'] or 0
    total_kwh = total_wh / 1000

    devices_on = Device.objects.filter(user=user, actual_state=True).count()

    insights = []

    if devices_on == 0 and total_kwh > 0:
        insights.append("⚠️ Energy is being consumed while all devices are OFF.")

    if total_kwh > 10:
        insights.append("🚨 High energy usage detected today.")

    if total_kwh < 2:
        insights.append("✅ Great job! Your energy usage is efficient.")

    # Detect idle waste
    if total_kwh > 5 and devices_on < 2:
        insights.append("🤖 You may be wasting energy on idle devices (~18%).")

    return insights

# ================= Device Communication Layer =================
# ================ Hardware Registration Endpoint =================

@csrf_exempt
@require_http_methods(["POST"])
def register_hardware(request):

    data = json.loads(request.body)

    hardware_id = data.get("hardware_id")

    try:
        device = Device.objects.get(hardware_id=hardware_id)
        device.is_online = True
        device.last_seen = timezone.now()
        device.save()

        return JsonResponse({"success": True,
            "device_id": str(device.id)
        })

    except Device.DoesNotExist:

        return JsonResponse({
            "error": "Hardware not registered"
        }, status=404)


# ============== Energy Data Push Endpoint =================
# ============== Receives energy data from hardware and updates device status =================
# ========= ADD DEVICE COMMAND API ===========

@csrf_exempt
@require_http_methods(["POST"])
def device_push_energy(request):
    data = json.loads(request.body)
    hardware_id = data.get("hardware_id")

    try:
        device = Device.objects.get(hardware_id=hardware_id)

        # 1. Save reading
        reading = EnergyReading.objects.create(
            device=device,
            power_usage=data.get("power_usage"),
            energy_consumed=data.get("energy_consumed")
        )

        # 2. Update device heartbeat
        device.last_seen = timezone.now()
        device.is_online = True
        device.save()

        # 3. REAL-TIME BROADCAST (WebSocket)
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer

        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            "dashboard",
            {
                "type": "device_status",
                "data": {
                    "type": "device_status",
                    "device_id": str(device.id),
                    "power": reading.power_usage,
                    "energy": reading.energy_consumed,
                    "timestamp": str(reading.timestamp)
                }
            }
        )

        return JsonResponse({"success": True})

    except Device.DoesNotExist:
        return JsonResponse({"error": "Unknown hardware"}, status=404)


# ========== Device Command ==========

@csrf_exempt
@require_http_methods(["GET"])
def get_device_command(request, hardware_id):

    try:
        device = Device.objects.get(hardware_id=hardware_id)

        # update heartbeat
        device.last_seen = timezone.now()
        device.is_online = True
        device.save()

        return JsonResponse({"desired_state": device.desired_state})

    except Device.DoesNotExist:
        return JsonResponse({"error": "Unknown device"}, status=404)
