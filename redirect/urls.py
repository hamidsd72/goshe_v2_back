from django.urls import path

from .views import RedirectRouteLookup


app_name = 'redirect'

urlpatterns = [path('lookup/', RedirectRouteLookup.as_view(), name='lookup')]
