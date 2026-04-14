from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/players/', views.get_players, name='get_players'),
    path('api/results/', views.get_results, name='get_results'),
    path('api/live-stats/', views.get_live_stats, name='get_live_stats'),
    path('api/save-partial/', views.save_partial_response, name='save_partial'),
    path('api/slots/', views.get_slot_status, name='get_slots'),
    path('api/validate-keys/', views.validate_keys, name='validate_keys'),
    path('api/reset/', views.reset_game, name='reset_game'),
]
