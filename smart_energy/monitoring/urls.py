from django.urls import path
from .views import receive_energy_data
from .views import energy_dashboard
from .views import dashboard_page

urlpatterns = [
    path('', dashboard_page),
    path('' 'dashboard/', energy_dashboard),
    path('api/energy', receive_energy_data),
]