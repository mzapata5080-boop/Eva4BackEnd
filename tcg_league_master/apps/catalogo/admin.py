from django.contrib import admin
from .models import FranquiciaTCG, TorneoTCG

admin.site.site_header = "TCG League Master - Panel de Administración"
admin.site.site_title = "Administración TCG League Master"
admin.site.index_title = "Bienvenido al panel de administración de TCG League Master"


@admin.register(FranquiciaTCG)
class FranquiciaTCGAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'editorial', 'slug', 'activo', 'creado_en')
    list_filter = ('activo', 'creado_en')
    search_fields = ('nombre', 'editorial', 'descripcion')
    prepopulated_fields = {'slug': ('nombre',)}
    list_editable = ('activo',)
    fieldsets = (
        ('Información de la Franquicia', {
            'fields': ('nombre', 'slug', 'editorial', 'descripcion')
        }),
        ('Imagen y Estado', {
            'fields': ('logo', 'activo')
        }),
    )


@admin.register(TorneoTCG)
class TorneoTCGAdmin(admin.ModelAdmin):
    list_display = (
        'codigo', 'nombre', 'franquicia', 'formato', 
        'precio_formateado', 'cupos_disponibles', 'estado', 'activo', 'destacado'
    )
    list_filter = ('franquicia', 'estado', 'activo', 'destacado', 'fecha_evento')
    search_fields = ('codigo', 'nombre', 'formato', 'lugar')
    list_editable = ('cupos_disponibles', 'estado', 'activo', 'destacado')
    prepopulated_fields = {'slug': ('codigo', 'nombre')}
    list_per_page = 15
    
    fieldsets = (
        ('Identificación del Evento', {
            'fields': ('codigo', 'nombre', 'slug', 'franquicia', 'formato')
        }),
        ('Planificación y Aforo', {
            'fields': ('fecha_evento', 'lugar', 'precio_inscripcion', 'cupos_maximos', 'cupos_disponibles')
        }),
        ('Estado Operativo y Presentación', {
            'fields': ('afiche', 'estado', 'destacado', 'activo')
        }),
    )
