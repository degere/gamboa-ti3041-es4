from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Producto, ConsultaCliente
from .templatetags.formato import clp


class ConsultaFormularioTests(TestCase):
    """Formulario de contacto: validaciones, guardado en BD y CSRF."""

    def datos(self, **cambios):
        datos = {
            'nombre': 'Juan Pérez',
            'correo': 'juan@ejemplo.cl',
            'mensaje': 'Quisiera cotizar 20 metros de cable.',
        }
        datos.update(cambios)
        return datos

    def test_consulta_valida_se_guarda_y_confirma(self):
        r = self.client.post(reverse('contacto'), self.datos(), follow=True)
        self.assertEqual(ConsultaCliente.objects.count(), 1)
        self.assertContains(r, 'Recibimos tu consulta')

    def test_producto_de_interes_es_opcional_y_se_asocia(self):
        p = Producto.objects.create(nombre='Taladro', categoria='Electricidad', precio=42750, stock=7)
        self.client.post(reverse('contacto'), self.datos(producto=p.id))
        self.assertEqual(ConsultaCliente.objects.get().producto, p)

    def test_correo_invalido_se_rechaza(self):
        r = self.client.post(reverse('contacto'), self.datos(correo='no-es-un-correo'))
        self.assertIn('correo', r.context['form'].errors)
        self.assertEqual(ConsultaCliente.objects.count(), 0)

    def test_campos_vacios_se_rechazan(self):
        r = self.client.post(reverse('contacto'), {'nombre': '', 'correo': '', 'mensaje': ''})
        errores = r.context['form'].errors
        for campo in ('nombre', 'correo', 'mensaje'):
            self.assertIn(campo, errores)
        self.assertEqual(ConsultaCliente.objects.count(), 0)

    def test_mensaje_muy_corto_se_rechaza(self):
        r = self.client.post(reverse('contacto'), self.datos(mensaje='hola'))
        self.assertIn('mensaje', r.context['form'].errors)
        self.assertEqual(ConsultaCliente.objects.count(), 0)

    def test_formulario_incluye_token_csrf(self):
        r = self.client.get(reverse('contacto'))
        self.assertContains(r, 'csrfmiddlewaretoken')

    def test_post_sin_token_csrf_es_rechazado(self):
        cliente = Client(enforce_csrf_checks=True)
        r = cliente.post(reverse('contacto'), self.datos())
        self.assertEqual(r.status_code, 403)
        self.assertEqual(ConsultaCliente.objects.count(), 0)


class SesionProductosVisitadosTests(TestCase):
    """Sesión: se guardan los últimos 3 productos visitados, sin repetidos."""

    def setUp(self):
        self.productos = [
            Producto.objects.create(nombre=f'Producto {i}', categoria='Prueba', precio=1000, stock=5)
            for i in range(4)
        ]

    def visitar(self, producto):
        self.client.get(reverse('producto_detalle', args=[producto.id]))

    def test_guarda_solo_los_ultimos_tres_sin_repetir(self):
        p0, p1, p2, p3 = self.productos
        for p in (p0, p1, p2, p3, p1):
            self.visitar(p)
        self.assertEqual(self.client.session['visitados'], [p1.id, p3.id, p2.id])

    def test_catalogo_muestra_vistos_recientemente(self):
        self.visitar(self.productos[0])
        r = self.client.get(reverse('catalogo'))
        self.assertContains(r, 'Vistos recientemente')


class FormatoPreciosTests(TestCase):
    def test_clp_agrega_puntos_de_miles(self):
        self.assertEqual(clp(475), '$475')
        self.assertEqual(clp(11875), '$11.875')
        self.assertEqual(clp(1234567), '$1.234.567')


