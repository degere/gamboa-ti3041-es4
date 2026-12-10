from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('catalogo/', views.catalogo, name='catalogo'),
    path('producto/<int:producto_id>/', views.producto_detalle, name='producto_detalle'),
    path('contacto/', views.contacto, name='contacto'),

    # CRUD de productos (staff)
    path('productos/nuevo/', views.producto_crear, name='producto_crear'),
    path('productos/<int:producto_id>/editar/', views.producto_editar, name='producto_editar'),
    path('productos/<int:producto_id>/eliminar/', views.producto_eliminar, name='producto_eliminar'),

    # Reportes
    path('reportes/categorias/', views.reporte_categorias, name='reporte_categorias'),
    path('reportes/stock-critico/', views.reporte_stock_critico, name='reporte_stock_critico'),
    path('reportes/inventario/', views.reporte_inventario, name='reporte_inventario'),

    # Gestión de consultas (staff)
    path('consultas/<int:consulta_id>/toggle/', views.toggle_solucionado, name='toggle_solucionado'),

    # Carrito
    path('carrito/', views.ver_carrito, name='ver_carrito'),
    path('carrito/agregar/<int:producto_id>/', views.agregar_carrito, name='agregar_carrito'),
    path('carrito/incrementar/<int:producto_id>/', views.incrementar_carrito, name='incrementar_carrito'),
    path('carrito/decrementar/<int:producto_id>/', views.decrementar_carrito, name='decrementar_carrito'),
    path('carrito/quitar/<int:producto_id>/', views.quitar_carrito, name='quitar_carrito'),
    path('carrito/comprar/', views.comprar, name='comprar'),

    # Autenticación
    path('login/', auth_views.LoginView.as_view(template_name='Ferreteria/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('registro/', views.registro, name='registro'),
]