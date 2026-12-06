from rest_framework import generics

from Ferreteria.models import Producto

from .serializers import ProductoSerializer


class ProductoListView(generics.ListAPIView):
    queryset = Producto.objects.all().order_by('id')
    serializer_class = ProductoSerializer


class ProductoDetailView(generics.RetrieveAPIView):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