class CatalogoFiltrosTests(TestCase):
    """Buscador, filtro por categoría, solo con stock y orden del catálogo."""

    def setUp(self):
        Producto.objects.create(nombre='Martillo', categoria='Herramientas', precio=11875, stock=15)
        Producto.objects.create(nombre='Taladro', categoria='Electricidad', precio=42750, stock=0)
        Producto.objects.create(nombre='Cable', categoria='Electricidad', precio=11685, stock=20)

    def nombres(self, **parametros):
        r = self.client.get(reverse('catalogo'), parametros)
        return [p.nombre for p in r.context['productos']]

    def test_busqueda_por_nombre(self):
        self.assertEqual(self.nombres(q='marti'), ['Martillo'])

    def test_filtro_por_categoria(self):
        self.assertCountEqual(self.nombres(categoria='Electricidad'), ['Taladro', 'Cable'])

    def test_solo_con_stock_oculta_agotados(self):
        self.assertNotIn('Taladro', self.nombres(stock='1'))

    def test_catalogo_muestra_las_categorias_como_opciones(self):
        r = self.client.get(reverse('catalogo'))
        self.assertContains(r, 'cat-chips')
        self.assertContains(r, '?categoria=Electricidad')

    def test_las_categorias_no_aparecen_fuera_del_catalogo(self):
        r = self.client.get(reverse('contacto'))
        self.assertNotContains(r, 'cat-chips')
        self.assertNotContains(r, '?categoria=Electricidad')

    def test_orden_por_precio_descendente(self):
        self.assertEqual(self.nombres(orden='precio_desc'), ['Taladro', 'Martillo', 'Cable'])


class InicioYAutenticacionTests(TestCase):
    """Inicio solo ofrece iniciar sesión; el registro se alcanza desde el login."""

    def test_inicio_anonimo_ofrece_iniciar_sesion_pero_no_registro(self):
        r = self.client.get(reverse('home'))
        self.assertContains(r, reverse('login'))
        self.assertNotContains(r, reverse('registro'))

    def test_login_ofrece_enlace_a_registro(self):
        r = self.client.get(reverse('login'))
        self.assertContains(r, reverse('registro'))

    def test_inicio_incluye_carruseles(self):
        Producto.objects.create(nombre='Martillo', categoria='Herramientas', precio=11875, stock=15)
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'data-hero')
        self.assertContains(r, 'data-carrusel')


