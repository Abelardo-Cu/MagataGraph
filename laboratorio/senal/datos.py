"""Modelo de la instantánea didáctica PID y sus tres lecturas.

Los números se calculan aquí; el visor no inventa valores. La planta es un
modelo discreto mínimo para contar la historia del lazo, no un simulador de
robótica para sintonizar hardware real.
"""
from __future__ import annotations

from copy import deepcopy

VERSION = "0.6.0"
K = 184
DT = 0.010
KP = 420.0
KI = 900.0
KD = 14.0
IMAX = 35.0
UMAX = 100.0
KT = 0.00048

THETA_REF = 0.000
THETA = 0.052
THETA_PREV = 0.046
I_PREV = 12.000

E = THETA - THETA_REF
P = KP * E
D_E = E - THETA_PREV
I_SIN_LIMITE = I_PREV + KI * E * DT
I = max(-IMAX, min(IMAX, I_SIN_LIMITE))
D = KD * (D_E / DT)
U_RAW = P + I + D
U_SAT = max(-UMAX, min(UMAX, U_RAW))
TAU = KT * U_SAT
THETA_NEXT = 0.047

VBAT = 12.4
BETA = -0.012

CYAN = "#6aabf8"
VIOLET = "#b49bea"
PINK = "#e78bb0"
LIME = "#8acb8f"
AMBER = "#d6ad72"
CORAL = "#e49a7f"
TEAL = "#73c7c0"
BLUE = "#8fa9ff"
RED = "#e06c75"


def num(value: float, decimals: int = 3) -> str:
    return f"{value:+.{decimals}f}"


def payload(symbol, value, kind, meaning, raw, equation="", short=None):
    return {
        "symbol": symbol,
        "value": value,
        "kind": kind,
        "meaning": meaning,
        "equation": equation,
        "short": short or symbol,
        "raw": raw,
    }


def node(**kw):
    return kw


def edge(frm, to, color, duration, payload_, label=None, via=None, from_port=None, to_port=None, executed=True, **extra):
    return {
        "from": frm,
        "to": to,
        "color": color,
        "duration": duration,
        "payload": payload_,
        "label": label or payload_["short"],
        "via": via or [],
        "from_port": from_port,
        "to_port": to_port,
        "executed": executed,
        **extra,
    }


# ---------------------------------------------------------------------------
# Carga útil: el contrato de cada cable
# ---------------------------------------------------------------------------
P_RAW_IMU = payload(
    "m", "aᵧ=+0.094 g · a_z=+0.994 g · ωₓ=−0.008 rad/s", "vector de medición",
    "La muestra cruda del sensor: aceleración específica en dos ejes y velocidad angular en el eje de balanceo.",
    {"muestra": "m[k]", "a_y_g": 0.094, "a_z_g": 0.994, "omega_x_rad_s": -0.008, "t_s": round(K * DT, 2)},
    "mₖ = [aᵧ, a_z, ωₓ]ᵀ", "mₖ",
)
P_THETA = payload(
    "θₖ", "+0.052 rad", "ángulo · coma flotante", "Inclinación estimada respecto a la vertical; positiva si el robot cae hacia adelante.",
    {"simbolo": "theta_k", "valor_rad": THETA, "aprox_deg": round(THETA * 57.29577951, 2), "unidad": "rad", "k": K},
    "θₖ = 0.98(θₖ₋₁ + ωₓΔt) + 0.02·atan2(aᵧ, a_z)", "θₖ",
)
P_THETA_REF = payload(
    "θ_ref", "0.000 rad", "constante de referencia", "El ángulo que se quiere mantener: vertical perfecta en este ejemplo.",
    {"simbolo": "theta_ref", "valor_rad": THETA_REF, "unidad": "rad", "tipo": "constante"},
    "θ_ref = 0.000 rad", "θ_ref",
)
P_E = payload(
    "eₖ", "+0.052 rad", "error angular · coma flotante", "Cuánto se aparta la inclinación medida de la referencia. El signo conserva el lado hacia el que hay que corregir.",
    {"simbolo": "e_k", "valor_rad": E, "unidad": "rad", "signo": "+ = inclinación adelante", "k": K},
    "eₖ = θₖ − θ_ref", "eₖ",
)
P_KP = payload(
    "Kₚ", "420 %/rad", "ganancia · constante", "Cuántos por ciento de orden motriz añade cada radián de error actual.",
    {"simbolo": "Kp", "valor": KP, "unidad": "%/rad", "tipo": "constante"},
    "Kₚ = 420 %/rad",
)
P_KI = payload(
    "Kᵢ", "900 %/(rad·s)", "ganancia · constante", "Cuánto pesa cada radián de error por cada segundo que permanece acumulado.",
    {"simbolo": "Ki", "valor": KI, "unidad": "%/(rad*s)", "tipo": "constante"},
    "Kᵢ = 900 %/(rad·s)",
)
P_KD = payload(
    "K_d", "14 %·s/rad", "ganancia · constante", "Cuánto anticipa el control por cada radián por segundo de cambio del error.",
    {"simbolo": "Kd", "valor": KD, "unidad": "%*s/rad", "tipo": "constante"},
    "K_d = 14 %·s/rad",
)
P_U_RAW = payload(
    "u_raw", f"{num(U_RAW)} %", "orden de control · coma flotante", "Resultado sin recortar del PID: magnitud y signo antes de comprobar los límites del actuador.",
    {"simbolo": "u_raw", "valor_pct": round(U_RAW, 3), "unidad": "%", "signo": "+ = empujar adelante", "k": K},
    "u_raw,k = Pₖ + Iₖ + Dₖ", "u_raw",
)
P_U_SAT = payload(
    "u_sat", f"{num(U_SAT)} %", "orden limitada · coma flotante", "La misma orden después de saturar a ±100 %. En este ciclo no hubo recorte.",
    {"simbolo": "u_sat", "valor_pct": round(U_SAT, 3), "unidad": "%", "limites": [-UMAX, UMAX], "recortado": False, "k": K},
    "u_sat,k = clip(u_raw,k, −100 %, +100 %)", "u_sat",
)
P_TAU = payload(
    "τₖ", f"{num(TAU, 5)} N·m", "par motor · coma flotante", "Torque equivalente que el puente H pide al motor para este ciclo; positivo significa empuje hacia adelante.",
    {"simbolo": "tau_k", "valor_nm": round(TAU, 8), "unidad": "N·m", "Kt_nm_por_pct": KT, "k": K},
    "τₖ = Kₜ·u_sat,k", "τₖ",
)
P_THETA_NEXT = payload(
    "θₖ₊₁", "+0.047 rad", "retroalimentación · predicción", "Inclinación estimada en la siguiente muestra. El IMU la volverá a medir; aquí se ilustra el cierre del lazo.",
    {"simbolo": "theta_next", "valor_rad": THETA_NEXT, "unidad": "rad", "modelo": "planta didáctica", "k_mas_1": K + 1},
    "θₖ₊₁ ← θₖ + ωₖ₊₁·Δt", "θₖ₊₁",
)

# Carga útil del PID desarrollado
P_EPREV = payload(
    "eₖ₋₁", f"{num(THETA_PREV)} rad", "estado · coma flotante", "Error guardado en la muestra anterior; permite medir cuánto cambió el error.",
    {"simbolo": "e_prev", "valor_rad": THETA_PREV, "unidad": "rad", "k_menos_1": K - 1}, "eₖ₋₁ = +0.046 rad", "eₖ₋₁",
)
P_IPREV = payload(
    "Iₖ₋₁", f"{num(I_PREV)} %", "estado · coma flotante", "Área acumulada de error hasta el ciclo anterior, ya escalada por Kᵢ.",
    {"simbolo": "I_prev", "valor_pct": round(I_PREV, 3), "unidad": "%", "k_menos_1": K - 1}, "Iₖ₋₁ = +12.000 %", "Iₖ₋₁",
)
P_DT = payload(
    "Δt", "0.010 s", "periodo de muestreo · constante", "Tiempo entre dos ejecuciones del lazo: 100 Hz. Escala la integral y la derivada.",
    {"simbolo": "dt", "valor_s": DT, "unidad": "s", "frecuencia_hz": 100, "tipo": "constante"},
    "Δt = 1 / f_s = 1 / 100 Hz", "Δt",
)
P_P = payload(
    "Pₖ", f"{num(P)} %", "término proporcional · coma flotante", "Parte de la orden que responde al error presente, sin memoria.",
    {"simbolo": "P_k", "valor_pct": round(P, 3), "unidad": "%", "Kp": KP, "e_rad": E}, "Pₖ = Kₚ·eₖ", "Pₖ",
)
P_I = payload(
    "Iₖ", f"{num(I)} %", "término integral · coma flotante", "Parte acumulada que elimina el error persistente. Se limita a ±35 % para no almacenar una orden irreal.",
    {"simbolo": "I_k", "valor_pct": round(I, 3), "unidad": "%", "I_prev_pct": I_PREV, "delta_I_pct": round(KI * E * DT, 3), "limite_pct": IMAX},
    "Iₖ = sat(Iₖ₋₁ + Kᵢ·eₖ·Δt, ±I_max)", "Iₖ",
)
P_DE = payload(
    "Δeₖ", f"{num(D_E)} rad", "incremento angular · coma flotante", "Cambio del error entre esta muestra y la anterior.",
    {"simbolo": "delta_e_k", "valor_rad": round(D_E, 6), "unidad": "rad", "e_k_rad": E, "e_prev_rad": THETA_PREV}, "Δeₖ = eₖ − eₖ₋₁", "Δeₖ",
)
P_D = payload(
    "Dₖ", f"{num(D)} %", "término derivativo · coma flotante", "Parte que reacciona a la velocidad de cambio del error; aquí frena una corrección que crece.",
    {"simbolo": "D_k", "valor_pct": round(D, 3), "unidad": "%", "Kd": KD, "delta_e_rad": round(D_E, 6), "dt_s": DT}, "Dₖ = K_d·Δeₖ/Δt", "Dₖ",
)

