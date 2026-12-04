from pathlib import Path
from django import forms
from .models import FranquiciaTCG, TorneoTCG


ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def _validar_imagen_subida(imagen):
    """Valida extensión y tamaño máximo de archivos de imagen subidos."""
    if not imagen:
        return imagen
    ext = Path(imagen.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise forms.ValidationError(
            "Formato de imagen no permitido. Usa JPG, JPEG, PNG o WEBP."
        )
    if imagen.size > MAX_IMAGE_SIZE_BYTES:
        raise forms.ValidationError(
            "La imagen supera el tamaño máximo permitido de 5 MB."
        )
    return imagen


class FranquiciaTCGForm(forms.ModelForm):
    """Formulario de creación y edición de Franquicias TCG con soporte multimedia."""

    class Meta:
        model = FranquiciaTCG
        fields = ['nombre', 'editorial', 'descripcion', 'logo', 'activo']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. Lorcana TCG, Digimon Card Game',
            }),
            'editorial': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. Ravensburger, Bandai',
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Reglamento general, formato principal o reseña del juego...',
            }),
            'logo': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        if len(nombre) < 3:
            raise forms.ValidationError("El nombre de la franquicia debe tener al menos 3 caracteres.")
        existe = FranquiciaTCG.objects.filter(nombre__iexact=nombre).exclude(pk=self.instance.pk).exists()
        if existe:
            raise forms.ValidationError("Ya existe una franquicia registrada con ese nombre.")
        return nombre

    def clean_editorial(self):
        editorial = self.cleaned_data.get('editorial', '').strip()
        if len(editorial) < 2:
            raise forms.ValidationError("Debes indicar una editorial o creador válido.")
        return editorial

    def clean_logo(self):
        return _validar_imagen_subida(self.cleaned_data.get('logo'))


class TorneoTCGForm(forms.ModelForm):
    """Formulario de creación y edición de Torneos TCG con afiche multimedia."""

    fecha_evento = forms.DateTimeField(
        label="Fecha y Hora de Inicio",
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'class': 'form-control', 'type': 'datetime-local'},
        ),
    )

    class Meta:
        model = TorneoTCG
        fields = [
            'codigo', 'nombre', 'franquicia', 'formato', 'fecha_evento',
            'lugar', 'precio_inscripcion', 'cupos_maximos', 'cupos_disponibles',
            'afiche', 'estado', 'destacado', 'activo'
        ]
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. MTG-CMD-01'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Torneo Major Commander FNM'}),
            'franquicia': forms.Select(attrs={'class': 'form-select'}),
            'formato': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Commander / EDH'}),
            'lugar': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Tienda La Ira - Chillán'}),
            'precio_inscripcion': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'cupos_maximos': forms.NumberInput(attrs={'class': 'form-control', 'min': 4}),
            'cupos_disponibles': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'afiche': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'destacado': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo', '').strip().upper()
        if len(codigo) < 4:
            raise forms.ValidationError("El código del torneo debe tener al menos 4 caracteres.")
        return codigo

    def clean_cupos_disponibles(self):
        disponibles = self.cleaned_data.get('cupos_disponibles')
        maximos = self.cleaned_data.get('cupos_maximos')
        if disponibles is not None and maximos is not None and disponibles > maximos:
            raise forms.ValidationError("Los cupos disponibles no pueden superar el aforo máximo.")
        return disponibles

    def clean_afiche(self):
        return _validar_imagen_subida(self.cleaned_data.get('afiche'))
