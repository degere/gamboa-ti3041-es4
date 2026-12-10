# Resultados de las pruebas de la API

Ejecuté cada request de `pruebas/coleccion_curl.md` contra mi API local.
Completa **Obtenido** y **¿OK?** con lo que realmente respondió cada request, y la última columna solo si algo falló.

| # | Prueba | Esperado | Obtenido | ¿OK? | Corrección aplicada |
| --- | --- | --- | --- | --- | --- |
| 1 | GET listado | 200 | 200 | Sí | - |
| 2 | GET detalle existente | 200 | 200 | Sí | - |
| 3 | GET detalle inexistente | 404 | 404 | Sí | - |
| 4 | POST sin token | 401 | 401 | Sí | - |
| 5 | Token con credenciales incorrectas | 401 | 401 | Sí | - |
| 6 | POST válido con token | 201 | 201 | Sí | Producto creado con `id=41` |
| 7 | POST inválido con token (precio 0) | 400 | 400 | Sí | - |
| 8 | PUT sin token | 401 | 401 | Sí | - |
| 9 | PUT con token | 200 | 200 | Sí | - |
| 10 | PATCH con token | 200 | 200 | Sí | - |
| 11 | DELETE sin token | 401 | 401 | Sí | - |
| 12 | DELETE con token | 204 | 204 | Sí | - |
| 13 | GET del producto borrado | 404 | 404 | Sí | - |
| 14 | Refresco del token | 200 | 200 | Sí | - |

## Pruebas que fallaron al inicio

Ninguna prueba falló durante la ejecución contra el servidor local (`http://127.0.0.1:8000`) usando `login.json` (ignorado por Git) y los cuerpos JSON de `pruebas/datos/`. Todas las respuestas coincidieron con los códigos HTTP esperados.