# Carga útil del arranque
P_START = payload(
    "orden", "INICIAR", "disparo de control", "La orden que pone en marcha la secuencia de arranque; todavía no alimenta a los motores.",
    {"simbolo": "orden", "valor": "INICIAR", "tipo": "evento"}, "on_inicio()", "INICIAR",
)
P_BAT = payload(
    "V_bat", "+12.40 V", "tensión estimada · coma flotante", "Tensión de la batería calculada a partir de la lectura del ADC y del divisor resistivo.",
    {"simbolo": "V_bat", "valor_v": VBAT, "unidad": "V", "umbral_min_v": 10.8, "k": K},
    "V_bat = k_adc·n_adc", "V_bat",
)
P_GUARD_V = payload(
    "apto_v", "verdadero", "guarda booleana", "La comparación de tensión fue verdadera: la energía alcanza para continuar.",
    {"simbolo": "apto_v", "valor": True, "condicion": "V_bat >= 10.8 V", "medido_v": VBAT}, "V_bat ≥ 10.8 V", "Sí · batería OK",
)
P_GUARD_T = payload(
    "apto_θ", "verdadero", "guarda booleana", "El robot está lo bastante cerca de la vertical para habilitar el lazo.",
    {"simbolo": "apto_theta", "valor": True, "condicion": "abs(theta0) <= 0.35 rad", "medido_rad": THETA}, "|θ₀| ≤ 0.35 rad", "Sí · θ OK",
)
P_BETA = payload(
    "β", f"{num(BETA)} rad/s", "sesgo compensado · coma flotante", "Corrección de la lectura del giróscopo obtenida durante el reposo; se restará en cada medición.",
    {"simbolo": "beta", "valor_rad_s": BETA, "unidad": "rad/s", "muestras_promediadas": 120}, "β ← −mean(ω_reposo[0…119])", "β",
)
P_ON = payload(
    "on", "verdadero", "booleano de estado", "El lazo queda habilitado y el integrador se reinicia; a partir de aquí el PID puede gobernar el puente H.",
    {"simbolo": "habilitado", "valor": True, "reset_integrador_pct": 0, "tipo": "bool"}, "habilitado ← verdadero", "on",
)


# ---------------------------------------------------------------------------
# Reutilizables: parámetros y estados
# ---------------------------------------------------------------------------
def param_node(id_, symbol, value, color, x, y, w, h, simple, technical, detail, **extra):
    return node(
        id=id_, kind="constant", tag="PARÁMETRO", title=symbol,
        formula=value, color=color, x=x, y=y, w=w, h=h,
        simple=simple, technical=technical,
        equation=extra.pop("equation", f"{symbol} = {value}"),
        inputs=[], outputs=[symbol], assigns=[],
        inside=detail,
        **extra,
    )


def main_nodes():
    return [
        node(
            id="imu", kind="sensor", tag="SENSOR", title="IMU", glyph="◉",
            formula="a(t), ω(t)", color=CYAN, x=24, y=282, w=112, h=118,
            simple="Los sentidos del robot: mide hacia dónde se inclina y cómo está girando.",
            equation="m(t) = [aₓ(t), aᵧ(t), a_z(t), ωₓ(t)]ᵀ",
            technical="Es un MPU-6050 de seis ejes. El acelerómetro mide la gravedad repartida entre sus ejes y el giróscopo mide velocidad angular. Cada lectura es una muestra cruda, todavía sin convertir a ángulo.",
            inputs=["gravedad", "giro del chasis"], outputs=["mₖ → muestras crudas"], assigns=[],
            inside=[
                {"title": "Dentro del chip", "text": "Los MEMS convierten aceleración y rotación en capacidades; un ADC interno entrega registros de 16 bits. El visor no necesita el bus físico: recibe la muestra ya empaquetada."},
                {"title": "Por qué importa", "text": "El acelerómetro halla la vertical a largo plazo; el giróscopo responde rápido pero acumula sesgo. Por eso el siguiente bloque combina ambos."},
            ],
        ),
        node(
            id="leer", kind="variable", tag="ASIGNA · NUEVO", title="θₖ", simple="Convierte las muestras del sensor en un ángulo comprensible y guarda el resultado en la variable θₖ.",
            formula="θₖ ← fusionar_imu(a, ω, θₖ₋₁)", color=VIOLET, x=208, y=276, w=160, h=130,
            technical="Primero predice el ángulo integrando el giro y después lo corrige con el ángulo que sugiere el acelerómetro. El 98 % viene del giro y el 2 % del acelerómetro; es un filtro complementario didáctico.",
            equation="θ_giro = θₖ₋₁ + ωₓΔt\nθ_acc = atan2(aᵧ, a_z)\nθₖ = 0.98·θ_giro + 0.02·θ_acc",
            inputs=["mₖ: aᵧ, a_z, ωₓ", "θₖ₋₁: estado"], outputs=["θₖ = +0.052 rad"], assigns=["theta"],
            inside=[
                {"title": "Nivel de señal", "text": "El giroscopio aporta una pendiente suave y el acelerómetro una referencia absoluta ruidosa. La mezcla reduce el ruido sin la deriva pura de integrar el giro."},
                {"title": "Nivel de implementación", "text": "El resultado se publica como número de coma flotante en radianes. En firmware real suele almacenarse en float de 32 bits; aquí se muestra con tres decimales."},
            ],
        ),
        param_node(
            "theta_ref", "θ_ref", "0.000 rad", AMBER, 501, 102, 132, 58,
            "Es el punto de equilibrio que pedimos: el robot completamente vertical.",
            "Referencia del lazo. El error siempre se mide respecto a este valor. Si se desea una ligera inclinación para avanzar, se cambia aquí, no dentro del PID.",
            [{"title": "Dónde vive", "text": "Constante de configuración. En este ejemplo θ_ref = 0 rad; un valor distinto ordenaría mantener un ángulo distinto."}],
            equation="θ_ref = 0.000 rad = 0.000°",
        ),
        node(
            id="error", kind="variable", tag="RESTA · ASIGNA", title="eₖ", color=PINK, x=490, y=276, w=154, h=130,
            formula="eₖ ← θₖ − θ_ref",
            simple="Compara el ángulo real con el deseado. El resultado, el error eₖ, dice cuánto y hacia dónde corregir.",
            equation="eₖ = θₖ − θ_ref = 0.052 − 0.000 = +0.052 rad",
            technical="Es el nodo comparador del lazo. Con nuestra convención, un error positivo indica que el robot se inclina hacia adelante. El signo es información: no se toma valor absoluto porque el motor debe corregir en la dirección correcta.",
            inputs=["θₖ = +0.052 rad", "θ_ref = 0.000 rad"], outputs=["eₖ = +0.052 rad"], assigns=["e"],
            inside=[
                {"title": "Nivel de señal", "text": "La entrada ya está en radianes. La operación es una resta algebraica simple, pero establece la unidad y el signo de todo lo que ocurre después."},
                {"title": "Nivel de implementación", "text": "Una resta en coma flotante. La referencia puede llegar como parámetro y la medición desde el filtro; aquí se juntan visualmente como dos electrones distintos."},
            ],
        ),
        param_node(
            "Kp", "Kₚ", "420 %/rad", AMBER, 646, 72, 86, 58,
            "Define cuánto reaccionar al error actual, sin esperar ni recordar nada.",
            "Ganancia proporcional: multiplica el error presente. Con 0.052 rad de inclinación aporta 420·0.052 = 21.840 % de orden motriz. Un valor muy alto suele producir oscilación.",
            [{"title": "Unidades", "text": "La salida está en % de orden y la entrada en rad, por eso Kₚ se mide en %/rad. No es un número adimensional."}],
        ),
        param_node(
            "Ki", "Kᵢ", "900 %/(rad·s)", AMBER, 756, 54, 98, 58,
            "Da peso al error que se acumula con el tiempo. Sirve para vencer pequeñas inclinaciones persistentes.",
            "Ganancia integral. Cada muestra aporta Kᵢ·eₖ·Δt; en este ciclo 900·0.052·0.010 = 0.468 % que se suman al acumulado anterior.",
            [{"title": "Por qué tiene memoria", "text": "El integrador es la única parte del PID que recuerda ciclos pasados. Por eso puede empujar aunque el error actual sea diminuto y por eso necesita un límite."}],
            equation="Ki = 900 %/(rad·s); ΔIₖ = Kᵢ·eₖ·Δt = +0.468 %",
        ),
        param_node(
            "Kd", "K_d", "14 %·s/rad", AMBER, 888, 78, 90, 58,
            "Anticipa: reacciona a qué tan rápido cambia el error, no solo a su tamaño.",
            "Ganancia derivativa. Se multiplica por la pendiente del error Δeₖ/Δt. En este ciclo esa pendiente vale 0.6 rad/s, así que aporta 14·0.6 = 8.400 %.",
            [{"title": "Ruido", "text": "La derivada amplifica cambios rápidos. En hardware real suele filtrarse; aquí se usa como ejemplo algebraico limpio."}],
        ),
        node(
            id="pid", kind="controller", tag="CONTROLADOR PID", title="PID", glyph="Σ", color=LIME, x=730, y=270, w=164, h=144,
            formula="u_raw ← P + I + D",
            simple="Es el cerebro que decide cuánto empujar: reacciona al error actual, acumula el pasado y anticipa el cambio.",
            equation="u_raw,k = Kₚeₖ + Kᵢ Σⱼ₌₀ᵏ eⱼΔt + K_d (eₖ − eₖ₋₁)/Δt",
            technical="Recibe el error y las ganancias y calcula una orden en porcentaje. La salida u_raw de este ciclo es +42.708 %. El integrador interior está limitado a ±35 % para evitar windup. La suma todavía no conoce los límites físicos del motor: de eso se encarga el bloque siguiente.",
            inputs=["eₖ = +0.052 rad", "Kₚ, Kᵢ, K_d", "estados eₖ₋₁, Iₖ₋₁"], outputs=["u_raw = +42.708 %"], assigns=["u_raw"],
            open="pid", open_label="Abrir el PID por dentro",
            inside=[
                {"title": "Álgebra desarrollada", "text": "Pₖ = 420·0.052 = 21.840 %\nΔeₖ = 0.052 − 0.046 = 0.006 rad\nIₖ = sat(12.000 + 900·0.052·0.010, ±35) = 12.468 %\nDₖ = 14·(0.006/0.010) = 8.400 %\nu_raw,k = 21.840 + 12.468 + 8.400 = 42.708 %"},
                {"title": "Protección interna", "text": "El integrador se satura a ±I_max = ±35 %. Así, si el robot queda apoyado mucho tiempo, I no crece sin límite y no entrega un golpe de motor al levantarlo (anti-windup)."},
                {"title": "Implementación", "text": "Se ejecuta cada Δt = 10 ms en la interrupción del temporizador. Este nodo es un contenedor: al pulsar el botón se abre el grafo donde cada suma, resta, producto y acumulación aparece por separado."},
            ],
        ),
        node(
            id="limite", kind="variable", tag="SATURA · ASIGNA", title="u_sat", color=AMBER, x=832, y=462, w=128, h=126,
            formula="u_sat ← clip(u_raw, ±100 %)",
            simple="Pone un techo y un piso a la orden para no pedirle al motor algo que no puede entregar.",
            equation="u_sat,k = clip(u_raw,k, −100 %, +100 %) = +42.708 %",
            technical="El actuador acepta una orden firmada entre −100 % y +100 %. Si u_raw supera el límite se recorta; si está dentro, pasa intacto. En esta instantánea no hay recorte. Limitar la salida evita desbordar el PWM, pero el anti-windup del integrador es una protección distinta y vive dentro del PID.",
            inputs=["u_raw = +42.708 %"], outputs=["u_sat = +42.708 %"], assigns=["u_sat"],
            inside=[
                {"title": "Nivel de señal", "text": "Una función de saturación continua y con memoria nula: para cada entrada devuelve exactamente un valor acotado."},
                {"title": "Nivel de hardware", "text": "Aquí el 100 % representa el máximo ciclo de trabajo permitido. El signo no se pierde: indica el sentido de giro."},
            ],
        ),
        node(
            id="driver", kind="actuator", tag="ACTUADOR", title="Puente H", color=CORAL, x=592, y=462, w=124, h=126,
            formula="τₖ ← Kₜ·u_sat",
            simple="Traduce la orden en porcentaje a una acción física: corriente en el motor y par en las ruedas.",
            equation="τₖ = Kₜ·u_sat,k = 0.00048 N·m/% · 42.708 % = +0.02050 N·m",
            technical="El puente H usa PWM para regular la potencia media y conmuta la polaridad para cambiar el sentido. La constante Kₜ = 0.00048 N·m/% es propia de este ejemplo. Un torque positivo empuja las ruedas hacia adelante para intentar llevar el centro de masa de vuelta a la vertical.",
            inputs=["u_sat = +42.708 %"], outputs=["τₖ = +0.02050 N·m"], assigns=["tau"],
            inside=[
                {"title": "Electrónica de potencia", "text": "Cuatro interruptores forman el puente. El duty del PWM modula la tensión media aplicada al motor; la dirección se elige encendiendo la diagonal adecuada."},
                {"title": "Modelo usado", "text": "Se idealiza el driver como una ganancia estática τ = Kₜ·u_sat, sin zona muerta, inercia eléctrica ni fricción. Es suficiente para seguir el dato que viaja."},
            ],
        ),
        node(
            id="planta", kind="plant", tag="PLANTA · MECÁNICA", title="Robot balancín", color=TEAL, x=286, y=479, w=178, h=92,
            formula="θ(t+Δt) → IMU",
            simple="Es el robot de verdad: con el par aplicado a las ruedas, el cuerpo se mueve y su inclinación cambia. El IMU vuelve a medir ese efecto.",
            equation="θₖ₊₁ ← θₖ + ωₖ₊₁·Δt   (modelo didáctico)",
            technical="La planta incluye cuerpo, ruedas, gravedad, inercia y fricción. El torque no fija el ángulo directamente: lo acelera y la dinámica decide la respuesta. Para que el lazo se entienda se muestra un modelo discreto simplificado con θₖ₊₁ = +0.047 rad; no es una simulación validada para sintonizar un robot físico.",
            inputs=["τₖ = +0.02050 N·m"], outputs=["θ(t+Δt) → nueva medición"], assigns=["theta_next"],
            inside=[
                {"title": "Física que representa", "text": "Es un péndulo invertido sobre ruedas. Si el cuerpo se inclina hacia adelante, las ruedas deben acelerar hacia adelante para volver a colocar el centro de masa sobre el punto de apoyo."},
                {"title": "Nivel de simulación", "text": "El prototipo usa una planta de juguete: actualiza el ángulo con la velocidad angular estimada. No modela saturación de ruedas, deslizamiento ni fricción; las cifras son una instantánea didáctica."},
            ],
        ),
    ]


