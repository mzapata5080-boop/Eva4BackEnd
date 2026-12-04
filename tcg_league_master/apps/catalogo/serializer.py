from rest_framework import serializers
from .models import FranquiciaTCG, TorneoTCG


class FranquiciaTCGSerializer(serializers.ModelSerializer):
    """Serializador REST para la entidad FranquiciaTCG."""

    total_torneos = serializers.IntegerField(source='torneos.count', read_only=True)

    class Meta:
        model = FranquiciaTCG
        fields = [
            'id',
            'nombre',
            'slug',
            'editorial',
            'descripcion',
            'logo',
            'activo',
            'total_torneos',
            'creado_en',
        ]
        read_only_fields = ['id', 'slug', 'creado_en', 'total_torneos']

    def validate_nombre(self, value):
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError(
                "El nombre de la franquicia debe tener al menos 3 caracteres."
            )
        qs = FranquiciaTCG.objects.filter(nombre__iexact=nombre)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "Ya existe una franquicia registrada con ese nombre."
            )
        return nombre


class TorneoTCGSerializer(serializers.ModelSerializer):
    """Serializador REST para la entidad TorneoTCG."""

    franquicia_nombre = serializers.CharField(source='franquicia.nombre', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = TorneoTCG
        fields = [
            'id',
            'codigo',
            'nombre',
            'slug',
            'franquicia',
            'franquicia_nombre',
            'formato',
            'fecha_evento',
            'lugar',
            'precio_inscripcion',
            'cupos_maximos',
            'cupos_disponibles',
            'estado',
            'estado_display',
            'afiche',
            'destacado',
            'activo',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = [
            'id',
            'slug',
            'franquicia_nombre',
            'estado_display',
            'fecha_creacion',
            'fecha_actualizacion',
        ]

    def validate_codigo(self, value):
        codigo = value.strip().upper()
        if len(codigo) < 4:
            raise serializers.ValidationError(
                "El código del torneo debe tener al menos 4 caracteres."
            )
        return codigo

    def validate(self, attrs):
        disponibles = attrs.get(
            'cupos_disponibles',
            self.instance.cupos_disponibles if self.instance else None,
        )
        maximos = attrs.get(
            'cupos_maximos',
            self.instance.cupos_maximos if self.instance else None,
        )
        if disponibles is not None and maximos is not None and disponibles > maximos:
            raise serializers.ValidationError({
                'cupos_disponibles': "Los cupos disponibles no pueden superar el aforo máximo."
            })
        return attrs
