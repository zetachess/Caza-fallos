#!/usr/bin/env python3
"""
CAZA EL FALLO · SECURØ de Madrid
================================
Una tiendecita de práctica, «El Oso y el Madroño», con 5 fallos muy fáciles
de encontrar desde el móvil. Cada fallo da una flag (SECURØ{...}) que se
copia y se pega en el formulario de /reportar.

Solo usa la librería estándar de Python 3. No instala nada, no toca ficheros
y no ejecuta nada del sistema: todo es una simulación dentro de este script.

    python3 lab-caza-el-fallo.py                 # solo tu ordenador
    python3 lab-caza-el-fallo.py --host 0.0.0.0  # para que entren móviles de tu wifi

Atención: con --host 0.0.0.0 cualquiera en tu red puede entrar. Úsalo solo en
el evento y ciérralo al terminar (Ctrl+C).
"""
import argparse
import html
import http.cookies
import secrets
import socket
import threading
import unicodedata
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8094

# ---------------------------------------------------------------- los fallos
FALLOS = {
    1: {
        "flag": "SECURØ{osos_madrid_p4gina_escondida}",
        "titulo": "Una página que no sale en el menú",
        "arreglo": "Lo que no quieres que se vea no se «esconde»: se protege con login. "
                   "Que nadie enlace una página no significa que nadie pueda pedirla.",
    },
    2: {
        "flag": "SECURØ{osos_madrid_pedido_aj3no}",
        "titulo": "El pedido de otra persona",
        "arreglo": "La web debe comprobar que el pedido es TUYO, no solo que existe. "
                   "Cambiar un número en la dirección no debería abrirte la puerta de otro.",
    },
    3: {
        "flag": "SECURØ{osos_madrid_formul4rio_sin_filtro}",
        "titulo": "Un formulario que se lo cree todo",
        "arreglo": "Hay que validar lo que llega: longitud máxima, formato del correo, "
                   "caracteres permitidos. Nunca fiarse de lo que escribe el usuario.",
    },
    4: {
        "flag": "SECURØ{osos_madrid_error_que_habla}",
        "titulo": "Un error que habla demasiado",
        "arreglo": "El mensaje debe ser el mismo en los dos casos: «Usuario o contraseña "
                   "incorrectos». Si dices cuál de los dos falla, estás dando una pista.",
    },
    5: {
        "flag": "SECURØ{osos_madrid_clave_obvia}",
        "titulo": "Usuario y contraseña de lo más obvio",
        "arreglo": "Nada de cuentas de prueba olvidadas ni contraseñas como 1234 o el nombre "
                   "del animal de la casa. Y las notas del equipo no van en la portada.",
    },
}

USUARIOS = {"oso": "madrono", "admin": "1234"}  # la ñ se normaliza al comparar

PEDIDOS = {
    103: ("Lucía R.", "1 tarro de miel de encina", "Dejar en portería, por favor."),
    104: ("Doña Madroña", "2 botellas de licor de madroño",
          "Nota interna de la tienda: " + FALLOS[2]["flag"]),
    105: ("Tú (visitante)", "1 mermelada de madroño", "Sin notas. ¡Que aproveche!"),
    106: ("Pepe G.", "1 peluche de oso", "Es para un regalo, sin factura."),
}

# ---------------------------------------------------------------- progreso
LOCK = threading.Lock()
JUGADORES = {}  # id de jugador -> conjunto de fallos encontrados


def norm(texto):
    """Quita mayúsculas, acentos, ñ y Ø para comparar sin dolor en el móvil."""
    t = texto.strip().casefold().replace("ø", "o").replace("ñ", "n")
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if c.isalnum() or c in "{}_")


def fallo_de_flag(texto):
    n = norm(texto)
    for num, f in FALLOS.items():
        if norm(f["flag"]) in n:
            return num
    return None