def main_edges():
    return [
        edge("imu", "leer", CYAN, 0.65, P_RAW_IMU, from_port=[136, 341], to_port=[208, 341]),
        edge("leer", "error", CYAN, 0.70, P_THETA, from_port=[368, 341], to_port=[490, 341]),
        edge("theta_ref", "error", AMBER, 0.55, P_THETA_REF, from_port=[567, 160], to_port=[567, 276]),
        edge("error", "pid", PINK, 0.75, P_E, from_port=[644, 341], to_port=[730, 341]),
        edge("Kp", "pid", AMBER, 0.80, P_KP, from_port=[689, 130], via=[[689, 176], [744, 176]], to_port=[744, 270]),
        edge("Ki", "pid", AMBER, 1.00, P_KI, from_port=[805, 112], to_port=[805, 270]),
        edge("Kd", "pid", AMBER, 1.20, P_KD, from_port=[933, 136], via=[[933, 208], [870, 208]], to_port=[870, 270]),
        edge("pid", "limite", LIME, 0.90, P_U_RAW, from_port=[842, 414], via=[[842, 436], [896, 436]], to_port=[896, 462]),
        edge("limite", "driver", AMBER, 0.75, P_U_SAT),
        edge("driver", "planta", CORAL, 0.90, P_TAU),
        edge("planta", "imu", TEAL, 1.25, P_THETA_NEXT, via=[[430, 616], [76, 616]], from_port=[430, 571], to_port=[76, 400], feedback=True),
    ]


