from django.urls import path

from .views import ProductoDetailView, ProductoListCreateView

urlpatterns = [
    path('productos/', ProductoListCreateView.as_view(), name='api_producto_list'),
    path('productos/<int:pk>/', ProductoDetailView.as_view(), name='api_producto_detail'),
]
