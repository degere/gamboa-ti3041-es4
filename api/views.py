from rest_framework import generics

from Ferreteria.models import Producto

from .serializers import ProductoSerializer


class ProductoListCreateView(generics.ListCreateAPIView):
    """GET /api/productos/  -> lista   |   POST /api/productos/ -> crea"""
    queryset = Producto.objects.all().order_by('id')
    serializer_class = ProductoSerializer


class ProductoDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET, PUT, PATCH y DELETE sobre /api/productos/<id>/"""
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
