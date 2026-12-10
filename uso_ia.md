# Uso de IA · ES4 (TI3041)

## Parte 1 · Registro de consultas

| # | Prompt (textual) | Resumen de la respuesta | Qué usé o modifiqué |
| --- | --- | --- | --- |
| 1 | "ayudame a organizar este proyecto,  y dame el paso a paso de cada commit" | Revisó el enunciado y mi repo: detectó que faltaban `api/urls.py` y la migración, que la BD no tenía productos y que no había `.gitignore`. Entregó una guía con los 5 commits. | COMPLETAR |
| 2 | "dame el codigo exacto para cada etapa ademas te adjunto mi proyecto anterior para mantener el diseño y los productos" | Revisó mi ES3 y armó el código de cada etapa reutilizando la app `Ferreteria` (modelo, plantillas, estilos y los 40 productos del fixture). Lo probó en una copia del repo. | COMPLETAR |
| 3 | COMPLETAR: prompt textual de seguridad JWT (etapa 3) | COMPLETAR | COMPLETAR: qué recomendaciones validé en la documentación de simplejwt y cuáles apliqué |
| 4 | "Genera una coleccion de requests curl para probar una API DRF en http://localhost:8000/api/productos/ con JWT en /api/token/. Cubre: listado, detalle existente y 404, POST valido e invalido, PUT, DELETE, y POST sin token (debe dar 401). Incluye el codigo de respuesta esperado en cada caso." | Entregó 14 requests (curl.exe en PowerShell) cubriendo listado, detalle 200/404, POST válido/inválido, PUT, PATCH, DELETE, escritura sin token (401), login incorrecto (401) y refresh, cada uno con su código esperado. | Usé la colección casi tal cual en `pruebas/coleccion_curl.md`, con los cuerpos JSON separados en `pruebas/datos/` y el token leído de `login.json` (ignorado por Git). |
| 5 | "considerando esta archivo necesito realizar pruebas y si alguna falla muestramela y añade cualquier problema en anexo ia ademas añade la peticion de realizacion de pruebas" | La IA intentó ejecutar la colección contra mi servidor local (127.0.0.1:8000) pero su entorno no puede ejecutar programas ni conectarse a mi máquina, así que hizo una revisión estática del código (serializers, vistas, settings JWT) y me entregó los comandos para ejecutar yo mismo la colección en PowerShell. No encontró defectos en el código que hicieran fallar las pruebas. | Ejecuté la colección yo mismo con `curl.exe` en PowerShell y registré los resultados reales en `pruebas_api.md`. |

### Pruebas que fallaron inicialmente y su corrección

COMPLETAR con lo que realmente ocurrió (si ninguna falló, escríbelo).

## Parte 2 · Explicación del proceso

COMPLETAR: entre 10 y 20 líneas escritas por ti, con tus palabras. No uses texto redactado ni resumido por IA.
