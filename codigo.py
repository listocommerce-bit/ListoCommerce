
import time
import numpy as np
from vpython import canvas, box, vector, color, wtext, slider, button, menu, rate, sleep

# ==============================================================================
# 1. ESTADO GLOBAL DEL EXPERIMENTO (se actualiza dinámicamente con los controles)
# ==============================================================================
estado = {
    "m1": 0.50,
    "m2": 0.50,
    "v1i": 0.80,
    "tipo": "inelastica",   # "inelastica" o "elastica"
    "corriendo": False,
}

ancho_pista = 2.4
largo_carrito = 0.20
alto_carrito = 0.10
ancho_carrito = 0.15
FPS_OBJETIVO = 60      # fotogramas por segundo que se le pide al navegador
DT_MAX = 0.05           # tope de seguridad para evitar saltos si el navegador se traba

POS_C1_X = -0.7
POS_C2_X = 0.0

# 2. ESCENA 3D

scene = canvas(title="<b>Simulador de Conservación del Momentum (Práctica 2 - Lab Física II)</b>",
               width=950, height=450, center=vector(0, 0.15, 0), background=color.gray(0.12))

pista = box(pos=vector(0, -0.02, 0), size=vector(ancho_pista, 0.04, 0.3), color=color.gray(0.5))

# Marcas de la regla cada 10 cm
for x in np.arange(-ancho_pista / 2, ancho_pista / 2 + 0.1, 0.1):
    box(pos=vector(x, 0.001, 0.14), size=vector(0.002, 0.005, 0.02), color=color.white)

c1 = box(pos=vector(POS_C1_X, alto_carrito / 2, 0),
         size=vector(largo_carrito, alto_carrito, ancho_carrito), color=color.cyan)

c2 = box(pos=vector(POS_C2_X, alto_carrito / 2, 0),
         size=vector(largo_carrito, alto_carrito, ancho_carrito), color=color.orange)

# 3. PANEL DE CONTROLES (debajo de la escena)

scene.append_to_caption(
    "\n\n<div style='font-family:Segoe UI,Arial,sans-serif;font-size:16px;"
    "font-weight:bold;color:#e2e8f0;margin-bottom:8px;'>"
    "⚙️ Parámetros del experimento</div>\n"
)

scene.append_to_caption("<b>Masa Carrito 1 (m1):</b> ")
wm1 = wtext(text=f"{estado['m1']:.2f} kg")


def set_m1(s):
    estado["m1"] = s.value
    wm1.text = f"{s.value:.2f} kg"


slider(min=0.10, max=2.00, value=estado["m1"], length=300, bind=set_m1, right=15)
scene.append_to_caption("\n\n")

scene.append_to_caption("<b>Masa Carrito 2 (m2):</b> ")
wm2 = wtext(text=f"{estado['m2']:.2f} kg")


def set_m2(s):
    estado["m2"] = s.value
    wm2.text = f"{s.value:.2f} kg"


slider(min=0.10, max=2.00, value=estado["m2"], length=300, bind=set_m2, right=15)
scene.append_to_caption("\n\n")

scene.append_to_caption("<b>Velocidad inicial Carrito 1 (v1i):</b> ")
wv1i = wtext(text=f"{estado['v1i']:.2f} m/s")


def set_v1i(s):
    estado["v1i"] = s.value
    wv1i.text = f"{s.value:.2f} m/s"


slider(min=0.10, max=2.00, value=estado["v1i"], length=300, bind=set_v1i, right=15)
scene.append_to_caption("\n\n")

scene.append_to_caption("<b>Tipo de colisión:</b> ")


def set_tipo(m):
    estado["tipo"] = "inelastica" if m.index == 0 else "elastica"


menu(choices=["Inelástica (Velcro-Velcro)", "Elástica (Velcro-imán)"], index=0, bind=set_tipo)
scene.append_to_caption("\n\n")

boton_iniciar = button(text="▶ Iniciar Simulación", bind=lambda b: iniciar_simulacion())
scene.append_to_caption("   ")
boton_reset = button(text="⟲ Reiniciar posiciones", bind=lambda b: reiniciar())

scene.append_to_caption("\n")
resultado_label = wtext(text="")



