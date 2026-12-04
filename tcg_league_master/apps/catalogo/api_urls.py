from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import FranquiciaTCGViewSet, TorneoTCGViewSet

router = DefaultRouter()
router.register(r'franquicias', FranquiciaTCGViewSet, basename='api-franquicia')
router.register(r'torneos', TorneoTCGViewSet, basename='api-torneo')

urlpatterns = [
    path('', include(router.urls)),
]