# ---------------------------------------------------------------- dibujos
ARTE = """<svg viewBox="0 0 360 240" xmlns="http://www.w3.org/2000/svg" role="img"
 aria-label="Un oso mirando un madroño cargado de frutos rojos">
  <ellipse cx="180" cy="226" rx="170" ry="9" fill="#000" opacity=".25"/>
  <path d="M268 222 C262 190 276 160 266 118 L288 118 C282 160 296 192 292 222 Z" fill="#6B4630"/>
  <path d="M276 150 C250 142 236 128 224 108" stroke="#6B4630" stroke-width="9" fill="none" stroke-linecap="round"/>
  <g>
    <circle cx="278" cy="72" r="58" fill="#2F7A44"/>
    <circle cx="238" cy="88" r="40" fill="#3E8C4F"/>
    <circle cx="318" cy="90" r="38" fill="#3E8C4F"/>
    <circle cx="276" cy="46" r="36" fill="#4E9F5A"/>
    <circle cx="300" cy="64" r="30" fill="#5FB06A"/>
  </g>
  <g fill="#E04848">
    <circle cx="250" cy="70" r="8"/><circle cx="276" cy="96" r="8"/><circle cx="304" cy="52" r="8"/>
    <circle cx="322" cy="92" r="8"/><circle cx="232" cy="104" r="8"/><circle cx="268" cy="44" r="8"/>
  </g>
  <g fill="#F5A04A">
    <circle cx="292" cy="80" r="7"/><circle cx="246" cy="48" r="7"/><circle cx="256" cy="112" r="7"/>
    <circle cx="334" cy="64" r="7"/><circle cx="214" cy="84" r="7"/>
  </g>
  <g fill="#fff" opacity=".55">
    <circle cx="247" cy="67" r="2"/><circle cx="273" cy="93" r="2"/><circle cx="301" cy="49" r="2"/>
    <circle cx="319" cy="89" r="2"/><circle cx="229" cy="101" r="2"/><circle cx="265" cy="41" r="2"/>
  </g>
  <circle cx="76" cy="84" r="24" fill="#7A5236"/><circle cx="76" cy="84" r="12" fill="#C99A6B"/>
  <circle cx="164" cy="84" r="24" fill="#7A5236"/><circle cx="164" cy="84" r="12" fill="#C99A6B"/>
  <circle cx="120" cy="140" r="64" fill="#8B5E3C"/>
  <ellipse cx="120" cy="164" rx="30" ry="24" fill="#E3C39A"/>
  <ellipse cx="120" cy="152" rx="11" ry="8" fill="#2A1A12"/>
  <path d="M120 160 L120 170 M108 176 Q120 184 132 176" stroke="#2A1A12" stroke-width="3" fill="none" stroke-linecap="round"/>
  <circle cx="98" cy="128" r="7" fill="#1B120D"/><circle cx="142" cy="128" r="7" fill="#1B120D"/>
  <circle cx="100" cy="126" r="2.4" fill="#fff"/><circle cx="144" cy="126" r="2.4" fill="#fff"/>
  <path d="M84 112 Q98 104 110 112 M130 112 Q142 104 156 112" stroke="#2A1A12" stroke-width="3" fill="none" stroke-linecap="round"/>
</svg>"""

LOGO = """<svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true">
<path d="M16 8 C14 4 11 3 8 4" stroke="#5FB06A" stroke-width="2.4" fill="none" stroke-linecap="round"/>
<circle cx="16" cy="19" r="10" fill="#D6362B"/><circle cx="12" cy="16" r="2" fill="#fff" opacity=".5"/>
</svg>"""