# 4. CÁLCULOS FÍSICOS Y PRESENTACIÓN DE RESULTADOS

def calcular_teorico(m1, m2, v1i, tipo):
    v2i = 0.0
    pi = m1 * v1i + m2 * v2i

    if tipo == "inelastica":
        # Colisión inelástica: los carritos quedan unidos (vf1 = vf2 = vf)
        v1f = (m1 * v1i + m2 * v2i) / (m1 + m2)
        v2f = v1f
    else:
        # Colisión elástica: se conservan momentum y energía cinética
        v1f = ((m1 - m2) / (m1 + m2)) * v1i + ((2 * m2) / (m1 + m2)) * v2i
        v2f = ((2 * m1) / (m1 + m2)) * v1i + ((m2 - m1) / (m1 + m2)) * v2i

    pf = m1 * v1f + m2 * v2f
    return pi, pf, v1f, v2f


MENSAJE_ESPERA = """
<div style='font-family:Segoe UI,Arial,sans-serif;margin-top:14px;padding:14px 18px;
background:#1e2a38;border:1px dashed #3a4a5c;border-radius:10px;max-width:820px;
color:#a0aec0;font-style:italic;'>
Ajusta los parámetros arriba y presiona <b style='color:#4fd1c5;'>▶ Iniciar Simulación</b>
para calcular y ver los resultados del experimento.
</div>
"""


def mostrar_espera():
    resultado_label.text = MENSAJE_ESPERA


def mostrar_simulando():
    resultado_label.text = """
<div style='font-family:Segoe UI,Arial,sans-serif;margin-top:14px;padding:14px 18px;
background:#1e2a38;border:1px solid #3a4a5c;border-radius:10px;max-width:820px;
color:#ecc94b;'>
⏳ <b>Simulando...</b> espera a que termine la animación para ver los resultados.
</div>
"""


def mostrar_resultados(m1, m2, v1i, tipo, v1f, v2f, pi, pf):
    tipo_texto = "Inelástica (los carritos quedan unidos)" if tipo == "inelastica" \
        else "Elástica (los carritos rebotan)"
    icono_tipo = "🟣" if tipo == "inelastica" else "⚡"

    delta_p = abs(pf - pi)
    if delta_p < 1e-3:
        estado_bg, estado_color, estado_txt = "#1c4532", "#68d391", "✓ Momentum conservado (p_i ≈ p_f)"
    else:
        estado_bg, estado_color, estado_txt = "#4a1c1c", "#fc8181", f"⚠ Diferencia Δp = {delta_p:.3f} kg·m/s"

    resultado_label.text = f"""
<div style='font-family:Segoe UI,Arial,sans-serif;margin-top:14px;padding:16px 20px;
background:#1e2a38;border:1px solid #3a4a5c;border-radius:10px;max-width:820px;color:#e2e8f0;'>

  <div style='font-size:16px;font-weight:bold;color:#4fd1c5;margin-bottom:10px;'>
    {icono_tipo} Resultados de la simulación &mdash; Colisión {tipo_texto}
  </div>

  <table style='border-collapse:collapse;width:100%;font-size:14px;'>
    <tr style='background:#2d3f52;color:#e2e8f0;'>
      <th style='padding:8px;text-align:left;border:1px solid #3a4a5c;'>Cantidad</th>
      <th style='padding:8px;text-align:left;border:1px solid #3a4a5c;'>Carrito 1</th>
      <th style='padding:8px;text-align:left;border:1px solid #3a4a5c;'>Carrito 2</th>
    </tr>
    <tr>
      <td style='padding:8px;border:1px solid #3a4a5c;'>Masa</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>{m1:.2f} kg</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>{m2:.2f} kg</td>
    </tr>
    <tr style='background:#243447;'>
      <td style='padding:8px;border:1px solid #3a4a5c;'>Velocidad inicial</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>{v1i:.2f} m/s</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>0.00 m/s</td>
    </tr>
    <tr>
      <td style='padding:8px;border:1px solid #3a4a5c;'>Velocidad final</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>{v1f:.3f} m/s</td>
      <td style='padding:8px;border:1px solid #3a4a5c;'>{v2f:.3f} m/s</td>
    </tr>
  </table>

  <div style='margin-top:12px;display:flex;gap:36px;flex-wrap:wrap;'>
    <div><span style='color:#a0aec0;'>Momentum inicial p_i:</span>
      <b style='color:#4fd1c5;'>{pi:.3f} kg·m/s</b></div>
    <div><span style='color:#a0aec0;'>Momentum final p_f:</span>
      <b style='color:#4fd1c5;'>{pf:.3f} kg·m/s</b></div>
  </div>

  <div style='margin-top:10px;padding:8px 12px;background:{estado_bg};color:{estado_color};
  border-radius:6px;display:inline-block;font-weight:bold;'>
    {estado_txt}
  </div>
</div>
"""



