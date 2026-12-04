# TCG League Master

**TCG League Master** es una plataforma web desarrollada en **Django** para organizar torneos de juegos de cartas coleccionables (TCG) en Chillán (Región de Ñuble), administrar franquicias y cupos en tiempo real, y facilitar la pre-inscripción de jugadores en sedes locales (*La Ira*, *Suna Senso* y *Rey Mago*).

---

## Ficha Técnica del Proyecto

| Campo | Detalle |
| :--- | :--- |
| **Nombre del proyecto** | TCG League Master CL |
| **Dominio** | Gestión de torneos, franquicias y pre-inscripciones TCG |
| **Framework Backend** | Django 6 (`Python 3.14`) |
| **Base de datos** | SQLite3 (desarrollo local desacoplado vía `.env`) |
| **Frontend & UI** | Bootstrap 5.3, Bootstrap Icons, CSS personalizado (`theme.css`) |
| **Gestión multimedia** | `Pillow` + `ImageField` (`MEDIA_URL` / `MEDIA_ROOT`) |
| **Configuración segura** | `python-dotenv` + `.env` / `.env.example` |
| **Integrantes** | Gabriel Rivas (`gabriel.rivas08@inacapmail.cl`), BadillaMaxi (`mzapata.5080@gmail.com`) |

---

## Funcionalidades Principales

- **Catálogo público con búsqueda, filtros, ordenamiento y paginación (`Paginator`)**: filtrado por franquicia TCG, búsqueda multi-campo (`Q`) por nombre, código, formato, sede o franquicia, ordenamiento por fecha/precio/nombre y paginación de 6 eventos por página.
- **CRUD completo en interfaz del sitio para ambas entidades**:
  - **Entidad principal (`TorneoTCG`)**: creación, edición, confirmación de eliminación y carga de afiches multimedia (`request.FILES` + `enctype="multipart/form-data"`).
  - **Entidad de contexto/clasificación (`FranquiciaTCG`)**: listado administrativo, creación, edición con carga de logo (`ImageField`) y eliminación segura / baja lógica respetando integridad referencial (`on_delete=models.PROTECT`).
- **Pre-inscripción con sesiones HTTP (`request.session`)**: bolsa temporal de cupos con cálculo de subtotal, recargo de operación del 5%, validación de disponibilidad, Context Processor global y confirmación con descuento atómico de cupos.
- **Autenticación y control de acceso por roles**: registro de jugadores, login, logout, perfil de usuario y rutas de gestión protegidas con `@login_required` y `@user_passes_test`.
- **Panel de administración Django (`/admin/`)**: personalizado con identidad corporativa, `list_display`, `list_filter`, `search_fields`, `list_editable` y `fieldsets`.

---

## Puesta en marcha

### 1. Crear y activar el entorno virtual

En Windows PowerShell (desde la raíz del repositorio):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Instalar las dependencias

```bash
pip install -r tcg_league_master/requirements.txt
```

### 3. Configurar variables de entorno (`.env`)

Copia la plantilla `.env.example` a `.env` en la raíz del proyecto (o dentro de `tcg_league_master/`):

```powershell
Copy-Item .env.example .env
```

Variables soportadas en `.env`:

- `SECRET_KEY`: clave secreta de Django.
- `DEBUG`: `True` para desarrollo local, `False` en producción.
- `ALLOWED_HOSTS`: hosts permitidos separados por coma (ej. `127.0.0.1,localhost`).
- `TIME_ZONE`: zona horaria (`America/Santiago`).
- `LANGUAGE_CODE`: idioma (`es-cl`).
- `DB_NAME`: nombre del archivo SQLite (por defecto `db.sqlite3`).

### 4. Preparar la base de datos

Ingresa a la carpeta del proyecto Django y ejecuta las migraciones:

```bash
cd tcg_league_master
python manage.py makemigrations
python manage.py migrate
```

### 5. Cargar datos iniciales de prueba

Este comando crea los usuarios de prueba, las 5 franquicias TCG y 9 torneos iniciales distribuidos en las sedes de Chillán:

```bash
python manage.py poblar_datos
```

### 6. Ejecutar pruebas automatizadas e iniciar el servidor

```bash
python manage.py test
python manage.py runserver
```