# ---------------------------------------------------------------- estilos
CSS = """
:root{--bg:#17110E;--card:#221913;--card2:#2B2018;--line:#3A2B20;--txt:#F2E6D8;--mut:#B9A794;
--red:#E04848;--grn:#5FB06A;--amb:#F5A04A;--tan:#E3C39A}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:17px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--amb)}
header{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid var(--line);background:#120D0B}
header b{font-size:18px;letter-spacing:.5px}
header small{color:var(--mut);display:block;font-size:12px;letter-spacing:1.5px}
nav{display:flex;flex-wrap:wrap;gap:8px;padding:10px 16px;background:#1B1410;border-bottom:1px solid var(--line)}
nav a{padding:10px 14px;border-radius:999px;background:var(--card2);color:var(--txt);text-decoration:none;font-size:15px;min-height:44px;display:inline-flex;align-items:center}
nav a.on{background:var(--red);color:#fff}
main{max-width:720px;margin:0 auto;padding:18px 16px 40px}
h1{font-size:28px;line-height:1.2;margin:8px 0 6px}
h2{font-size:20px;margin:26px 0 8px;color:var(--tan)}
p{margin:8px 0}
.mut{color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:14px 0}
.grid{display:grid;gap:12px;grid-template-columns:1fr 1fr}
@media(max-width:420px){.grid{grid-template-columns:1fr}}
.prod{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}
.prod b{display:block;margin-bottom:4px}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;background:var(--card2);color:var(--tan);font-size:13px}
label{display:block;margin:12px 0 4px;font-size:15px;color:var(--tan)}
input,textarea{width:100%;padding:13px 14px;font-size:17px;border-radius:10px;border:1px solid var(--line);background:#120D0B;color:var(--txt);min-height:48px}
textarea{min-height:96px}
button,.btn{display:inline-flex;align-items:center;justify-content:center;margin-top:14px;padding:13px 22px;min-height:48px;font-size:17px;font-weight:700;border:0;border-radius:12px;background:var(--red);color:#fff;text-decoration:none;cursor:pointer;width:100%}
.flag{display:block;padding:14px;border-radius:12px;background:#0E1F12;border:1px dashed var(--grn);color:#9BE8A8;font:700 16px/1.4 ui-monospace,Menlo,Consolas,monospace;word-break:break-all;user-select:all;margin:10px 0}
.err{background:#2A1210;border:1px solid #7A2A22;color:#FFB4A8;border-radius:12px;padding:12px 14px;margin:12px 0}
.ok{background:#0E1F12;border:1px solid #2F7A44;color:#BFF0C8;border-radius:12px;padding:12px 14px;margin:12px 0}
.hack{text-align:center;padding:22px 16px;border-radius:16px;background:linear-gradient(160deg,#3A0F0C,#1F0A08);border:2px solid var(--red);margin:14px 0}
.hack h2{color:#fff;font-size:28px;margin:0 0 6px}
.steps{display:flex;gap:8px;margin:14px 0}
.steps span{flex:1;text-align:center;padding:10px 0;border-radius:10px;background:var(--card2);color:var(--mut);font-weight:700}
.steps span.on{background:var(--grn);color:#0B1A0F}
.arte{max-width:420px;margin:0 auto}
footer{max-width:720px;margin:0 auto;padding:0 16px 30px;color:var(--mut);font-size:13px}
.nota{border:1px dashed var(--line);border-radius:10px;padding:10px 12px;font-size:14px;color:var(--mut)}
.nota code{color:var(--tan)}
"""

NAV = [("/", "Tienda"), ("/pedido?pedido=105", "Mi pedido"), ("/contacto", "Contacto"),
       ("/entrar", "Entrar"), ("/pistas", "Pistas"), ("/reportar", "Reportar")]


def pagina(titulo, cuerpo, activo="", extra_footer=""):
    enlaces = "".join(
        '<a href="%s"%s>%s</a>' % (h, ' class="on"' if h.split("?")[0] == activo else "", t)
        for h, t in NAV)
    return ("<!doctype html><html lang='es'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>%s · El Oso y el Madroño</title><style>%s</style></head><body>"
            "<header>%s<div><b>El Oso y el Madroño</b><small>SECURØ DE MADRID · LAB DE PRÁCTICA</small></div></header>"
            "<nav>%s</nav><main>%s</main><footer>%s</footer></body></html>"
            % (html.escape(titulo), CSS, LOGO, enlaces, cuerpo, extra_footer))