def main_variables():
    return [
        {
            "id": "theta", "symbol": "θₖ", "name": "Ángulo de inclinación", "value": f"{num(THETA)} rad", "group": "signal",
            "color": CYAN, "kind": "medido", "event": "creada", "origin": "leer", "consumers": ["error"],
            "simple": "Cuánto se inclina el robot respecto a la vertical, en radianes. Positivo significa hacia adelante.",
            "equation": "θₖ = +0.052 rad ≈ +2.98°",
            "technical": "Variable calculada por el filtro complementario del bloque Leer IMU. Se actualiza en cada muestra y se guarda para la siguiente predicción del giroscopio.",
            "raw": {"nombre": "theta_k", "valor": THETA, "unidad": "rad", "k": K},
            "inside": [{"title": "Origen del dato", "text": "No viene directo del sensor: nace al fusionar aceleración y giro en el bloque Leer."}],
        },
        {
            "id": "e", "symbol": "eₖ", "name": "Error angular", "value": f"{num(E)} rad", "group": "signal",
            "color": PINK, "kind": "calculado", "event": "creada", "origin": "error", "consumers": ["pid"],
            "simple": "La distancia angular entre la inclinación real y la que deseamos. Es la entrada que alimenta al PID.",
            "equation": "eₖ = θₖ − θ_ref = +0.052 rad",
            "technical": "Variable de error firmada. Conserva el signo para que el control sepa en qué dirección empujar.",
            "raw": {"nombre": "e_k", "valor": E, "unidad": "rad", "k": K},
            "inside": [{"title": "Por qué no usar |e|", "text": "El valor absoluto perdería el lado de la inclinación; el motor no sabría si empujar hacia adelante o atrás."}],
        },
        {
            "id": "u_raw", "symbol": "u_raw", "name": "Orden de control", "value": f"{num(U_RAW)} %", "group": "signal",
            "color": LIME, "kind": "calculado", "event": "creada", "origin": "pid", "consumers": ["limite"],
            "simple": "El empuje que pide el PID antes de comprobar si cabe dentro del rango del motor.",
            "equation": "u_raw = P + I + D = +42.708 %",
            "technical": "Suma de los tres términos del controlador. El signo positivo ordena empuje hacia adelante. Su descomposición completa está en el grafo «PID por dentro».",
            "raw": {"nombre": "u_raw", "valor": round(U_RAW, 3), "unidad": "%", "k": K},
            "inside": [{"title": "Cómo se forma", "text": "21.840 % proporcional + 12.468 % integral + 8.400 % derivativo = 42.708 %."}],
            "open": "pid", "open_label": "Ver cómo nace u_raw",
        },
        {
            "id": "u_sat", "symbol": "u_sat", "name": "Orden saturada", "value": f"{num(U_SAT)} %", "group": "signal",
            "color": AMBER, "kind": "calculado", "event": "creada", "origin": "limite", "consumers": ["driver"],
            "simple": "La orden de control ya respetando el máximo y el mínimo que el actuador admite.",
            "equation": "u_sat = clip(u_raw, −100 %, +100 %) = +42.708 %",
            "technical": "Si u_raw hubiera superado ±100 %, aquí se recortaría. En esta instantánea el valor pasa sin cambios.",
            "raw": {"nombre": "u_sat", "valor": round(U_SAT, 3), "unidad": "%", "k": K, "recortado": False},
            "inside": [{"title": "Diferencia con anti-windup", "text": "La saturación acota la salida hacia el motor. El anti-windup acota lo que el integrador puede acumular por dentro. Son dos protecciones distintas."}],
        },
        {
            "id": "tau", "symbol": "τₖ", "name": "Par motriz", "value": f"{num(TAU, 5)} N·m", "group": "signal",
            "color": CORAL, "kind": "estimado", "event": "creada", "origin": "driver", "consumers": ["planta"],
            "simple": "La fuerza de giro efectiva que el driver pide a las ruedas en esta muestra.",
            "equation": "τₖ = Kₜ·u_sat = +0.02050 N·m",
            "technical": "Variable física estimada a partir de la orden eléctrica. No se ha medido con un torquímetro; es el resultado del modelo estático del puente H.",
            "raw": {"nombre": "tau_k", "valor": round(TAU, 8), "unidad": "N*m", "k": K},
            "inside": [{"title": "Qué hace con el robot", "text": "El par acelera las ruedas. El cuerpo responde según su inercia y la gravedad; esa respuesta es la que mide el IMU."}],
        },
        {
            "id": "theta_next", "symbol": "θₖ₊₁", "name": "Inclinación siguiente", "value": "+0.047 rad", "group": "signal",
            "color": TEAL, "kind": "predicción", "event": "estimada", "origin": "planta", "consumers": ["imu"],
            "simple": "La inclinación que se espera en la próxima muestra después de aplicar el par. Cierra la historia para que el ciclo vuelva a empezar.",
            "equation": "θₖ₊₁ = +0.047 rad   (valor ilustrativo)",
            "technical": "Es la salida de la planta didáctica y la entrada física del IMU en el siguiente ciclo. Se muestra como predicción para explicar la realimentación; no es una medición de hardware.",
            "raw": {"nombre": "theta_next", "valor": THETA_NEXT, "unidad": "rad", "modelo": "didactico"},
            "inside": [{"title": "Cierre del lazo", "text": "El robot cambia de postura, el sensor lo vuelve a medir y el error se recalcula. Un lazo de control nunca termina en una sola pasada."}],
        },
        {
            "id": "theta_ref", "symbol": "θ_ref", "name": "Ángulo de referencia", "value": "0.000 rad", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": "theta_ref", "consumers": ["error"],
            "simple": "La postura que consideramos equilibrio perfecto.",
            "equation": "θ_ref = 0.000 rad", "technical": "Punto de ajuste del lazo. Cambiarlo cambia el objetivo de inclinación, no las ganancias.",
            "raw": {"nombre": "theta_ref", "valor": THETA_REF, "unidad": "rad"},
            "inside": [],
        },
        {
            "id": "Kp", "symbol": "Kₚ", "name": "Ganancia proporcional", "value": "420 %/rad", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": "Kp", "consumers": ["pid"],
            "simple": "Cuánto pesa el error actual en la orden.", "equation": "Kₚ = 420 %/rad",
            "technical": "Ganancia que multiplica eₖ. En el ejemplo aporta Pₖ = 420·0.052 = +21.840 %.",
            "raw": {"nombre": "Kp", "valor": KP, "unidad": "%/rad"}, "inside": [],
        },
        {
            "id": "Ki", "symbol": "Kᵢ", "name": "Ganancia integral", "value": "900 %/(rad·s)", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": "Ki", "consumers": ["pid"],
            "simple": "Cuánto pesa el error que se acumula en el tiempo.", "equation": "Kᵢ = 900 %/(rad·s)",
            "technical": "Escala la suma de errores pasados; este ciclo añade Kᵢ·eₖ·Δt = +0.468 % al integrador.",
            "raw": {"nombre": "Ki", "valor": KI, "unidad": "%/(rad*s)"}, "inside": [],
        },
        {
            "id": "Kd", "symbol": "K_d", "name": "Ganancia derivativa", "value": "14 %·s/rad", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": "Kd", "consumers": ["pid"],
            "simple": "Cuánto pesa la rapidez con que cambia el error.", "equation": "K_d = 14 %·s/rad",
            "technical": "Multiplica la pendiente del error. Aquí Dₖ = 14·(0.006/0.010) = +8.400 %.",
            "raw": {"nombre": "Kd", "valor": KD, "unidad": "%*s/rad"}, "inside": [],
        },
        {
            "id": "Kt", "symbol": "Kₜ", "name": "Constante del actuador", "value": "0.00048 N·m/%", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["driver"],
            "simple": "Cuánto par entrega cada punto porcentual de la orden al motor.", "equation": "Kₜ = 0.00048 N·m/%",
            "technical": "Ganancia estática usada por el driver para convertir u_sat en el par estimado τₖ. Es un parámetro del ejemplo, no una medición.",
            "raw": {"nombre": "Kt", "valor": KT, "unidad": "N*m/%"}, "inside": [],
        },
        {
            "id": "dt", "symbol": "Δt", "name": "Periodo de control", "value": "0.010 s", "group": "param",
            "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["pid", "planta"],
            "simple": "Cada cuánto se actualiza la orden: diez milisegundos, cien veces por segundo.", "equation": "Δt = 0.010 s = 10 ms, f_s = 100 Hz",
            "technical": "Periodo fijo de muestreo. Escala la integral (e·Δt) y la derivada (Δe/Δt). En el prototipo se toma como constante; en firmware real conviene medirlo con el temporizador.",
            "raw": {"nombre": "dt", "valor": DT, "unidad": "s"}, "inside": [],
        },
    ]


def main_graph():
    return {
        "id": "lazo", "index": "01", "tab": "Lazo completo", "title": "Lazo de balanceo",
        "summary": "Cómo viaja una inclinación desde el sensor hasta el motor y regresa convertida en movimiento.",
        "note": "Instantánea didáctica · k = 184 · Δt = 10 ms", "width": 1000, "height": 640,
        "nodes": main_nodes(), "edges": main_edges(), "variables": main_variables(),
        "default_select": {"type": "electron", "id": "E-008"}, "focus_time": 2.48,
        "rail_title": "Variables del ciclo", "rail_hint": "Se encienden cuando el dato llega a su nodo.",
        "about": "Un ciclo de control de 10 ms. Flechas de colores = información; electrones = una muestra concreta viajando por el cable.",
    }


