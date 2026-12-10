# Colección de pruebas de la API (curl.exe en PowerShell)

Requisitos: servidor levantado con `python manage.py runserver` en otra terminal, y ejecutar todo desde la raíz del repo.
En PowerShell se usa `curl.exe` (el nombre `curl` es otro comando).

## Preparación

```powershell
$BASE = "http://127.0.0.1:8000"

# Credenciales del superusuario (login.json está en .gitignore; usa una clave solo ASCII)
@{ username = "admin"; password = "TU_CLAVE" } | ConvertTo-Json -Compress | Set-Content login.json -Encoding ascii

# Token de acceso
$TOKEN = (curl.exe -s -X POST "$BASE/api/token/" -H "Content-Type: application/json" -d "@login.json" | ConvertFrom-Json).access
```

Los cuerpos JSON están en `pruebas/datos/`. Cada comando imprime la respuesta y, al final, el código HTTP.

## Pruebas

**1. Listado (esperado 200)**
```powershell
curl.exe -s -o NUL -w "%{http_code}\n" "$BASE/api/productos/"
```

**2. Detalle existente (esperado 200)**
```powershell
curl.exe -s -w "\n%{http_code}\n" "$BASE/api/productos/1/"
```

**3. Detalle inexistente (esperado 404)**
```powershell
curl.exe -s -w "\n%{http_code}\n" "$BASE/api/productos/9999/"
```

**4. POST sin token (esperado 401)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X POST "$BASE/api/productos/" -H "Content-Type: application/json" -d "@pruebas/datos/nuevo.json"
```

**5. Token con credenciales incorrectas (esperado 401)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X POST "$BASE/api/token/" -H "Content-Type: application/json" -d "@pruebas/datos/login_malo.json"
```

**6. POST válido con token (esperado 201)**: anota el `id` que devuelve y guárdalo en `$ID`.
```powershell
curl.exe -s -w "\n%{http_code}\n" -X POST "$BASE/api/productos/" -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -d "@pruebas/datos/nuevo.json"
$ID = 41   # reemplaza por el id devuelto
```

**7. POST inválido con token, precio 0 (esperado 400)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X POST "$BASE/api/productos/" -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -d "@pruebas/datos/invalido.json"
```

**8. PUT sin token (esperado 401)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X PUT "$BASE/api/productos/$ID/" -H "Content-Type: application/json" -d "@pruebas/datos/editar.json"
```

**9. PUT con token (esperado 200)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X PUT "$BASE/api/productos/$ID/" -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -d "@pruebas/datos/editar.json"
```

**10. PATCH con token (esperado 200)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X PATCH "$BASE/api/productos/$ID/" -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -d "@pruebas/datos/parcial.json"
```

**11. DELETE sin token (esperado 401)**
```powershell
curl.exe -s -w "\n%{http_code}\n" -X DELETE "$BASE/api/productos/$ID/"
```

**12. DELETE con token (esperado 204)**
```powershell
curl.exe -s -w "%{http_code}\n" -X DELETE "$BASE/api/productos/$ID/" -H "Authorization: Bearer $TOKEN"
```

**13. GET del producto borrado (esperado 404)**
```powershell
curl.exe -s -w "\n%{http_code}\n" "$BASE/api/productos/$ID/"
```

**14. Refresco del token (esperado 200)**
```powershell
$REF = (curl.exe -s -X POST "$BASE/api/token/" -H "Content-Type: application/json" -d "@login.json" | ConvertFrom-Json).refresh
@{ refresh = $REF } | ConvertTo-Json -Compress | Set-Content refresh.json -Encoding ascii
curl.exe -s -w "\n%{http_code}\n" -X POST "$BASE/api/token/refresh/" -H "Content-Type: application/json" -d "@refresh.json"
```