def e(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- páginas
def p_inicio():
    cuerpo = (
        "<div class='arte'>" + ARTE + "</div>"
        "<h1>El Oso y el Madroño</h1>"
        "<p class='mut'>Mieles, mermeladas y licor de madroño, como manda el escudo de Madrid.</p>"
        "<div class='grid'>"
        "<div class='prod'><b>Miel de encina</b><span class='pill'>6,50 €</span></div>"
        "<div class='prod'><b>Mermelada de madroño</b><span class='pill'>4,90 €</span></div>"
        "<div class='prod'><b>Licor de madroño</b><span class='pill'>14,00 €</span></div>"
        "<div class='prod'><b>Peluche de oso</b><span class='pill'>12,00 €</span></div>"
        "</div>"
        "<div class='card'><b>¿Eres de los que cazan fallos?</b>"
        "<p class='mut'>Esta web está hecha a propósito con fallos. Encuentra los 5, "
        "copia la flag de cada uno y repórtala.</p>"
        "<a class='btn' href='/pistas'>Ver las 5 pistas</a></div>")
    nota = ("<div class='nota'>Nota del equipo: cuenta de pruebas para la tienda → "
            "usuario <code>oso</code> · contraseña <code>madroño</code>. "
            "(Acuérdate de borrar esto antes de abrir al público.)</div>")
    return pagina("Inicio", cuerpo, "/", nota)


def p_pistas():
    pistas = [
        ("Busca lo escondido", "Las webs tienen páginas que no salen en el menú. Prueba a añadir <code>/admin</code> o <code>/pruebas</code> al final de la dirección."),
        ("Juega con la dirección", "Si pone <code>pedido=105</code>, cámbialo a 104. ¿Ves el pedido de otra persona? Fallo encontrado."),
        ("Escribe cosas raras en los formularios", "Un nombre larguísimo, emojis o un correo sin @. Si la web lo acepta sin quejarse, algo falla."),
        ("Lee bien los errores", "Si al equivocarte te dice «este usuario existe pero la contraseña no», te está dando pistas que no debería."),
        ("Prueba lo obvio", "Usuario «admin» y contraseña «1234». Sorprende cuántas veces funciona. Y mira bien la portada, abajo del todo."),
    ]
    items = "".join(
        "<div class='card'><span class='pill'>Pista %d</span><h2 style='margin-top:8px'>%s</h2><p class='mut'>%s</p></div>"
        % (i + 1, t, d) for i, (t, d) in enumerate(pistas))
    cuerpo = ("<h1>Las 5 pistas del investigador</h1>"
              "<p class='mut'>Todo desde el móvil, Android o iPhone.</p>" + items +
              "<div class='card' style='border-color:#7A2A22'><b>Regla de oro</b>"
              "<p>Solo en sistemas donde tienes permiso, como esta web de práctica. "
              "En una web real, sin permiso, es ilegal.</p></div>")
    return pagina("Pistas", cuerpo, "/pistas")


def p_pedido(valor):
    try:
        num = int(valor)
    except (TypeError, ValueError):
        num = None
    if num in PEDIDOS:
        quien, que, nota = PEDIDOS[num]
        cuerpo = ("<h1>Pedido %d</h1><div class='card'>"
                  "<p><span class='mut'>Cliente:</span> <b>%s</b></p>"
                  "<p><span class='mut'>Producto:</span> %s</p>"
                  "<p><span class='mut'>Notas:</span> %s</p></div>"
                  "<p class='mut'>Mira la dirección de arriba: ¿qué pasaría si cambias el número?</p>"
                  % (num, e(quien), e(que), e(nota)))
    else:
        cuerpo = "<h1>Pedido no encontrado</h1><p class='mut'>Ese pedido no existe.</p>"
    return pagina("Mi pedido", cuerpo, "/pedido")


def p_contacto(msg=""):
    cuerpo = ("<h1>Contacto</h1><p class='mut'>Cuéntale algo al oso.</p>" + msg +
              "<form method='post' action='/contacto' class='card'>"
              "<label>Tu nombre</label><input name='nombre' autocomplete='off'>"
              "<label>Tu correo</label><input name='correo' autocomplete='off'>"
              "<label>Mensaje</label><textarea name='mensaje'></textarea>"
              "<button>Enviar</button></form>")
    return pagina("Contacto", cuerpo, "/contacto")


def hay_emoji(s):
    return any(ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF for c in s)


def r_contacto(nombre, correo, mensaje):
    raro = len(nombre) > 40 or "@" not in correo or hay_emoji(nombre + correo + mensaje)
    if raro:
        msg = ("<div class='ok'><b>¡Mensaje enviado!</b> Nuestro formulario lo ha aceptado "
               "sin quejarse, aunque nombre o correo no tenían sentido. Eso es un fallo."
               "<span class='flag'>%s</span></div>" % e(FALLOS[3]["flag"]))
    else:
        msg = ("<div class='ok'>¡Gracias, %s! El oso te contestará pronto. "
               "(Pista: ¿y si escribes algo raro?)</div>" % e(nombre or "amigo"))
    return p_contacto(msg)


def p_entrar(msg=""):
    cuerpo = ("<h1>Entrar</h1>" + msg +
              "<form method='post' action='/entrar' class='card'>"
              "<label>Usuario</label><input name='usuario' autocomplete='off' autocapitalize='off'>"
              "<label>Contraseña</label><input name='clave' type='password' autocomplete='off'>"
              "<button>Entrar</button></form>")
    return pagina("Entrar", cuerpo, "/entrar")


def r_entrar(usuario, clave):
    u = usuario.strip().casefold()
    if u not in USUARIOS:
        return p_entrar("<div class='err'>Ese usuario no existe.</div>")
    if norm(clave) != USUARIOS[u]:
        return p_entrar("<div class='err'>El usuario <b>%s</b> existe, pero la contraseña no es correcta."
                        "<br><small>Código de error interno: %s</small></div>"
                        % (e(u), e(FALLOS[4]["flag"])))
    cuerpo = ("<h1>Hola, %s</h1><div class='ok'>Has entrado en tu cuenta. "
              "Con esa contraseña, cualquiera podía.<span class='flag'>%s</span></div>"
              "<p class='mut'>Copia la flag y repórtala en <a href='/reportar'>Reportar</a>.</p>"
              % (e(u), e(FALLOS[5]["flag"])))
    return pagina("Mi cuenta", cuerpo, "/entrar")


def p_admin():
    cuerpo = ("<h1>Panel del oso mayor</h1>"
              "<div class='ok'>Esta página no sale en ningún menú, pero estaba ahí, esperando. "
              "Alguien la dejó sin proteger.<span class='flag'>%s</span></div>"
              "<p class='mut'>Copia la flag y repórtala en <a href='/reportar'>Reportar</a>.</p>"
              % e(FALLOS[1]["flag"]))
    return pagina("Panel", cuerpo)


def barra(encontrados):
    return "<div class='steps'>" + "".join(
        "<span class='%s'>%d</span>" % ("on" if n in encontrados else "", n) for n in FALLOS) + "</div>"


def p_reportar(encontrados, resultado=""):
    cuerpo = ("<h1>Reportar un fallo</h1>"
              "<p class='mut'>Pega aquí la flag que has encontrado. Empieza por <b>SECURØ{</b>.</p>"
              + barra(encontrados) + resultado +
              "<form method='post' action='/reportar' class='card'>"
              "<label>Tu flag</label><input name='clave' autocomplete='off' autocapitalize='off' "
              "placeholder='SECURØ{...}'><button>Reportar</button></form>"
              "<p class='mut'>Llevas <b>%d de 5</b> fallos.</p>" % len(encontrados))
    return pagina("Reportar", cuerpo, "/reportar")


def r_reportar(jugador, texto):
    num = fallo_de_flag(texto)
    if num is None:
        res = ("<div class='err'><b>Esa clave no es de esta web.</b> "
               "Tiene que empezar por SECURØ{ y haberla sacado de un fallo. Sigue buscando.</div>")
        with LOCK:
            return p_reportar(set(JUGADORES.get(jugador, ())), res)
    with LOCK:
        conjunto = JUGADORES.setdefault(jugador, set())
        nuevo = num not in conjunto
        conjunto.add(num)
        encontrados = set(conjunto)
    if nuevo:
        print("  [jugador %s] ha encontrado el fallo %d (%d/5)" % (jugador[:6], num, len(encontrados)))
    f = FALLOS[num]
    if len(encontrados) == len(FALLOS):
        res = ("<div class='hack'><h2>¡Has hackeado la web entera!</h2>"
               "<p>Los 5 fallos son tuyos. Ya piensas como un investigador de seguridad.</p></div>")
    else:
        res = ("<div class='hack'><h2>¡WEB HACKEADA!</h2><p>Fallo %d de 5: <b>%s</b></p></div>"
               % (num, e(f["titulo"])))
    res += ("<div class='card'><b>Cómo se arregla</b><p class='mut'>%s</p></div>" % e(f["arreglo"]))
    return p_reportar(encontrados, res)


def p_marcador():
    with LOCK:
        total = len(JUGADORES)
        por = {n: sum(1 for c in JUGADORES.values() if n in c) for n in FALLOS}
        completos = sum(1 for c in JUGADORES.values() if len(c) == len(FALLOS))
    filas = "".join("<div class='card'>Fallo %d · %s<br><b>%d jugadores</b></div>"
                    % (n, e(FALLOS[n]["titulo"]), por[n]) for n in FALLOS)
    cuerpo = ("<h1>Marcador del evento</h1><p class='mut'>Jugadores que han reportado algo: "
              "<b>%d</b> · con los 5 fallos: <b>%d</b></p>%s" % (total, completos, filas))
    return pagina("Marcador", cuerpo)


def p_404():
    cuerpo = ("<div class='arte'>" + ARTE + "</div><h1>Aquí no hay madroños</h1>"
              "<p class='mut'>El oso ha buscado por todas partes y esta página no existe. "
              "O sí, pero está en otra dirección.</p>")
    return pagina("No encontrada", cuerpo)


# ---------------------------------------------------------------- servidor
class H(BaseHTTPRequestHandler):
    server_version = "OsoMadrono/1.0"

    def log_message(self, *a):
        pass

    def jugador(self):
        c = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
        if "jugador" in c and len(c["jugador"].value) == 16:
            return c["jugador"].value, False
        return secrets.token_hex(8), True

    def enviar(self, codigo, cuerpo, jugador=None, nuevo=False):
        datos = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        if nuevo and jugador:
            self.send_header("Set-Cookie", "jugador=%s; Path=/; Max-Age=86400; SameSite=Lax" % jugador)
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        jug, nuevo = self.jugador()
        u = urllib.parse.urlsplit(self.path)
        ruta = u.path.rstrip("/") or "/"
        q = urllib.parse.parse_qs(u.query)
        if ruta == "/":
            cuerpo, cod = p_inicio(), 200
        elif ruta == "/pistas":
            cuerpo, cod = p_pistas(), 200
        elif ruta == "/pedido":
            cuerpo, cod = p_pedido(q.get("pedido", ["105"])[0]), 200
        elif ruta == "/contacto":
            cuerpo, cod = p_contacto(), 200
        elif ruta == "/entrar":
            cuerpo, cod = p_entrar(), 200
        elif ruta == "/reportar":
            with LOCK:
                cuerpo, cod = p_reportar(set(JUGADORES.get(jug, ()))), 200
        elif ruta in ("/admin", "/pruebas"):
            cuerpo, cod = p_admin(), 200
        elif ruta == "/marcador":
            cuerpo, cod = p_marcador(), 200
        else:
            cuerpo, cod = p_404(), 404
        self.enviar(cod, cuerpo, jug, nuevo)

    def do_POST(self):
        jug, nuevo = self.jugador()
        n = min(int(self.headers.get("Content-Length") or 0), 20000)
        campos = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        g = lambda k: campos.get(k, [""])[0]
        ruta = urllib.parse.urlsplit(self.path).path.rstrip("/")
        if ruta == "/contacto":
            cuerpo = r_contacto(g("nombre"), g("correo"), g("mensaje"))
        elif ruta == "/entrar":
            cuerpo = r_entrar(g("usuario"), g("clave"))
        elif ruta == "/reportar":
            cuerpo = r_reportar(jug, g("clave"))
        else:
            return self.enviar(404, p_404(), jug, nuevo)
        self.enviar(200, cuerpo, jug, nuevo)


def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "TU-IP"


def main():
    ap = argparse.ArgumentParser(description="Caza el fallo · SECURØ de Madrid")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), H)
    print("\n  CAZA EL FALLO · SECURØ de Madrid")
    print("  ---------------------------------")
    print("  En este ordenador:  http://127.0.0.1:%d" % a.port)
    if a.host == "0.0.0.0":
        url = "http://%s:%d" % (ip_local(), a.port)
        print("  Desde los móviles:  %s   (misma wifi)" % url)
        print("  Para el QR:         qrencode -t ansiutf8 %s" % url)
        print("  OJO: cualquiera en tu red puede entrar. Ciérralo al acabar.")
    print("  Marcador (para ti): /marcador")
    print("  Parar: Ctrl+C\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Cerrado. Hasta la próxima.")


if __name__ == "__main__":
    main()
