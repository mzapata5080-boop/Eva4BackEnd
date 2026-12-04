from django.urls import path
from . import views

app_name = 'catalogo'

urlpatterns = [
    path('', views.torneo_lista, name='lista'),
    path('gestion/', views.torneo_gestion, name='gestion'),
    path('gestion/crear/', views.torneo_crear, name='crear'),
    path('gestion/editar/<int:pk>/', views.torneo_editar, name='editar'),
    path('gestion/eliminar/<int:pk>/', views.torneo_eliminar, name='eliminar'),
    path('franquicias/', views.franquicia_gestion, name='franquicia_gestion'),
    path('franquicias/crear/', views.franquicia_crear, name='franquicia_crear'),
    path('franquicias/editar/<int:pk>/', views.franquicia_editar, name='franquicia_editar'),
    path('franquicias/eliminar/<int:pk>/', views.franquicia_eliminar, name='franquicia_eliminar'),
    path('<slug:slug>/', views.torneo_detalle, name='detalle'),
]