Luego abre [http://127.0.0.1:8000/](http://127.0.0.1:8000/) en tu navegador.

---

## Cuentas de prueba

Al ejecutar `python manage.py poblar_datos` quedan disponibles las siguientes credenciales de desarrollo:

| Tipo de usuario | Usuario | Contraseña | Capacidades |
| :--- | :--- | :--- | :--- |
| **Organizador / Superusuario** | `admin` | `admin` | CRUD de torneos y franquicias en backoffice del sitio y acceso a `/admin/`. |
| **Jugador** | `jugador1` | `jugador123` | Explorar torneos, pre-inscribirse, confirmar cupos y consultar su perfil. |

> Estas credenciales son exclusivas para desarrollo y pruebas locales; no deben utilizarse en producción.

---

## Arquitectura Modular del Proyecto

La aplicación se estructura en cuatro apps desacopladas dentro de `tcg_league_master/apps/`:

- **`apps/core`**: página de inicio (`Los Tres Grandes`), contadores globales de la liga y página institucional de sedes y reglamento (`/nosotros/`).
- **`apps/catalogo`**: modelos `FranquiciaTCG` y `TorneoTCG`, `ModelForm` con validaciones `clean_()` y soporte multimedia, catálogo público con `Paginator` y `Q`, y backoffice propio CRUD para torneos (`/torneos/gestion/`) y franquicias (`/torneos/franquicias/`).
- **`apps/inscripcion`**: bolsa temporal de pre-inscripciones basada en `request.session`, Context Processor (`inscripciones_context`), recargo de servicio del 5% y emisión de comprobante de reserva.
- **`apps/usuarios`**: registro, inicio/cierre de sesión y perfil del jugador.

---

## Bitácora de Prompts de Inteligencia Artificial (Criterio 2.1.4)

Con el fin de documentar un uso técnico, transparente y ético de la IA durante el desarrollo, se registran tres consultas clave y la adaptación crítica realizada por el equipo:

### 1. Arquitectura Modular y Manejo de Sesión (Context Processor)
- **Prompt utilizado:**
  > *"Diseña una arquitectura modular en Django para una plataforma de torneos TCG separando catálogo, usuarios y una canasta de pre-inscripción basada en `request.session`, incluyendo un context processor para mostrar el contador en el navbar."*
- **Propuesta inicial de la IA:** Sugirió almacenar objetos completos del modelo `TorneoTCG` dentro de `request.session` y un único archivo `views.py` en la app principal.
- **Adaptación y justificación crítica:** El equipo descartó serializar instancias de modelos en sesión porque provoca errores de serialización JSON en Django. En su lugar, se almacenó un diccionario liviano por `str(torneo.id)` con los campos primitivos necesarios (`codigo`, `nombre`, `precio`, `subtotal`, `fecha`), se marcó `request.session.modified = True` en cada mutación y se separaron las responsabilidades en `apps/core`, `apps/catalogo`, `apps/inscripcion` y `apps/usuarios`.

### 2. Modelado ORM, Integridad Referencial y Paginación
- **Prompt utilizado:**
  > *"Genera los modelos `FranquiciaTCG` y `TorneoTCG` en Django ORM con `ForeignKey` protegido (`PROTECT`), validadores numéricos, estados cerrados (`choices`), campo `ImageField` y una vista de catálogo con búsqueda multi-campo `Q` y `Paginator` conservando los filtros GET."*
- **Propuesta inicial de la IA:** Generó los modelos básicos, pero en la vista propuso usar `on_delete=CASCADE`, enlaces de paginación simples (`?page=2`) y filtrar solo por `nombre`.
- **Adaptación y justificación crítica:** Se cambió `on_delete` a `models.PROTECT` para impedir el borrado accidental de franquicias con torneos activos, y en la vista `franquicia_eliminar` se capturó `ProtectedError` aplicando baja lógica (`activo=False`) como alternativa segura. Asimismo, se extendió la búsqueda `Q` a `nombre`, `codigo`, `formato`, `lugar` y `franquicia__nombre`, se agregaron `ImageField` (`afiche` y `logo`) con respaldo a logos estáticos locales, y se mantuvieron los parámetros `franquicia`, `q` y `orden` en cada enlace del `Paginator`.

### 3. Seguridad, Variables de Entorno y Control de Acceso por Roles
- **Prompt utilizado:**
  > *"Implementa carga de credenciales mediante `python-dotenv` en `settings.py`, validación de imágenes en `ModelForm` y protección de vistas administrativas para staff con `@login_required`, `@user_passes_test` y tokens CSRF."*
- **Propuesta inicial de la IA:** Sugirió validar el tamaño de archivos únicamente en el atributo `accept` del HTML y dejó `DEBUG = True` fijo en `settings.py`.
- **Adaptación y justificación crítica:** Se implementó validación del lado del servidor en `apps/catalogo/forms.py` (`_validar_imagen_subida` verificando extensiones `.jpg/.jpeg/.png/.webp` y límite de 5 MB en `clean_afiche` y `clean_logo`), ya que los atributos HTML son trivialmente evitables por el cliente. Además, se desacoplaron `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` con `os.getenv` desde `.env` (documentado en `.env.example`), y se protegió todo el CRUD de torneos y franquicias con `@login_required` + `@user_passes_test(es_staff_o_admin)` y `{% csrf_token %}` en todos los formularios POST.
