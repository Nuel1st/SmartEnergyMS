from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import EnergyReading, Device, Alert
from .serializers import EnergyReadingSerializer



def dashboard_page(request):
    return render(request, 'monitoring/dashboard.html')

@api_view(['POST'])
def receive_energy_data(request):
    serializer = EnergyReadingSerializer(data=request.data)
    
    if serializer.is_valid():
        reading = serializer.save()

        if reading.power > 1000:
            Alert.objects.create(device=reading.device, message = "High enegry consumption detected")
        return Response({"message": "Data saved successfully"})
    return Response(serializer.errors)

@api_view(['GET'])
def energy_dashboard(request):
    readings = EnergyReading.objects.all().order_by('-timestamp')
    serilizer = EnergyReadingSerializer(readings, many=True)
    return Response(serilizer.data)


@api_view(['POST'])
def current(request):
    reading = EnergyReading.objects.all().order_by('-timestamp')
    serlizer = EnergyReadingSerializer(reading, many=True)
    return Response(serlizer.data)


@api_view(['POST'])
def current(request):
    reading = EnergyReading.objects.all().order_by('-timesstamp_now')
    serlizer = EnergyReadingSerializer(reading, many=True)