from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.contrib import messages
from django.db import transaction
from django.db.models import F, Count, Avg, Sum, Min, Max, Q, Value
from django.views.decorators.cache import never_cache
from .models import Producto, ConsultaCliente
from .forms import RegistroForm, ProductoForm, ConsultaClienteForm



def home(request):
    disponibles = Producto.objects.filter(stock__gt=0)
    contexto = {
        'destacados': disponibles.order_by('-precio')[:10],
        'nuevos': disponibles.order_by('-id')[:10],
        'recientes': _recientes(request),
    }
    if request.user.is_staff:
        contexto['mensajes'] = ConsultaCliente.objects.all()
    return render(request, 'Ferreteria/home.html', contexto)



def catalogo(request):
    """Listado con búsqueda (q), filtro por categoría, solo con stock y orden."""
    q = request.GET.get('q', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    solo_stock = request.GET.get('stock') == '1'
    orden = request.GET.get('orden', '')

    productos = Producto.objects.all()
    if q:
        productos = productos.filter(Q(nombre__icontains=q) | Q(categoria__icontains=q))
    if categoria:
        productos = productos.filter(categoria=categoria)
    if solo_stock:
        productos = productos.filter(stock__gt=0)

    ordenes = {'precio_asc': 'precio', 'precio_desc': '-precio', 'nombre': 'nombre'}
    productos = productos.order_by(ordenes.get(orden, 'id'))

    return render(request, 'Ferreteria/catalogo.html', {
        'productos': productos,
        'total': productos.count(),
        'q': q,
        'categoria': categoria,
        'solo_stock': solo_stock,
        'orden': orden,
        'recientes': _recientes(request),
    })


# ---------- Sesiones: últimos 3 productos visitados ----------

def _registrar_visita(request, producto_id):
    """Guarda en la sesión el id visitado, sin repetidos y solo los 3 más recientes."""
    visitados = [pid for pid in request.session.get('visitados', []) if pid != producto_id]
    visitados.insert(0, producto_id)
    request.session['visitados'] = visitados[:3]


def _recientes(request):
    """Devuelve los productos visitados (del más reciente al más antiguo)."""
    ids = request.session.get('visitados', [])
    productos = Producto.objects.in_bulk(ids)
    return [productos[i] for i in ids if i in productos]


def producto_detalle(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    _registrar_visita(request, producto.pk)
    return render(request, 'Ferreteria/producto_detalle.html', {
        'producto': producto,
        'recientes': _recientes(request),
    })


# ---------- Formulario de consultas de clientes ----------

def contacto(request):
    if request.method == 'POST':
        form = ConsultaClienteForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "¡Gracias! Recibimos tu consulta y te responderemos al correo indicado.")
            return redirect('contacto')
    else:
        initial = {}
        producto_id = request.GET.get('producto', '')
        if producto_id.isdigit():
            initial['producto'] = int(producto_id)
        form = ConsultaClienteForm(initial=initial)
    return render(request, 'Ferreteria/contacto.html', {'form': form})


# ---------- CRUD de productos (solo personal del sitio) ----------

def es_staff(user):
    return user.is_authenticated and user.is_staff


solo_staff = user_passes_test(es_staff, login_url='login')


@solo_staff
def producto_crear(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST)
        if form.is_valid():
            producto = form.save()
            messages.success(request, f"Producto \"{producto.nombre}\" creado correctamente.")
            return redirect('catalogo')
    else:
        form = ProductoForm()
    return render(request, 'Ferreteria/producto_form.html', {'form': form, 'titulo': 'Nuevo producto'})


@solo_staff
def producto_editar(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    if request.method == 'POST':
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, f"Producto \"{producto.nombre}\" actualizado.")
            return redirect('catalogo')
    else:
        form = ProductoForm(instance=producto)
    return render(request, 'Ferreteria/producto_form.html',
                  {'form': form, 'titulo': 'Editar producto', 'producto': producto})


@solo_staff
def producto_eliminar(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    if request.method == 'POST':
        nombre = producto.nombre
        producto.delete()
        messages.success(request, f"Producto \"{nombre}\" eliminado.")
        return redirect('catalogo')
    # GET: pantalla de confirmación antes de borrar
    return render(request, 'Ferreteria/producto_confirmar_eliminar.html', {'producto': producto})


# ---------- Gestión de consultas (staff) ----------

@solo_staff
def toggle_solucionado(request, consulta_id):
    """Marca o desmarca una consulta como solucionada, desde la página."""
    consulta = get_object_or_404(ConsultaCliente, pk=consulta_id)
    if request.method == 'POST':
        consulta.solucionado = not consulta.solucionado
        consulta.save(update_fields=['solucionado'])
        estado = 'solucionada' if consulta.solucionado else 'pendiente'
        messages.success(request, f"Consulta de {consulta.nombre} marcada como {estado}.")
    return redirect('home')


# ---------- Reportes (consultas con el ORM, solo staff) ----------
#
# Cada reporte tiene una función `_datos_*` que hace las consultas, y una vista que la usa.
# La vista responde la página completa o, con ?parcial=1, solo el bloque de datos:
# el JavaScript pide ese bloque cada pocos segundos y así el reporte se actualiza en vivo.

VALOR_STOCK = F('precio') * F('stock')      # valor de inventario de un producto


def _barras(filas, campo, destino='barra'):
    """Agrega a cada fila un porcentaje (0-100) respecto del mayor valor, para dibujar barras."""
    def valor(f):
        return (f[campo] if isinstance(f, dict) else getattr(f, campo)) or 0

    maximo = max((valor(f) for f in filas), default=0)
    for f in filas:
        pct = round(valor(f) * 100 / maximo) if maximo else 0
        if isinstance(f, dict):
            f[destino] = pct
        else:
            setattr(f, destino, pct)


def _responder(request, nombre, contexto):
    """Página completa, o solo el bloque que se refresca en vivo (?parcial=1)."""
    plantilla = f"Ferreteria/_{nombre}.html" if request.GET.get('parcial') == '1' else f"Ferreteria/{nombre}.html"
    return render(request, plantilla, contexto)


def _datos_categorias():
    """annotate por categoría (Count, Avg, Min, Max, Sum, Count con filtro) + aggregate de totales."""
    filas = list(
        Producto.objects.values('categoria')
        .annotate(
            cantidad=Count('id'),
            precio_promedio=Avg('precio'),
            precio_min=Min('precio'),
            precio_max=Max('precio'),
            stock_total=Sum('stock'),
            agotados=Count('id', filter=Q(stock=0)),
            valor=Sum(VALOR_STOCK),
        )
        .order_by('categoria')
    )
    totales = Producto.objects.aggregate(
        productos=Count('id'),
        categorias=Count('categoria', distinct=True),
        stock_total=Sum('stock'),
        precio_promedio=Avg('precio'),
        agotados=Count('id', filter=Q(stock=0)),
        valor=Sum(VALOR_STOCK),
    )
    totales['stock_total'] = totales['stock_total'] or 0
    totales['valor'] = totales['valor'] or 0
    totales['precio_promedio'] = round(totales['precio_promedio'] or 0)

    for fila in filas:
        fila['precio_promedio'] = round(fila['precio_promedio'] or 0)
        fila['stock_total'] = fila['stock_total'] or 0
        fila['valor'] = fila['valor'] or 0
        fila['pct_valor'] = round(fila['valor'] * 100 / totales['valor'], 1) if totales['valor'] else 0
    _barras(filas, 'valor')
    return {'filas': filas, 'totales': totales}


@solo_staff
@never_cache
def reporte_categorias(request):
    """Reporte 1: resumen por categoría, con valor de inventario y agotados."""
    return _responder(request, 'reporte_categorias', _datos_categorias())


def _datos_stock_critico(umbral, categoria):
    """filter + order_by, aggregate con expresiones (Value - F) y annotate por categoría."""
    base = Producto.objects.all()
    if categoria:
        base = base.filter(categoria=categoria)
    bajo = base.filter(stock__lte=umbral)

    productos = list(bajo.order_by('stock', 'nombre'))
    limite_critico = umbral // 2
    for p in productos:
        if p.stock == 0:
            p.estado, p.estado_texto = 'agotado', 'Agotado'
        elif p.stock <= limite_critico:
            p.estado, p.estado_texto = 'critico', 'Crítico'
        else:
            p.estado, p.estado_texto = 'bajo', 'Bajo'

    cantidad = len(productos)
    agotados = sum(1 for p in productos if p.stock == 0)
    total_catalogo = base.count()
    a_reponer = bajo.aggregate(n=Sum(Value(umbral) - F('stock')))['n'] or 0

    por_categoria = list(
        bajo.values('categoria')
        .annotate(n=Count('id'), agotados=Count('id', filter=Q(stock=0)))
        .order_by('-n', 'categoria')
    )
    _barras(por_categoria, 'n')

    return {
        'productos': productos,
        'umbral': umbral,
        'categoria': categoria,
        'cantidad': cantidad,
        'agotados': agotados,
        'pct_catalogo': round(cantidad * 100 / total_catalogo) if total_catalogo else 0,
        'a_reponer': a_reponer,
        'por_categoria': por_categoria,
    }


@solo_staff
@never_cache
def reporte_stock_critico(request):
    """Reporte 2: productos con stock igual o menor a un umbral, filtrable por categoría."""
    try:
        umbral = int(request.GET.get('umbral', 5))
    except ValueError:
        umbral = 5
    umbral = max(umbral, 0)
    categoria = request.GET.get('categoria', '').strip()

    contexto = _datos_stock_critico(umbral, categoria)
    contexto['categorias'] = Producto.objects.order_by('categoria').values_list('categoria', flat=True).distinct()
    return _responder(request, 'reporte_stock_critico', contexto)


def _datos_inventario():
    """Reporte 3: valor del inventario (annotate con F), rangos de precio y consultas (relación inversa)."""
    top = list(Producto.objects.annotate(valor=VALOR_STOCK).order_by('-valor', 'nombre')[:10])
    _barras(top, 'valor')

    r = Producto.objects.aggregate(
        economico=Count('id', filter=Q(precio__lt=5000)),
        medio=Count('id', filter=Q(precio__gte=5000, precio__lt=20000)),
        alto=Count('id', filter=Q(precio__gte=20000)),
    )
    rangos = [
        {'nombre': 'Económico (menos de $5.000)', 'n': r['economico']},
        {'nombre': 'Medio ($5.000 a $19.999)', 'n': r['medio']},
        {'nombre': 'Alto ($20.000 o más)', 'n': r['alto']},
    ]
    _barras(rangos, 'n')

    consultas = ConsultaCliente.objects.aggregate(
        total=Count('id'),
        pendientes=Count('id', filter=Q(solucionado=False)),
        solucionadas=Count('id', filter=Q(solucionado=True)),
    )
    mas_consultados = list(
        Producto.objects.annotate(n=Count('consultas')).filter(n__gt=0).order_by('-n', 'nombre')[:5]
    )
    return {'top': top, 'rangos': rangos, 'consultas': consultas, 'mas_consultados': mas_consultados}


@solo_staff
@never_cache
def reporte_inventario(request):
    return _responder(request, 'reporte_inventario', _datos_inventario())


def registro(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"¡Bienvenido, {user.username}! Tu cuenta fue creada.")
            return redirect('catalogo')
    else:
        form = RegistroForm()

    return render(request, 'Ferreteria/registro.html', {'form': form})



def _carrito(request):
    return request.session.get('carrito', {})


def _guardar_carrito(request, carrito):
    request.session['carrito'] = carrito
    request.session.modified = True


def _safe_next(request, default='catalogo'):
    """Devuelve la URL a la que volver, validando que sea interna."""
    next_url = request.GET.get('next') or request.POST.get('next') or ''
    if next_url.startswith('/'):
        return next_url
    return default



def agregar_carrito(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    carrito = _carrito(request)
    key = str(producto_id)
    cantidad = carrito.get(key, 0)

    if cantidad + 1 > producto.stock:
        messages.error(request, f"No hay más stock disponible de {producto.nombre}.")
    else:
        carrito[key] = cantidad + 1
        _guardar_carrito(request, carrito)
        messages.success(request, f"{producto.nombre} agregado al carrito.")

    return redirect(_safe_next(request))


def incrementar_carrito(request, producto_id):
    return agregar_carrito(request, producto_id)


def decrementar_carrito(request, producto_id):
    carrito = _carrito(request)
    key = str(producto_id)
    if key in carrito:
        if carrito[key] > 1:
            carrito[key] -= 1
        else:
            del carrito[key]
        _guardar_carrito(request, carrito)
    return redirect(_safe_next(request, default='ver_carrito'))


def quitar_carrito(request, producto_id):
    carrito = _carrito(request)
    carrito.pop(str(producto_id), None)
    _guardar_carrito(request, carrito)
    messages.info(request, "Producto eliminado del carrito.")
    return redirect(_safe_next(request, default='ver_carrito'))


def ver_carrito(request):
    carrito = _carrito(request)
    items = []
    total = 0
    for pid, cant in carrito.items():
        try:
            p = Producto.objects.get(pk=int(pid))
        except Producto.DoesNotExist:
            continue
        subtotal = p.precio * cant
        total += subtotal
        items.append({'producto': p, 'cantidad': cant, 'subtotal': subtotal})

    return render(request, 'Ferreteria/carrito.html', {'items': items, 'total': total})



@login_required
@transaction.atomic
def comprar(request):
    if request.method != 'POST':
        return redirect('ver_carrito')

    carrito = _carrito(request)

    # Descarta del carrito productos que ya fueron eliminados del catálogo
    existentes = set(str(pk) for pk in Producto.objects.filter(pk__in=[int(k) for k in carrito]).values_list('pk', flat=True))
    carrito = {k: v for k, v in carrito.items() if k in existentes}
    _guardar_carrito(request, carrito)

    if not carrito:
        messages.warning(request, "Tu carrito está vacío.")
        return redirect('catalogo')

    errores = []
    for pid, cant in carrito.items():
        p = Producto.objects.select_for_update().get(pk=int(pid))
        if p.stock < cant:
            errores.append(f"{p.nombre}: solo quedan {p.stock} unidades.")

    if errores:
        for e in errores:
            messages.error(request, e)
        return redirect('ver_carrito')


    for pid, cant in carrito.items():
        Producto.objects.filter(pk=int(pid)).update(stock=F('stock') - cant)

 
    _guardar_carrito(request, {})
    messages.success(request, "¡Compra realizada con éxito! El stock fue actualizado.")
    return redirect('catalogo')