# ---------------------------------------------------------------------------
# Grafo 02 · PID por dentro
# ---------------------------------------------------------------------------
def pid_nodes():
    return [
        node(
            id="ek", kind="variable", tag="ENTRADA · k = 184", title="eₖ", color=PINK, x=20, y=74, w=136, h=92,
            formula="eₖ = +0.052 rad", simple="El error angular que llega desde el comparador. Aquí se usa tres veces: para el término P, para el integrador y para medir cómo cambia.",
            equation="eₖ = θₖ − θ_ref = +0.052 rad", technical="Variable de entrada ya calculada en el grafo del lazo. Se reutiliza sin copiarse: cada consumidor recibe su propio electrón con una copia del mismo valor.",
            inputs=["desde el bloque Error"], outputs=["eₖ = +0.052 rad"], assigns=[],
            inside=[{"title": "Qué representa", "text": "Inclinación positiva sostenida: el robot se está yendo hacia adelante y el control debe producir una orden positiva."}],
        ),
        node(
            id="Iprev", kind="state", tag="ESTADO · MEMORIA", title="Iₖ₋₁", color=BLUE, x=20, y=270, w=136, h=92,
            formula="+12.000 %", simple="Lo que el integrador aprendió en todos los ciclos anteriores. Es la memoria del PID.",
            equation="Iₖ₋₁ = sumatoria escalada de errores pasados = +12.000 %", technical="Estado persistente entre interrupciones. Al iniciar el lazo se reinicia a cero; después de 183 ciclos anteriores en este ejemplo vale +12.000 %. No sale de medir el sensor en este instante.",
            inputs=["ciclo k−1"], outputs=["Iₖ₋₁ = +12.000 %"], assigns=[],
            inside=[{"title": "Por qué se guarda", "text": "La integral es un acumulador: su valor actual depende de su valor anterior y del área nueva de error. Sin memoria no sería una integral."}],
        ),
        node(
            id="eprev", kind="state", tag="ESTADO · k − 1", title="eₖ₋₁", color=BLUE, x=20, y=460, w=136, h=96,
            formula="+0.046 rad", simple="El error del ciclo anterior. Sirve para saber si el error está aumentando o disminuyendo.",
            equation="eₖ₋₁ = +0.046 rad", technical="Último error almacenado. Restándolo al actual se obtiene la variación Δeₖ en un intervalo Δt. Después de este ciclo se sobrescribe con eₖ.",
            inputs=["ciclo k−1"], outputs=["eₖ₋₁ = +0.046 rad"], assigns=[],
            inside=[{"title": "Nivel de implementación", "text": "Un registro float de 32 bits actualizado al final de cada interrupción: e_prev ← e_k."}],
        ),
        param_node(
            "Kp", "Kₚ", "420 %/rad", AMBER, 267, 2, 110, 56,
            "El valor de Y en «error multiplicado por Y»: la ganancia proporcional.",
            "Parámetro visible del lazo, no una constante escondida. Convierte radianes de error en porcentaje de orden inmediata: Pₖ = 420·0.052 = +21.840 %.",
            [{"title": "Origen del valor", "text": "Se elige al sintonizar. Aquí está fijado para la demostración; cambiarlo modifica el grafo y los electrones del término P."}],
            equation="Kₚ = 420 %/rad",
        ),
        param_node(
            "Ki", "Kᵢ", "900 %/(rad·s)", AMBER, 468, 126, 112, 56,
            "Cuánto pesa el área de error que se acumula en cada intervalo de tiempo.",
            "Cada ciclo suma Kᵢ·eₖ·Δt al integrador. Con estos datos: 900·0.052·0.010 = +0.468 %. El nuevo acumulado sería 12.000 + 0.468 = 12.468 %, dentro del límite ±35 %.",
            [{"title": "No confundir con Iₖ", "text": "Kᵢ es una ganancia fija (constante). Iₖ es el resultado variable de aplicar esa ganancia al error acumulado."}],
            equation="Kᵢ = 900 %/(rad·s)",
        ),
        param_node(
            "Kd", "K_d", "14 %·s/rad", AMBER, 702, 364, 96, 56,
            "El multiplicador que convierte la velocidad de cambio del error en un aporte de control.",
            "La derivada del error da 0.6 rad/s. Al multiplicarla por K_d = 14 %·s/rad se obtienen +8.400 % de orden. Este parámetro pesa la anticipación.",
            [{"title": "Leer sus unidades", "text": "(%·s/rad) por (rad/s) deja %. La derivada aporta velocidad; la ganancia la vuelve un porcentaje compatible con P e I."}],
            equation="K_d = 14 %·s/rad",
        ),
        param_node(
            "dt", "Δt", "0.010 s", AMBER, 609, 364, 82, 56,
            "El reloj del control: diez milisegundos entre muestra y muestra.",
            "Aparece en la integral multiplicando para sumar área (e·Δt) y en la derivada dividiendo para obtener pendiente (Δe/Δt). Es el mismo parámetro físico en ambos lugares.",
            [{"title": "Por qué se duplica en el dibujo", "text": "Es un solo parámetro Δt, pero salen dos electrones porque dos operaciones distintas lo consumen. Cada cable muestra el dato que necesita su destino."}],
            equation="Δt = 0.010 s",
        ),
        node(
            id="Pk", kind="assign", tag="MULTIPLICA · ASIGNA", title="Pₖ", color=CYAN, x=240, y=84, w=164, h=96,
            formula="Pₖ ← Kₚ · eₖ", simple="Proporcional significa «en la misma proporción»: si el error es grande, este empujón es grande; si el error desaparece, también desaparece.",
            equation="Pₖ = Kₚ·eₖ = 420 %/rad · 0.052 rad = +21.840 %", technical="Producto de la ganancia proporcional por el error actual. Reacciona de inmediato, sin memoria. Es el único término que sería suficiente para un muelle imaginario, pero no elimina por sí solo un error sostenido.",
            inputs=["Kₚ = 420 %/rad", "eₖ = +0.052 rad"], outputs=["Pₖ = +21.840 %"], assigns=["P"],
            inside=[
                {"title": "Lectura algebraica", "text": "Las unidades se cancelan: (%/rad)·rad = %. El resultado es un número con signo que se sumará a los otros términos."},
                {"title": "Nivel de implementación", "text": "Una multiplicación en coma flotante. Si se cambia Kₚ, cambia directamente la pendiente de la respuesta proporcional."},
            ],
        ),
        node(
            id="Ik", kind="assign", tag="INTEGRA · ASIGNA", title="Iₖ", color=VIOLET, x=422, y=222, w=240, h=110,
            formula="Iₖ ← sat(Iₖ₋₁ + Kᵢ·eₖ·Δt, ±35 %)", simple="Integral significa «acumular área». Suma el error de este instante al de todos los anteriores para corregir desviaciones que duran.",
            equation="Iₖ = sat(12.000 % + 900 %/(rad·s)·0.052 rad·0.010 s, ±35 %)\n   = sat(12.000 % + 0.468 %) = +12.468 %", technical="Parte del estado Iₖ₋₁, añade el área rectangular Kᵢ·eₖ·Δt de este intervalo y pasa el total por saturación a ±I_max. La saturación es anti-windup: evita que el acumulador crezca sin control cuando el motor no puede seguir la orden. Mientras el error sea positivo, este término sigue creciendo.",
            inputs=["Iₖ₋₁ = +12.000 %", "Kᵢ = 900 %/(rad·s)", "eₖ = +0.052 rad", "Δt = 0.010 s"], outputs=["Iₖ = +12.468 %"], assigns=["I"],
            inside=[
                {"title": "El área nueva", "text": "Δt es una base de 0.010 s y Kᵢ·eₖ es la altura efectiva 900·0.052 = 46.8 %/s. El rectángulo aporta 46.8·0.010 = 0.468 %."},
                {"title": "La memoria nueva", "text": "Iₖ = 12.000 + 0.468 = 12.468 %. El acumulador anterior no se pierde: se actualiza. El límite ±35 % no se alcanza en este ciclo."},
                {"title": "Qué pasa si el error cambia de signo", "text": "El área nueva puede restar. Iₖ es una suma con signo, no un contador que solo crece."},
            ],
        ),
        node(
            id="dek", kind="assign", tag="RESTA · ASIGNA", title="Δeₖ", color=AMBER, x=212, y=460, w=156, h=96,
            formula="Δeₖ ← eₖ − eₖ₋₁", simple="Mide cuánto cambió el error desde la muestra anterior: la diferencia entre el error de ahora y el de antes.",
            equation="Δeₖ = eₖ − eₖ₋₁ = 0.052 − 0.046 = +0.006 rad", technical="Primera diferencia finita del error. El signo positivo indica que el error aumentó durante el último Δt. Es el numerador de la pendiente que usará el término derivativo.",
            inputs=["eₖ = +0.052 rad", "eₖ₋₁ = +0.046 rad"], outputs=["Δeₖ = +0.006 rad"], assigns=["de"],
            inside=[
                {"title": "Lectura algebraica", "text": "La derivada ideal sería el límite cuando Δt tiende a cero. En tiempo discreto se aproxima con la diferencia entre dos muestras separadas por Δt."},
                {"title": "Nivel de implementación", "text": "Una resta y, al final del ciclo, se actualiza el estado: e_prev ← e_k."},
            ],
        ),
        node(
            id="Dk", kind="assign", tag="DERIVA Y GANA · ASIGNA", title="Dₖ", color=CORAL, x=604, y=460, w=190, h=96,
            formula="Dₖ ← K_d · Δeₖ / Δt", simple="Mira la pendiente del error: cuánto cambia por segundo. Si el error crece rápido, anticipa una corrección más fuerte para frenarlo.",
            equation="Δeₖ/Δt = 0.006 rad / 0.010 s = +0.6 rad/s\nDₖ = 14 %·s/rad · 0.6 rad/s = +8.400 %", technical="Divide la variación del error por el tiempo transcurrido para estimar su velocidad de cambio y la multiplica por K_d. El resultado es un aporte en % que se suma a los otros dos. La derivada no predice el futuro; mide la tendencia reciente y la usa como freno o anticipación.",
            inputs=["K_d = 14 %·s/rad", "Δeₖ = +0.006 rad", "Δt = 0.010 s"], outputs=["Dₖ = +8.400 %"], assigns=["D"],
            inside=[
                {"title": "La pendiente", "text": "Δeₖ/Δt = 0.006/0.010 = 0.6 rad/s indica que el error crece a 0.6 radianes por segundo en esta muestra."},
                {"title": "El aporte", "text": "K_d convierte esa pendiente en +8.400 % de orden motriz. Cuanto más brusco el cambio, mayor el aporte, por eso puede amplificar ruido de medición."},
            ],
        ),
        node(
            id="sum", kind="assign", tag="SUMA · ASIGNA", title="u_raw", glyph="Σ", color=LIME, x=810, y=222, w=158, h=110,
            formula="u_raw ← Pₖ + Iₖ + Dₖ", simple="Reúne los tres consejos: el empujón inmediato de P, la memoria de I y la anticipación de D. El resultado es la orden de control en crudo.",
            equation="u_raw = Pₖ + Iₖ + Dₖ = 21.840 + 12.468 + 8.400 = +42.708 %", technical="Suma algebraica de los tres términos en porcentaje. Es la salida del PID antes de aplicar la saturación del actuador que aparece en el grafo del lazo. No se recorta aquí; la orden queda lista para pasar a límites físicos.",
            inputs=["Pₖ = +21.840 %", "Iₖ = +12.468 %", "Dₖ = +8.400 %"], outputs=["u_raw = +42.708 %"], assigns=["u_raw"],
            inside=[
                {"title": "Comprobación aritmética", "text": "21.840 + 12.468 = 34.308; 34.308 + 8.400 = 42.708 %. El resultado positivo pide empujar hacia adelante para corregir la caída hacia adelante."},
                {"title": "Siguiente parada", "text": "Volver al grafo del lazo: u_raw viaja como un electrón hacia el bloque de saturación y luego al puente H."},
            ],
            open="lazo", open_label="Volver al lazo completo",
        ),
    ]