# 5. SIMULACIÓN

def reiniciar():
    if estado["corriendo"]:
        return
    c1.pos = vector(POS_C1_X, alto_carrito / 2, 0)
    c2.pos = vector(POS_C2_X, alto_carrito / 2, 0)
    c1.color = color.cyan
    c2.color = color.orange
    boton_iniciar.text = "▶ Iniciar Simulación"
    mostrar_espera()


def iniciar_simulacion():
    if estado["corriendo"]:
        return
    estado["corriendo"] = True
    reiniciar()
    mostrar_simulando()

    # Se capturan los parámetros AL MOMENTO DE INICIAR, así los resultados
    # finales corresponden exactamente a esta corrida de la simulación.
    m1, m2 = estado["m1"], estado["m2"]
    v1i = estado["v1i"]
    tipo = estado["tipo"]
    pi, pf, v1f_val, v2f_val = calcular_teorico(m1, m2, v1i, tipo)

    v1 = vector(v1i, 0, 0)
    v2 = vector(0, 0, 0)
    choque_ocurrido = False
    t = 0.0
    t_max = 20.0
    limite = ancho_pista / 2 - 0.1

    sleep(0.5)
    t_reloj_anterior = time.perf_counter()

    while t < t_max:
        rate(FPS_OBJETIVO)

        # dt real transcurrido desde el fotograma anterior: así el movimiento
        # se reproduce a velocidad real (1x) sin importar si el navegador
        # entrega 60, 40 o 20 fps. Con un dt fijo asumiendo 200 fps (que casi
        # ningún navegador sostiene), el carrito avanzaba menos de lo debido
        # en cada fotograma real y por eso se veía en cámara lenta.
        t_reloj_actual = time.perf_counter()
        dt = min(t_reloj_actual - t_reloj_anterior, DT_MAX)
        t_reloj_anterior = t_reloj_actual

        c1.pos += v1 * dt
        c2.pos += v2 * dt
        t += dt

        if not choque_ocurrido:
            distancia = c2.pos.x - c1.pos.x
            if distancia <= largo_carrito:
                choque_ocurrido = True
                v1 = vector(v1f_val, 0, 0)
                v2 = vector(v2f_val, 0, 0)
                if tipo == "inelastica":
                    c1.color = color.purple
                    c2.color = color.purple

        # Fin de la animación: algún carrito sale de los límites de la pista
        if (c1.pos.x > limite or c1.pos.x < -limite or
                c2.pos.x > limite or c2.pos.x < -limite):
            break

    # Los resultados se muestran SOLO al terminar la simulación
    mostrar_resultados(m1, m2, v1i, tipo, v1f_val, v2f_val, pi, pf)
    estado["corriendo"] = False
    boton_iniciar.text = "▶ Ejecutar de nuevo"



# 6. INICIALIZACIÓN DEL PANEL

mostrar_espera()


# 7. BUCLE PRINCIPAL (mantiene la ventana/pestaña abierta esperando tus clics)

# Sin esto, el script termina apenas se dibuja la escena y la pestaña del
# navegador se cierra/desconecta antes de que puedas usar los controles.
while True:
    rate(30)

# 7. BUCLE PRINCIPAL (mantiene la ventana/pestaña abierta esperando tus clics)

# Sin esto, el script termina apenas se dibuja la escena y la pestaña del
# navegador se cierra/desconecta antes de que puedas usar los controles.
while True:
    rate(30)