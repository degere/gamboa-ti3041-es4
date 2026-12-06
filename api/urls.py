from django.urls import path

from .views import ProductoDetailView, ProductoListView

urlpatterns = [
    path('productos/', ProductoListView.as_view(), name='api_producto_list'),
    path('productos/<int:pk>/', ProductoDetailView.as_view(), name='api_producto_detail'),
]