class ReportesTests(TestCase):
    """Reportes con ORM: acceso solo staff, cifras correctas y bloque parcial para el modo en vivo."""

    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user('jefe', password='x', is_staff=True)
        cls.cliente = User.objects.create_user('cliente', password='x')
        # valor = precio * stock: 1000*10 + 5000*0 + 2000*5 = 20000
        cls.martillo = Producto.objects.create(nombre='Martillo', categoria='Herramientas', precio=1000, stock=10)
        cls.taladro = Producto.objects.create(nombre='Taladro', categoria='Herramientas', precio=5000, stock=0)
        cls.cable = Producto.objects.create(nombre='Cable', categoria='Electricidad', precio=2000, stock=5)

    def entrar_como_staff(self):
        self.client.force_login(self.staff)

    def test_reportes_exigen_ser_staff(self):
        for nombre in ('reporte_categorias', 'reporte_stock_critico', 'reporte_inventario'):
            anonimo = self.client.get(reverse(nombre))
            self.assertEqual(anonimo.status_code, 302)
            self.assertIn(reverse('login'), anonimo['Location'])
            self.client.force_login(self.cliente)
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 302)
            self.client.logout()

    def test_categorias_calcula_totales_y_valor(self):
        self.entrar_como_staff()
        r = self.client.get(reverse('reporte_categorias'))
        self.assertEqual(r.status_code, 200)
        t = r.context['totales']
        self.assertEqual(t['productos'], 3)
        self.assertEqual(t['categorias'], 2)
        self.assertEqual(t['stock_total'], 15)
        self.assertEqual(t['agotados'], 1)
        self.assertEqual(t['valor'], 20000)
        herramientas = next(f for f in r.context['filas'] if f['categoria'] == 'Herramientas')
        self.assertEqual(herramientas['cantidad'], 2)
        self.assertEqual(herramientas['agotados'], 1)
        self.assertEqual(herramientas['valor'], 10000)
        self.assertEqual(herramientas['pct_valor'], 50.0)
        self.assertEqual((herramientas['precio_min'], herramientas['precio_max']), (1000, 5000))
        self.assertContains(r, '$20.000')

    def test_stock_critico_filtra_por_umbral_y_categoria(self):
        self.entrar_como_staff()
        r = self.client.get(reverse('reporte_stock_critico'), {'umbral': 5})
        self.assertEqual([p.nombre for p in r.context['productos']], ['Taladro', 'Cable'])
        self.assertEqual(r.context['agotados'], 1)
        self.assertEqual(r.context['a_reponer'], 5 + 0)          # (5-0) + (5-5)
        r = self.client.get(reverse('reporte_stock_critico'), {'umbral': 5, 'categoria': 'Electricidad'})
        self.assertEqual([p.nombre for p in r.context['productos']], ['Cable'])
        self.assertEqual(r.context['pct_catalogo'], 100)

    def test_stock_critico_asigna_estado(self):
        self.entrar_como_staff()
        r = self.client.get(reverse('reporte_stock_critico'), {'umbral': 10})
        estados = {p.nombre: p.estado for p in r.context['productos']}
        self.assertEqual(estados, {'Taladro': 'agotado', 'Cable': 'critico', 'Martillo': 'bajo'})

    def test_umbral_invalido_usa_el_valor_por_defecto(self):
        self.entrar_como_staff()
        r = self.client.get(reverse('reporte_stock_critico'), {'umbral': 'abc'})
        self.assertEqual(r.context['umbral'], 5)

    def test_inventario_top_rangos_y_consultas(self):
        ConsultaCliente.objects.create(nombre='Ana', correo='a@a.cl', mensaje='Precio del martillo?', producto=self.martillo)
        ConsultaCliente.objects.create(nombre='Beto', correo='b@b.cl', mensaje='Tienen taladro?', producto=self.martillo, solucionado=True)
        self.entrar_como_staff()
        r = self.client.get(reverse('reporte_inventario'))
        # Martillo y Cable valen lo mismo ($10.000): el empate se resuelve por nombre
        self.assertEqual([p.nombre for p in r.context['top']][:2], ['Cable', 'Martillo'])
        self.assertEqual([p.valor for p in r.context['top']], [10000, 10000, 0])
        self.assertEqual([x['n'] for x in r.context['rangos']], [2, 1, 0])
        self.assertEqual(r.context['consultas'], {'total': 2, 'pendientes': 1, 'solucionadas': 1})
        self.assertEqual([(p.nombre, p.n) for p in r.context['mas_consultados']], [('Martillo', 2)])

    def test_parcial_devuelve_solo_el_bloque_de_datos(self):
        self.entrar_como_staff()
        for nombre in ('reporte_categorias', 'reporte_stock_critico', 'reporte_inventario'):
            completa = self.client.get(reverse(nombre))
            parcial = self.client.get(reverse(nombre), {'parcial': '1'})
            self.assertContains(completa, 'data-live')
            self.assertContains(completa, '<html')
            self.assertNotContains(parcial, '<html')
            self.assertNotContains(parcial, 'data-live')
            self.assertIn('no-store', parcial['Cache-Control'])

    def test_el_reporte_refleja_cambios_en_la_bd(self):
        """Lo que hace posible el modo en vivo: cada consulta ve el estado actual de la BD."""
        self.entrar_como_staff()
        url = reverse('reporte_categorias')
        self.assertEqual(self.client.get(url, {'parcial': '1'}).context['totales']['stock_total'], 15)
        Producto.objects.filter(pk=self.cable.pk).update(stock=0)
        self.assertEqual(self.client.get(url, {'parcial': '1'}).context['totales']['stock_total'], 10)

    def test_menu_de_staff_incluye_los_tres_reportes(self):
        self.entrar_como_staff()
        r = self.client.get(reverse('home'))
        for nombre in ('reporte_categorias', 'reporte_stock_critico', 'reporte_inventario'):
            self.assertContains(r, reverse(nombre))