def pid_edges():
    return [
        edge("ek", "Pk", PINK, 0.55, P_E, from_port=[156, 120], to_port=[240, 132]),
        edge("Kp", "Pk", AMBER, 0.35, P_KP, from_port=[322, 58], to_port=[322, 84]),
        edge("ek", "Ik", PINK, 0.70, P_E, from_port=[88, 166], via=[[88, 250]], to_port=[422, 250]),
        edge("Iprev", "Ik", BLUE, 0.55, P_IPREV, from_port=[156, 316], to_port=[422, 316]),
        edge("Ki", "Ik", AMBER, 0.45, P_KI, from_port=[524, 182], to_port=[524, 222]),
        edge("dt", "Ik", AMBER, 0.35, P_DT, from_port=[625, 364], to_port=[625, 332]),
        edge("ek", "dek", PINK, 0.65, P_E, from_port=[118, 166], via=[[188, 166], [188, 508]], to_port=[212, 508]),
        edge("eprev", "dek", BLUE, 0.45, P_EPREV, from_port=[156, 508], to_port=[212, 508]),
        edge("dek", "Dk", AMBER, 0.50, P_DE, from_port=[368, 508], to_port=[604, 508]),
        edge("dt", "Dk", AMBER, 0.45, P_DT, from_port=[650, 420], to_port=[650, 460]),
        edge("Kd", "Dk", AMBER, 0.45, P_KD, from_port=[750, 420], to_port=[750, 460]),
        edge("Pk", "sum", CYAN, 0.85, P_P, from_port=[404, 132], via=[[752, 132], [752, 204], [890, 204]], to_port=[890, 222]),
        edge("Ik", "sum", VIOLET, 1.05, P_I, from_port=[662, 277], to_port=[810, 277]),
        edge("Dk", "sum", CORAL, 0.90, P_D, from_port=[794, 508], via=[[898, 508], [898, 332]], to_port=[898, 332]),
    ]


