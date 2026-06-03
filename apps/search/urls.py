"""
URL configuration for search app.
"""
from django.urls import path
from apps.search import views

app_name = 'search'

urlpatterns = [
    path('global/', views.GlobalSearchView.as_view(), name='global'),
]
