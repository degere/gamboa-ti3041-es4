// McHammer · comportamiento de los carruseles (sin librerías externas)
(function () {
    'use strict';

    // ---- Carrusel principal (banner con diapositivas) ----
    document.querySelectorAll('[data-hero]').forEach(function (hero) {
        var slides = hero.querySelectorAll('.hero-slide');
        var dots = hero.querySelectorAll('.hero-dot');
        var actual = 0;
        var timer = null;
        if (slides.length < 2) { return; }

        function mostrar(i) {
            actual = (i + slides.length) % slides.length;
            slides.forEach(function (s, n) {
                s.classList.toggle('is-active', n === actual);
                s.setAttribute('aria-hidden', n === actual ? 'false' : 'true');
            });
            dots.forEach(function (d, n) { d.classList.toggle('is-active', n === actual); });
        }

        function detener() {
            if (timer) { clearInterval(timer); timer = null; }
        }

        function iniciar() {
            detener();
            timer = setInterval(function () { mostrar(actual + 1); }, 4000);
        }

        hero.querySelector('.hero-btn.prev').addEventListener('click', function () { mostrar(actual - 1); iniciar(); });
        hero.querySelector('.hero-btn.next').addEventListener('click', function () { mostrar(actual + 1); iniciar(); });
        dots.forEach(function (d, n) {
            d.addEventListener('click', function () { mostrar(n); iniciar(); });
        });

        hero.addEventListener('mouseenter', detener);
        hero.addEventListener('mouseleave', iniciar);
        hero.addEventListener('focusin', detener);
        hero.addEventListener('focusout', iniciar);

        mostrar(0);
        iniciar();
    });

    // ---- Carruseles de productos (autoplay + loop, con botones manuales) ----
    document.querySelectorAll('[data-carrusel]').forEach(function (carrusel) {
        var pista = carrusel.querySelector('.carrusel-pista');
        if (!pista) { return; }
        var timer = null;

        function detener() {
            if (timer) { clearInterval(timer); timer = null; }
        }

        function iniciar() {
            detener();
            timer = setInterval(function () {
                // Si llegó al final, vuelve suavemente al primer elemento
                var llegoAlFinal = pista.scrollLeft + pista.clientWidth >= pista.scrollWidth - 1;
                if (llegoAlFinal) {
                    pista.scrollTo({ left: 0, behavior: 'smooth' });
                } else {
                    pista.scrollBy({ left: pista.clientWidth * 0.8, behavior: 'smooth' });
                }
            }, 4000);
        }

        carrusel.querySelectorAll('.carrusel-btn').forEach(function (boton) {
            boton.addEventListener('click', function () {
                var direccion = boton.classList.contains('next') ? 1 : -1;
                pista.scrollBy({ left: direccion * pista.clientWidth * 0.8, behavior: 'smooth' });
            });
        });

        // Pausa el autoplay mientras el usuario interactúa con el carrusel
        carrusel.addEventListener('mouseenter', detener);
        carrusel.addEventListener('mouseleave', iniciar);

        iniciar();
    });
})();


// ---- Reportes en vivo: pide el bloque de datos (?parcial=1) cada pocos segundos ----
(function () {
    'use strict';

    document.querySelectorAll('[data-live]').forEach(function (caja) {
        var destino = caja.querySelector('[data-live-target]');
        var barra = caja.querySelector('.live-bar');
        var estado = caja.querySelector('[data-live-estado]');
        var btnToggle = caja.querySelector('[data-live-toggle]');
        var btnAhora = caja.querySelector('[data-live-refrescar]');
        var cada = (parseInt(caja.getAttribute('data-live'), 10) || 5) * 1000;
        var timer = null;
        var enCurso = false;
        var pausado = false;

        function urlParcial() {
            var u = new URL(window.location.href);
            u.searchParams.set('parcial', '1');
            return u.toString();
        }

        function hora() {
            return new Date().toLocaleTimeString('es-CL');
        }

        function mensaje(texto, clase) {
            estado.textContent = texto;
            barra.classList.toggle('con-error', clase === 'error');
            barra.classList.toggle('en-pausa', clase === 'pausa');
        }

        function actualizar() {
            if (enCurso) { return; }
            enCurso = true;
            fetch(urlParcial(), {
                credentials: 'same-origin',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                cache: 'no-store'
            })
                .then(function (r) {
                    if (r.redirected) { throw new Error('sesion'); }
                    if (!r.ok) { throw new Error('http'); }
                    return r.text();
                })
                .then(function (html) {
                    if (html !== destino.innerHTML) {
                        destino.innerHTML = html;
                        destino.classList.remove('se-actualizo');
                        void destino.offsetWidth;            // reinicia la animación
                        destino.classList.add('se-actualizo');
                    }
                    mensaje('En vivo · actualizado a las ' + hora(), '');
                })
                .catch(function (err) {
                    if (err.message === 'sesion') {
                        detener();
                        mensaje('Tu sesión expiró. Vuelve a iniciar sesión para seguir en vivo.', 'error');
                    } else {
                        mensaje('Sin conexión con el servidor, reintentando…', 'error');
                    }
                })
                .then(function () { enCurso = false; });
        }

        function detener() {
            if (timer) { clearInterval(timer); timer = null; }
        }

        function iniciar() {
            detener();
            timer = setInterval(function () {
                if (!document.hidden) { actualizar(); }       // no consulta si la pestaña está oculta
            }, cada);
        }

        btnToggle.addEventListener('click', function () {
            pausado = !pausado;
            btnToggle.setAttribute('aria-pressed', pausado ? 'true' : 'false');
            btnToggle.textContent = pausado ? '▶ Reanudar' : '⏸ Pausar';
            if (pausado) {
                detener();
                mensaje('En pausa', 'pausa');
            } else {
                mensaje('En vivo', '');
                actualizar();
                iniciar();
            }
        });

        btnAhora.addEventListener('click', actualizar);

        document.addEventListener('visibilitychange', function () {
            if (!document.hidden && !pausado) { actualizar(); }
        });

        mensaje('En vivo · actualizado a las ' + hora(), '');
        iniciar();
    });
})();
