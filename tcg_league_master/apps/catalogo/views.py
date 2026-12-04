from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q
from rest_framework import status, viewsets
from rest_framework.response import Response
from .models import TorneoTCG, FranquiciaTCG
from .forms import FranquiciaTCGForm, TorneoTCGForm
from .permissions import StrictDjangoModelPermissions
from .serializer import FranquiciaTCGSerializer, TorneoTCGSerializer


def es_staff_o_admin(user):
    return user.is_authenticated and user.is_staff


def torneo_lista(request):
    """Catálogo público de torneos con búsqueda, filtros, ordenamiento y paginación"""
    franquicias = FranquiciaTCG.objects.filter(activo=True).annotate(
        torneos_activos=Count('torneos', filter=Q(torneos__activo=True))
    )
    franquicia_slug = request.GET.get('franquicia', '').strip()
    query = request.GET.get('q', '').strip()
    orden = request.GET.get('orden', 'fecha_asc')

    torneos_base = TorneoTCG.objects.filter(activo=True, franquicia__activo=True).select_related('franquicia')
    total_todos_torneos = torneos_base.count()
    torneos = torneos_base

    if franquicia_slug:
        torneos = torneos.filter(franquicia__slug=franquicia_slug)

    if query:
        torneos = torneos.filter(
            Q(nombre__icontains=query) |
            Q(codigo__icontains=query) |
            Q(formato__icontains=query) |
            Q(lugar__icontains=query) |
            Q(franquicia__nombre__icontains=query)
        )

    orden_mapping = {
        'fecha_asc': 'fecha_evento',
        'precio_asc': 'precio_inscripcion',
        'precio_desc': '-precio_inscripcion',
        'nombre_asc': 'nombre',
    }
    campo_orden = orden_mapping.get(orden, 'fecha_evento')
    torneos = torneos.order_by(campo_orden)

    paginator = Paginator(torneos, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'franquicias': franquicias,
        'torneos': page_obj,
        'page_obj': page_obj,
        'franquicia_seleccionada': franquicia_slug,
        'query_actual': query,
        'orden_actual': orden,
        'total_resultados': paginator.count,
        'total_todos_torneos': total_todos_torneos,
    }
    return render(request, 'catalogo/torneo_lista.html', context)


def torneo_detalle(request, slug):
    """Ficha técnica detallada de un torneo individual"""
    if request.user.is_staff:
        torneo = get_object_or_404(TorneoTCG.objects.select_related('franquicia'), slug=slug)
    else:
        torneo = get_object_or_404(
            TorneoTCG.objects.select_related('franquicia'),
            slug=slug,
            activo=True,
            franquicia__activo=True,
        )

    relacionados = TorneoTCG.objects.filter(
        franquicia=torneo.franquicia,
        activo=True,
    ).exclude(id=torneo.id).order_by('fecha_evento')[:3]

    return render(request, 'catalogo/torneo_detalle.html', {
        'torneo': torneo,
        'relacionados': relacionados,
    })


@login_required
@user_passes_test(es_staff_o_admin)
def torneo_gestion(request):
    """Panel de control operativo de eventos para organizadores y jueces"""
    query = request.GET.get('q', '').strip()
    torneos = TorneoTCG.objects.all().select_related('franquicia').order_by('-fecha_evento')

    if query:
        torneos = torneos.filter(
            Q(nombre__icontains=query) |
            Q(codigo__icontains=query) |
            Q(formato__icontains=query) |
            Q(franquicia__nombre__icontains=query)
        )

    paginator = Paginator(torneos, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'catalogo/torneo_gestion.html', {
        'torneos': page_obj,
        'page_obj': page_obj,
        'query': query,
        'total_torneos': paginator.count,
    })


@login_required
@user_passes_test(es_staff_o_admin)
def torneo_crear(request):
    """Formulario para publicar un nuevo torneo en la plataforma con soporte multimedia"""
    if request.method == 'POST':
        form = TorneoTCGForm(request.POST, request.FILES)
        if form.is_valid():
            nuevo_torneo = form.save()
            messages.success(request, f"Torneo '{nuevo_torneo.nombre}' creado exitosamente.")
            return redirect('catalogo:gestion')
    else:
        form = TorneoTCGForm()

    return render(request, 'catalogo/torneo_form.html', {
        'form': form,
        'titulo': "Publicar Nuevo Torneo",
        'accion': "Crear Evento",
    })


@login_required
@user_passes_test(es_staff_o_admin)
def torneo_editar(request, pk):
    """Formulario de edición para modificar datos, afiche, cupos o estado de un torneo"""
    torneo = get_object_or_404(TorneoTCG, pk=pk)

    if request.method == 'POST':
        form = TorneoTCGForm(request.POST, request.FILES, instance=torneo)
        if form.is_valid():
            form.save()
            messages.success(request, f"Torneo '{torneo.nombre}' actualizado correctamente.")
            return redirect('catalogo:gestion')
    else:
        form = TorneoTCGForm(instance=torneo)

    return render(request, 'catalogo/torneo_form.html', {
        'form': form,
        'torneo': torneo,
        'titulo': f"Editar Torneo: {torneo.codigo}",
        'accion': "Guardar Cambios",
    })


