# gamboa-ti3041-es4 · Catálogo Online (Ferretería) · API REST con DRF + JWT

Sitio web de la ES3 (Django, app `Ferreteria`) ampliado con una API REST bajo `/api/`.

## Levantar el proyecto

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata productos      # 40 productos (se puede repetir sin duplicar)
python manage.py runserver
```

El repositorio incluye `db.sqlite3` ya poblada (40 productos y un superusuario).
Superusuario: `COMPLETAR_USUARIO` / `COMPLETAR_CLAVE`

## Endpoints

| Método | Ruta | Requiere token | Respuestas |
| --- | --- | --- | --- |
| GET | `/api/productos/` | No | 200 |
| GET | `/api/productos/<id>/` | No | 200, 404 |
| POST | `/api/productos/` | Sí | 201, 400, 401 |
| PUT / PATCH | `/api/productos/<id>/` | Sí | 200, 400, 401, 404 |
| DELETE | `/api/productos/<id>/` | Sí | 204, 401, 404 |
| POST | `/api/token/` | No | 200 (`access` y `refresh`), 401 |
| POST | `/api/token/refresh/` | No | 200, 401 |

Las operaciones de escritura se envían con la cabecera `Authorization: Bearer <access>`.

## Pruebas

Colección de requests: `pruebas/coleccion_curl.md`. Resultados ejecutados: `pruebas_api.md`.
Registro del uso de IA: `uso_ia.md`.