def pid_variables():
    return [
        {"id": "ek", "symbol": "eₖ", "name": "Error actual", "value": f"{num(E)} rad", "group": "signal", "color": PINK, "kind": "entrada", "event": "en uso", "origin": None, "consumers": ["Pk", "Ik", "dek"], "source": True,
         "simple": "El error que entra al PID y alimenta los tres caminos.", "equation": "eₖ = +0.052 rad", "technical": "Se reutiliza desde el comparador del lazo. Tres electrones distintos llevan el mismo valor a tres operaciones distintas.", "raw": {"nombre": "e_k", "valor": E, "unidad": "rad"}, "inside": [{"title": "Tres consumidores", "text": "P lo multiplica por Kₚ; I lo usa para acumular área; Δe lo resta contra el error anterior."}]},
        {"id": "Iprev", "symbol": "Iₖ₋₁", "name": "Integral acumulada", "value": f"{num(I_PREV)} %", "group": "signal", "color": BLUE, "kind": "estado", "event": "en uso", "origin": None, "consumers": ["Ik"], "source": True,
         "simple": "La memoria del integrador antes de este ciclo.", "equation": "Iₖ₋₁ = +12.000 %", "technical": "Estado persistente que sobrevive de una interrupción a la siguiente.", "raw": {"nombre": "I_prev", "valor_pct": I_PREV, "unidad": "%"}, "inside": []},
        {"id": "eprev", "symbol": "eₖ₋₁", "name": "Error anterior", "value": f"{num(THETA_PREV)} rad", "group": "signal", "color": BLUE, "kind": "estado", "event": "en uso", "origin": None, "consumers": ["dek"], "source": True,
         "simple": "El error guardado del ciclo anterior para calcular la derivada.", "equation": "eₖ₋₁ = +0.046 rad", "technical": "Último error almacenado; se actualiza al terminar el ciclo.", "raw": {"nombre": "e_prev", "valor_rad": THETA_PREV, "unidad": "rad"}, "inside": []},
        {"id": "P", "symbol": "Pₖ", "name": "Término proporcional", "value": f"{num(P)} %", "group": "signal", "color": CYAN, "kind": "calculado", "event": "creada", "origin": "Pk", "consumers": ["sum"],
         "simple": "La parte de la orden que reacciona al tamaño del error actual.", "equation": "Pₖ = Kₚ·eₖ = +21.840 %", "technical": "Producto de la ganancia proporcional y el error presente.", "raw": {"nombre": "P_k", "valor_pct": P, "unidad": "%"}, "inside": [{"title": "Aporte", "text": "420·0.052 = 21.840 %."}]},
        {"id": "I", "symbol": "Iₖ", "name": "Término integral", "value": f"{num(I)} %", "group": "signal", "color": VIOLET, "kind": "calculado", "event": "actualizada", "origin": "Ik", "consumers": ["sum"],
         "simple": "La parte de la orden que acumula error a lo largo del tiempo.", "equation": "Iₖ = sat(12.000 + 0.468, ±35) = +12.468 %", "technical": "Suma el área nueva Kᵢ·eₖ·Δt al acumulado Iₖ₋₁ y aplica el límite anti-windup.", "raw": {"nombre": "I_k", "valor_pct": round(I, 3), "I_prev": I_PREV, "delta": round(KI*E*DT, 3)}, "inside": [{"title": "Actualización", "text": "12.000 % anteriores + 0.468 % nuevos = 12.468 %."}]},
        {"id": "de", "symbol": "Δeₖ", "name": "Cambio del error", "value": f"{num(D_E)} rad", "group": "signal", "color": AMBER, "kind": "calculado", "event": "creada", "origin": "dek", "consumers": ["Dk"],
         "simple": "Cuánto aumentó el error desde la muestra anterior.", "equation": "Δeₖ = eₖ − eₖ₋₁ = +0.006 rad", "technical": "Diferencia finita del error entre dos muestras consecutivas.", "raw": {"nombre": "delta_e_k", "valor_rad": D_E, "unidad": "rad"}, "inside": []},
        {"id": "D", "symbol": "Dₖ", "name": "Término derivativo", "value": f"{num(D)} %", "group": "signal", "color": CORAL, "kind": "calculado", "event": "creada", "origin": "Dk", "consumers": ["sum"],
         "simple": "La parte de la orden que responde a la velocidad de cambio del error.", "equation": "Dₖ = K_d·(Δeₖ/Δt) = 14·0.6 = +8.400 %", "technical": "Estima la pendiente del error y la escala por la ganancia derivativa.", "raw": {"nombre": "D_k", "valor_pct": D, "unidad": "%"}, "inside": [{"title": "Dos pasos", "text": "Primero Δe/Δt = 0.006/0.010 = 0.6 rad/s; después se multiplica por K_d = 14."}]},
        {"id": "u_raw", "symbol": "u_raw", "name": "Orden de control", "value": f"{num(U_RAW)} %", "group": "signal", "color": LIME, "kind": "calculado", "event": "creada", "origin": "sum", "consumers": [],
         "simple": "El resultado final del PID sin saturar: la suma de los tres aportes.", "equation": "u_raw = 21.840 + 12.468 + 8.400 = +42.708 %", "technical": "Salida que pasa al bloque de saturación del lazo principal.", "raw": {"nombre": "u_raw", "valor_pct": round(U_RAW, 3), "unidad": "%"}, "inside": [{"title": "Siguiente parada", "text": "Vuelve al bloque de límite del grafo del lazo para convertirse en u_sat."}]},
        {"id": "Kp", "symbol": "Kₚ", "name": "Ganancia proporcional", "value": "420 %/rad", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": "Kp", "consumers": ["Pk"], "simple": "El valor de Y que multiplica al error para formar P.", "equation": "Kₚ = 420 %/rad", "technical": "Parámetro de sintonía visible como nodo.", "raw": {"nombre": "Kp", "valor": KP, "unidad": "%/rad"}, "inside": []},
        {"id": "Ki", "symbol": "Kᵢ", "name": "Ganancia integral", "value": "900 %/(rad·s)", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": "Ki", "consumers": ["Ik"], "simple": "Escala el área de error que acumula el integrador.", "equation": "Kᵢ = 900 %/(rad·s)", "technical": "Cada ciclo aporta Kᵢ·eₖ·Δt = +0.468 %.", "raw": {"nombre": "Ki", "valor": KI, "unidad": "%/(rad*s)"}, "inside": []},
        {"id": "Kd", "symbol": "K_d", "name": "Ganancia derivativa", "value": "14 %·s/rad", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": "Kd", "consumers": ["Dk"], "simple": "Convierte la pendiente del error en un aporte de orden.", "equation": "K_d = 14 %·s/rad", "technical": "Dₖ = 14·0.6 = +8.400 %.", "raw": {"nombre": "Kd", "valor": KD, "unidad": "%*s/rad"}, "inside": []},
        {"id": "dt", "symbol": "Δt", "name": "Periodo de muestreo", "value": "0.010 s", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": "dt", "consumers": ["Ik", "Dk"], "simple": "El mismo reloj se usa para integrar (multiplicar) y derivar (dividir).", "equation": "Δt = 0.010 s", "technical": "Un único parámetro consumido por dos operaciones; por eso salen dos electrones con Δt.", "raw": {"nombre": "dt", "valor": DT, "unidad": "s"}, "inside": []},
        {"id": "Imax", "symbol": "I_max", "name": "Límite anti-windup", "value": "±35 %", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["Ik"], "simple": "El máximo que el acumulador integral puede guardar, positivo o negativo.", "equation": "I_max = 35 %", "technical": "Techo interno que evita que Iₖ crezca ilimitadamente cuando el actuador está saturado.", "raw": {"nombre": "I_max", "valor_pct": IMAX, "unidad": "%"}, "inside": []},
    ]


def pid_graph():
    return {
        "id": "pid", "index": "02", "tab": "PID por dentro", "title": "Un PID, tres ideas",
        "summary": "Dentro del controlador: el error se multiplica, se acumula y se deriva. Cada letra es una operación y una variable.",
        "note": "k = 184 · muestra didáctica · valores en % de orden", "width": 1000, "height": 640,
        "nodes": pid_nodes(), "edges": pid_edges(), "variables": pid_variables(),
        "default_select": {"type": "electron", "id": "E-004"}, "focus_time": 0.34,
        "rail_title": "Símbolos en juego", "rail_hint": "Variables moradas = estado; azul = constantes del modelo.",
        "about": "Los términos P, I y D se calculan en paralelo desde el mismo error. La suma solo puede emitir su resultado cuando han llegado los tres aportes.",
    }


# ---------------------------------------------------------------------------
# Grafo 03 · Supervisor de arranque
# ---------------------------------------------------------------------------
def start_nodes():
    return [
        node(
            id="inicio", kind="terminal", tag="INICIO", title="Arranque", color=CYAN, x=20, y=108, w=112, h=58,
            formula="t = 0", simple="Aquí comienza la secuencia: el robot está energizado pero todavía no ha habilitado los motores.",
            equation="estado ← INICIO", technical="Disparador de la rutina de puesta en marcha. Antes de controlar necesita medir condiciones y calibrar sensores; el lazo PID permanece deshabilitado.",
            inputs=["encendido / reset"], outputs=["orden INICIAR"], assigns=[],
            inside=[{"title": "Nivel de supervisor", "text": "Este grafo no calcula el PID: decide si existen condiciones seguras para que el lazo pueda ejecutarse."}],
        ),
        node(
            id="leer_estado", kind="sensor", tag="ADQUIERE · ASIGNA 2", title="Leer batería e IMU", color=CYAN, x=220, y=72, w=204, h=136,
            formula="V_bat ← k_adc·n_adc\nθ₀ ← atan2(aᵧ, a_z)",
            simple="Toma dos fotografías antes de moverse: cuánta energía queda y cuánto se inclina el robot.",
            equation="V_bat = k_adc·n_adc = +12.40 V\nθ₀ = atan2(aᵧ, a_z) = +0.052 rad",
            technical="Lee el ADC de la batería y aplica la escala del divisor resistivo. En paralelo obtiene una primera inclinación del acelerómetro. Crea las variables V_bat y θ₀; todavía no usa el filtro completo ni la calibración fina del giróscopo.",
            inputs=["ADC de batería", "acelerómetro en reposo"], outputs=["V_bat = +12.40 V", "θ₀ = +0.052 rad"], assigns=["v_bat", "theta_init"],
            inside=[
                {"title": "Energía", "text": "El ADC entrega un entero proporcional a la tensión del divisor. La constante k_adc convierte cuentas en voltios. 12.40 V queda por encima del mínimo de 10.8 V."},
                {"title": "Postura inicial", "text": "atan2(aᵧ, a_z) estima el ángulo con la gravedad. Es suficiente para una guarda de arranque; luego el lazo usará la fusión con giróscopo."},
            ],
        ),
        node(
            id="guard_v", kind="decision", tag="¿SE CUMPLE?", title="¿Batería suficiente?", formula="V_bat ≥ 10.8 V", color=AMBER, x=504, y=76, w=184, h=128,
            simple="Pregunta si la batería tiene energía suficiente para empezar. Si no, los motores no deben recibir orden alguna.",
            equation="V_bat = +12.40 V ≥ V_min = 10.8 V → verdadero",
            technical="Guarda de energía. El umbral V_min = 10.8 V protege frente a caídas de tensión que harían impredecible el puente H. En esta muestra la condición es verdadera y el flujo sigue hacia la siguiente comprobación; la rama «No» es una alternativa no ejecutada en la traza.",
            inputs=["V_bat = +12.40 V", "V_min = 10.8 V"], outputs=["Sí: guarda verdadera", "No: batería baja (no tomada)"], assigns=[],
            inside=[{"title": "Qué significa «no»", "text": "No es un error del programa: es una condición de seguridad. La rama de falla lleva al terminal de batería baja y deja los motores apagados."}],
        ),
        node(
            id="guard_t", kind="decision", tag="¿SE CUMPLE?", title="¿Cerca de vertical?", formula="|θ₀| ≤ 0.35 rad", color=AMBER, x=796, y=76, w=184, h=128,
            simple="Comprueba que el robot no esté demasiado inclinado antes de encender el control. Si está caído o muy ladeado, no es momento de habilitar el PID.",
            equation="|θ₀| = |+0.052 rad| ≤ 0.35 rad → verdadero",
            technical="Guarda de postura inicial. El límite angular es 0.35 rad ≈ 20°. Solo si la inclinación medida está dentro de ese intervalo se permite continuar. En la traza registrada la condición es verdadera. La rama «No» conduce a un paro seguro alternativo.",
            inputs=["θ₀ = +0.052 rad", "θ_max = 0.35 rad"], outputs=["Sí: guarda verdadera", "No: fuera de rango (no tomada)"], assigns=[],
            inside=[{"title": "Por qué antes de calibrar", "text": "Primero se descarta una postura claramente insegura. La calibración fina del sesgo del giróscopo se hace inmediatamente después, suponiendo que el robot está quieto y cerca de la vertical."}],
        ),
        node(
            id="calibrar", kind="assign", tag="CALIBRA · ASIGNA", title="Calibrar IMU", color=VIOLET, x=800, y=292, w=186, h=112,
            formula="β ← −media(ω_reposo)",
            simple="Mide el pequeño error fijo del giróscopo cuando el robot está quieto y calcula cuánto restar después.",
            equation="β = −(1/N) Σᵢ₌₀ᴺ⁻¹ ω_reposo,i , N = 120\nβ = −0.012 rad/s",
            technical="Toma 120 muestras consecutivas del giróscopo en reposo. El promedio estima el sesgo de offset y se guarda con signo negativo para compensarlo en cada lectura futura. Es una calibración de cero, no una sintonización de ganancias PID. Requiere que el robot esté inmóvil; el prototipo asume esa condición.",
            inputs=["120 muestras de ω en reposo"], outputs=["β = −0.012 rad/s"], assigns=["beta"],
            inside=[
                {"title": "Por qué promediar", "text": "El ruido blanco tiende a cancelarse en la media, mientras que el offset constante permanece. El promedio de esas muestras es una buena estimación del sesgo."},
                {"title": "Cómo se usa luego", "text": "Cada giro se corrige como ω_corregido = ω_medido − β. En este ejemplo β es negativo, así que restarlo suma +0.012 rad/s a la lectura."},
            ],
        ),
        node(
            id="habilitar", kind="controller", tag="HABILITA · ASIGNA", title="Habilitar PID", color=LIME, x=806, y=466, w=174, h=104,
            formula="on ← 1 ; I ← 0", simple="Con batería y postura aprobadas, enciende el lazo y limpia la memoria del integrador para empezar desde cero.",
            equation="habilitado ← verdadero\nIₖ₋₁ ← 0 %", technical="Última acción del supervisor. Pone habilitado = verdadero y reinicia el acumulador integral para que no herede windup de una ejecución anterior. Desde aquí el temporizador puede llamar al PID cada 10 ms. La variable de estado creada es habilitado; el reinicio de I es parte de la puesta a cero.",
            inputs=["guardas aprobadas", "β = −0.012 rad/s"], outputs=["habilitado = verdadero", "Iₖ₋₁ = 0 %"], assigns=["habilitado"],
            inside=[
                {"title": "Por qué reiniciar I", "text": "Si el robot estuvo caído o hubo un paro previo, el integrador podría guardar un valor viejo. Arrancar con I = 0 evita un empujón inesperado."},
                {"title": "Qué ocurre después", "text": "El lazo del grafo 01 toma el control: lee el IMU calibrado, calcula el error y ejecuta el PID. Este supervisor ilustra la habilitación, no reemplaza las protecciones de tiempo real del firmware."},
            ],
        ),
        node(
            id="falla_bat", kind="terminal", tag="PARO · RAMA NO", title="Batería baja", formula="motores OFF", color=RED, x=252, y=482, w=184, h=68,
            simple="Si la batería no alcanza, la secuencia se detiene aquí y los motores permanecen apagados.",
            equation="V_bat < 10.8 V ⇒ PWM = 0 %, habilitado = falso", technical="Rama alternativa de la guarda de energía. No se ejecutó en la traza mostrada porque la batería estaba en 12.40 V. En un sistema real correspondería señalizar la falla y exigir recarga antes de reintentar.",
            inputs=["No desde ¿Batería suficiente?"], outputs=["paro seguro"], assigns=[], dormant=True,
            inside=[{"title": "Por qué existe", "text": "Un motor con tensión insuficiente puede quedar a medio conmutar y calentar el puente H. Es mejor negar la orden que intentar controlar sin energía garantizada."}],
        ),
        node(
            id="falla_tilt", kind="terminal", tag="PARO · RAMA NO", title="Fuera de rango", formula="motores OFF", color=RED, x=530, y=482, w=184, h=68,
            simple="Si el robot está demasiado inclinado al arrancar, no se habilita el PID: primero hay que colocarlo cerca de la vertical.",
            equation="|θ₀| > 0.35 rad ⇒ PWM = 0 %, habilitado = falso", technical="Rama alternativa de la guarda de postura. No se ejecutó en la traza mostrada porque |θ₀| = 0.052 rad. El PID no debe intentar recuperar un robot tendido desde una postura arbitraria sin una estrategia específica.",
            inputs=["No desde ¿Cerca de vertical?"], outputs=["paro seguro"], assigns=[], dormant=True,
            inside=[{"title": "Diferencia con el lazo", "text": "El PID corrige pequeños errores mientras el robot está de pie. Esta guarda impide que el controlador reciba una condición inicial para la que no fue diseñado."}],
        ),
    ]


def start_edges():
    return [
        edge("inicio", "leer_estado", CYAN, 0.62, P_START, from_port=[132, 140], to_port=[220, 140]),
        edge("leer_estado", "guard_v", CYAN, 0.55, P_BAT, from_port=[424, 140], to_port=[504, 140]),
        edge("guard_v", "guard_t", LIME, 0.56, P_GUARD_V, from_port=[688, 140], to_port=[796, 140]),
        edge("guard_t", "calibrar", LIME, 0.62, P_GUARD_T, from_port=[888, 204], to_port=[888, 292]),
        edge("calibrar", "habilitar", VIOLET, 0.62, P_BETA, from_port=[893, 404], to_port=[893, 466]),
        edge("guard_v", "falla_bat", RED, 0.55, payload("falla", "V_bat < 10.8 V", "rama no ejecutada", "Alternativa de seguridad que no se tomó en esta muestra.", {"condicion": "V_bat < 10.8 V", "observado_v": VBAT}, "", "No"), from_port=[596, 204], via=[[596, 248], [300, 248], [300, 482]], to_port=[300, 482], executed=False, alternative=True),
        edge("guard_t", "falla_tilt", RED, 0.55, payload("falla", "|θ₀| > 0.35 rad", "rama no ejecutada", "Alternativa de seguridad que no se tomó en esta muestra.", {"condicion": "abs(theta0) > 0.35 rad", "observado_rad": THETA}, "", "No"), from_port=[980, 140], via=[[980, 236], [580, 236], [580, 482]], to_port=[580, 482], executed=False, alternative=True),
    ]


def start_variables():
    return [
        {"id": "v_bat", "symbol": "V_bat", "name": "Tensión de batería", "value": f"{num(VBAT, 2)} V", "group": "signal", "color": CYAN, "kind": "medido", "event": "creada", "origin": "leer_estado", "consumers": ["guard_v"], "simple": "La energía disponible medida en voltios, calculada desde el ADC.", "equation": "V_bat = +12.40 V", "technical": "Tensión estimada de la batería. La guarda la compara con V_min = 10.8 V.", "raw": {"nombre": "V_bat", "valor_v": VBAT, "unidad": "V", "k": K}, "inside": [{"title": "No es el PWM", "text": "Es una tensión de alimentación; se mide para decidir si es seguro arrancar, no para modular la potencia del motor."}]},
        {"id": "theta_init", "symbol": "θ₀", "name": "Inclinación inicial", "value": f"{num(THETA)} rad", "group": "signal", "color": CYAN, "kind": "medido", "event": "creada", "origin": "leer_estado", "consumers": ["guard_t"], "simple": "Cuánto se inclina el robot justo antes de arrancar, medido con el acelerómetro.", "equation": "θ₀ = +0.052 rad ≈ +2.98°", "technical": "Primera estimación angular obtenida con atan2(aᵧ,a_z). Sirve para la guarda de postura; el control en marcha usará el filtro con giróscopo.", "raw": {"nombre": "theta_0", "valor_rad": THETA, "unidad": "rad"}, "inside": [{"title": "Solo para decidir", "text": "θ₀ no se usa como error de control en este diagrama; solo responde si el robot está cerca de la vertical."}]},
        {"id": "beta", "symbol": "β", "name": "Sesgo del giróscopo", "value": f"{num(BETA)} rad/s", "group": "signal", "color": VIOLET, "kind": "calibrado", "event": "creada", "origin": "calibrar", "consumers": ["habilitar"], "simple": "El pequeño error fijo del giróscopo en reposo, guardado para compensarlo.", "equation": "β = −mean(ω_reposo[0…119]) = −0.012 rad/s", "technical": "Estimación del offset a partir de 120 muestras inmóviles. Se almacena con signo negativo para restarlo de las lecturas futuras.", "raw": {"nombre": "beta", "valor_rad_s": BETA, "unidad": "rad/s", "N": 120}, "inside": [{"title": "Señal lenta", "text": "El sesgo cambia con temperatura y envejecimiento; por eso conviene recalibrar en reposo al arrancar."}]},
        {"id": "habilitado", "symbol": "on", "name": "Lazo habilitado", "value": "verdadero", "group": "signal", "color": LIME, "kind": "estado", "event": "creada", "origin": "habilitar", "consumers": [], "simple": "Marca que el arranque terminó bien y el PID puede gobernar los motores.", "equation": "habilitado = verdadero ; Iₖ₋₁ = 0 %", "technical": "Bandera booleana de habilitación del lazo. Su puesta a verdadero reinicia además el integrador a cero para evitar windup heredado.", "raw": {"nombre": "habilitado", "valor": True, "tipo": "bool", "I_prev_pct": 0}, "inside": [{"title": "Fin de la secuencia", "text": "Con la bandera activa, el temporizador de 10 ms puede invocar el ciclo PID del grafo 01."}]},
        {"id": "vmin", "symbol": "V_min", "name": "Tensión mínima", "value": "10.8 V", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["guard_v"], "simple": "El mínimo de batería que se exige para arrancar.", "equation": "V_min = 10.8 V", "technical": "Umbral de la guarda de energía. V_bat = 12.40 V lo supera.", "raw": {"nombre": "V_min", "valor_v": 10.8, "unidad": "V"}, "inside": []},
        {"id": "tmax", "symbol": "θ_max", "name": "Inclinación máxima de arranque", "value": "0.35 rad", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["guard_t"], "simple": "Cuánto puede inclinarse el robot antes de considerar inseguro habilitar el PID.", "equation": "θ_max = 0.35 rad ≈ 20.05°", "technical": "Umbral de la guarda de postura. |θ₀| = 0.052 rad está dentro del intervalo permitido.", "raw": {"nombre": "theta_max", "valor_rad": 0.35, "unidad": "rad"}, "inside": []},
        {"id": "ncal", "symbol": "N", "name": "Muestras de calibración", "value": "120", "group": "param", "color": AMBER, "kind": "constante", "event": "fija", "origin": None, "consumers": ["calibrar"], "simple": "Cuántas lecturas quietas se promedian para estimar el sesgo del giróscopo.", "equation": "N = 120 muestras", "technical": "Ventana de promedio durante la calibración de cero. No cambia la dinámica del PID.", "raw": {"nombre": "N", "valor": 120, "unidad": "muestras"}, "inside": []},
    ]


def start_graph():
    return {
        "id": "arranque", "index": "03", "tab": "Arranque seguro", "title": "Permiso para controlar",
        "summary": "Un diagrama de decisión: primero energía, luego postura, después calibración. Solo al final se habilita el PID.",
        "note": "Traza registrada · rama feliz · los caminos «No» son alternativas", "width": 1000, "height": 620,
        "nodes": start_nodes(), "edges": start_edges(), "variables": start_variables(),
        "default_select": {"type": "electron", "id": "E-005"}, "focus_time": 2.50,
        "rail_title": "Variables y guardas", "rail_hint": "Las ramas rojas no se recorrieron en esta grabación.",
        "about": "Forma de decisión: el rombo pregunta, las ramas «Sí» continúan la puesta en marcha y las ramas «No» llevarían a un paro seguro.",
    }


def construir_datos():
    grafos = [main_graph(), pid_graph(), start_graph()]
    for grafo in grafos:
        # Validación mínima y asignación estable de identificadores.
        ids = {n["id"] for n in grafo["nodes"]}
        assert len(ids) == len(grafo["nodes"]), grafo["id"]
        siguiente = 1
        for ar in grafo["edges"]:
            assert ar["from"] in ids and ar["to"] in ids, ar
            if ar["executed"]:
                ar["id"] = f"E-{siguiente:03d}"
                siguiente += 1
        vars_ = {v["id"] for v in grafo["variables"]}
        for nodo in grafo["nodes"]:
            for v in nodo.get("assigns", []):
                assert v in vars_, (grafo["id"], nodo["id"], v)
        for var in grafo["variables"]:
            if var.get("source") or var.get("group") == "param":
                var["source"] = True
        grafo["electrones"] = sum(ar["executed"] for ar in grafo["edges"])
    return deepcopy({"version": VERSION, "orden": [g["id"] for g in grafos], "grafos": {g["id"]: g for g in grafos}})


if __name__ == "__main__":
    import json
    print(json.dumps(construir_datos(), ensure_ascii=False, indent=2))