@login_required
@user_passes_test(es_staff_o_admin)
def torneo_eliminar(request, pk):
    """Confirmación y eliminación de un torneo del catálogo"""
    torneo = get_object_or_404(TorneoTCG, pk=pk)

    if request.method == 'POST':
        nombre = torneo.nombre
        torneo.delete()
        messages.warning(request, f"El torneo '{nombre}' ha sido eliminado definitivamente.")
        return redirect('catalogo:gestion')

    return render(request, 'catalogo/torneo_confirmar_eliminar.html', {'torneo': torneo})


# ==============================================================================
# CRUD Completo de Entidad de Contexto / Clasificación: FranquiciaTCG
# ==============================================================================

@login_required
@user_passes_test(es_staff_o_admin)
def franquicia_gestion(request):
    """Panel de administración propio para las franquicias TCG"""
    query = request.GET.get('q', '').strip()
    franquicias = FranquiciaTCG.objects.annotate(
        total_torneos=Count('torneos')
    ).order_by('nombre')

    if query:
        franquicias = franquicias.filter(
            Q(nombre__icontains=query) |
            Q(editorial__icontains=query) |
            Q(descripcion__icontains=query)
        )

    paginator = Paginator(franquicias, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'catalogo/franquicia_gestion.html', {
        'franquicias': page_obj,
        'page_obj': page_obj,
        'query': query,
        'total_franquicias': paginator.count,
    })


@login_required
@user_passes_test(es_staff_o_admin)
def franquicia_crear(request):
    """Creación de una nueva franquicia TCG desde la interfaz del sitio"""
    if request.method == 'POST':
        form = FranquiciaTCGForm(request.POST, request.FILES)
        if form.is_valid():
            nueva_franquicia = form.save()
            messages.success(request, f"Franquicia '{nueva_franquicia.nombre}' creada exitosamente.")
            return redirect('catalogo:franquicia_gestion')
    else:
        form = FranquiciaTCGForm()

    return render(request, 'catalogo/franquicia_form.html', {
        'form': form,
        'titulo': "Registrar Nueva Franquicia TCG",
        'accion': "Crear Franquicia",
    })


@login_required
@user_passes_test(es_staff_o_admin)
def franquicia_editar(request, pk):
    """Edición de una franquicia TCG existente desde la interfaz del sitio"""
    franquicia = get_object_or_404(FranquiciaTCG, pk=pk)

    if request.method == 'POST':
        form = FranquiciaTCGForm(request.POST, request.FILES, instance=franquicia)
        if form.is_valid():
            form.save()
            messages.success(request, f"Franquicia '{franquicia.nombre}' actualizada correctamente.")
            return redirect('catalogo:franquicia_gestion')
    else:
        form = FranquiciaTCGForm(instance=franquicia)

    return render(request, 'catalogo/franquicia_form.html', {
        'form': form,
        'franquicia': franquicia,
        'titulo': f"Editar Franquicia: {franquicia.nombre}",
        'accion': "Guardar Cambios",
    })


@login_required
@user_passes_test(es_staff_o_admin)
def franquicia_eliminar(request, pk):
    """Eliminación segura o baja lógica de una franquicia TCG respetando PROTECT"""
    franquicia = get_object_or_404(FranquiciaTCG, pk=pk)
    torneos_asociados = franquicia.torneos.count()

    if request.method == 'POST':
        accion_baja = request.POST.get('accion_baja', 'eliminar')
        nombre = franquicia.nombre

        if accion_baja == 'desactivar':
            franquicia.activo = False
            franquicia.save()
            messages.info(
                request,
                f"La franquicia '{nombre}' fue desactivada (baja lógica) y ocultada del catálogo público.",
            )
            return redirect('catalogo:franquicia_gestion')

        try:
            franquicia.delete()
            messages.warning(request, f"La franquicia '{nombre}' ha sido eliminada definitivamente.")
        except ProtectedError:
            franquicia.activo = False
            franquicia.save()
            messages.warning(
                request,
                f"No es posible eliminar '{nombre}' porque tiene {torneos_asociados} torneo(s) asociado(s). "
                "Se aplicó baja lógica (desactivada) para proteger la integridad de los datos.",
            )
        return redirect('catalogo:franquicia_gestion')

    return render(request, 'catalogo/franquicia_confirmar_eliminar.html', {
        'franquicia': franquicia,
        'torneos_asociados': torneos_asociados,
    })


# ==============================================================================
# API RESTful con Django REST Framework (ViewSets)
# ==============================================================================

class FranquiciaTCGViewSet(viewsets.ModelViewSet):
    """API CRUD para gestionar FranquiciaTCG en formato JSON."""

    queryset = FranquiciaTCG.objects.all().order_by('nombre')
    serializer_class = FranquiciaTCGSerializer
    permission_classes = [StrictDjangoModelPermissions]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    'detail': (
                        f"No es posible eliminar '{instance.nombre}' porque tiene "
                        "torneos asociados protegidos por integridad referencial."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TorneoTCGViewSet(viewsets.ModelViewSet):
    """API CRUD para gestionar TorneoTCG en formato JSON."""

    queryset = TorneoTCG.objects.select_related('franquicia').all().order_by('fecha_evento')
    serializer_class = TorneoTCGSerializer
    permission_classes = [StrictDjangoModelPermissions]
