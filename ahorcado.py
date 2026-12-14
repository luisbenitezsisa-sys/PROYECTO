import os
import json
import random
import math
import tkinter as tk
from tkinter import messagebox

# ============================================================
# CAPA 1: DATOS
# ============================================================

CARPETA_ACTUAL = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_PALABRAS = os.path.join(CARPETA_ACTUAL, "palabras.txt")
ARCHIVO_HISTORIAL = os.path.join(CARPETA_ACTUAL, "historial_jugadores.json")

MAX_FALLOS = 8
VICTORIAS_POR_NIVEL = 1

NIVELES = [
    {"nombre": "NOVATO", "recompensa": "Insignia de principiante", "monedas": 10},
    {"nombre": "APRENDIZ", "recompensa": "Insignia de aprendiz", "monedas": 20},
    {"nombre": "EXPLORADOR", "recompensa": "Insignia de explorador", "monedas": 30},
    {"nombre": "EXPERTO", "recompensa": "Insignia de experto", "monedas": 40},
    {"nombre": "MAESTRO", "recompensa": "Insignia de maestro", "monedas": 50},
]


def limpiar_palabra(texto):
    """Elimina espacios, convierte a mayúsculas y quita tildes."""
    palabra = texto.strip().upper()
    reemplazos = {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U"}
    for con_tilde, sin_tilde in reemplazos.items():
        palabra = palabra.replace(con_tilde, sin_tilde)
    return palabra


def cargar_palabras(ruta_archivo):
    """Lee las palabras válidas desde palabras.txt."""
    palabras = []
    if not os.path.exists(ruta_archivo):
        return palabras

    try:
        with open(ruta_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                palabra = limpiar_palabra(linea)
                if palabra and palabra.isalpha():
                    palabras.append(palabra)
    except OSError:
        return []

    return palabras


def cargar_historial():
    """Carga los perfiles de jugadores guardados."""
    try:
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        if isinstance(datos, dict) and isinstance(datos.get("jugadores"), dict):
            return datos
    except (OSError, ValueError, TypeError):
        pass
    return {"jugadores": {}}


def guardar_historial():
    """Guarda todos los perfiles en un archivo JSON."""
    try:
        with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as archivo:
            json.dump(historial, archivo, ensure_ascii=False, indent=4)
    except OSError:
        messagebox.showwarning(
            "No se pudo guardar",
            "La partida continúa, pero no se pudo guardar el historial."
        )


def crear_perfil(nombre):
    """Crea las estadísticas iniciales de un jugador."""
    return {
        "nombre": nombre,
        "partidas": 0,
        "victorias": 0,
        "derrotas": 0,
        "nivel": 1,
        "victorias_nivel": 0,
        "monedas": 0,
        "ayudas": 0,
        "insignias": [],
        "campaña_completada": False,
    }


def nombre_nivel(numero):
    """Devuelve el nombre del nivel indicado."""
    numero = max(1, min(numero, len(NIVELES)))
    return NIVELES[numero - 1]["nombre"]


# ============================================================
# CAPA 2: LÓGICA DEL JUEGO
# ============================================================

lista_palabras = []
historial = {"jugadores": {}}
jugador_actual = None

palabra_secreta = ""
palabra_anterior = ""
fallos = 0
letras_probadas = []
juego_terminado = False
avance_nivelado = False

# Referencias de la interfaz
ventana = None
pantalla_inicio = None
pantalla_juego = None
lista_jugadores_ui = None


def elegir_palabra_nueva():
    """Elige una palabra aleatoria evitando repetir la anterior si es posible."""
    opciones = [p for p in lista_palabras if p != palabra_anterior]
    return random.choice(opciones if opciones else lista_palabras)


def iniciar_partida():
    """Prepara una nueva palabra sin borrar el progreso del jugador."""
    global palabra_secreta, palabra_anterior, fallos
    global letras_probadas, juego_terminado, avance_nivelado

    palabra_secreta = elegir_palabra_nueva()
    palabra_anterior = palabra_secreta
    fallos = 0
    letras_probadas = []
    juego_terminado = False
    avance_nivelado = False


def obtener_palabra_oculta():
    """Muestra las letras acertadas y oculta las restantes."""
    return " ".join(
        letra if letra in letras_probadas else "_"
        for letra in palabra_secreta
    )


def evaluar_letra(entrada):
    """Valida una letra y devuelve el estado y el mensaje."""
    global fallos, juego_terminado

    if juego_terminado:
        return "terminado", ""

    letra = limpiar_palabra(entrada)

    if len(letra) != 1 or not letra.isalpha():
        return "invalida", "Escribe solamente una letra."

    if letra in letras_probadas:
        return "repetida", f"La letra {letra} ya fue utilizada."

    letras_probadas.append(letra)

    if letra in palabra_secreta:
        if all(letra_secreta in letras_probadas for letra_secreta in palabra_secreta):
            juego_terminado = True
            return "gana", "¡Felicidades! Descubriste la palabra."
        return "acierto", f"¡Muy bien! La letra {letra} sí está."

    fallos += 1
    if fallos >= MAX_FALLOS:
        fallos = MAX_FALLOS
        juego_terminado = True
        return "pierde", f"Se terminaron los intentos. La palabra era: {palabra_secreta}"

    return "fallo", f"La letra {letra} no está. ¡Sigue intentando!"


def registrar_victoria():
    """Suma la victoria y entrega la recompensa cuando se completa un nivel."""
    global avance_nivelado

    jugador_actual["partidas"] += 1
    jugador_actual["victorias"] += 1
    jugador_actual["victorias_nivel"] += 1

    # Después de completar el último nivel, se siguen contando victorias,
    # pero no se vuelve a entregar la recompensa final.
    if jugador_actual.get("campaña_completada", False):
        guardar_historial()
        return

    nivel_actual = jugador_actual["nivel"]
    nivel_info = NIVELES[nivel_actual - 1]

    if jugador_actual["victorias_nivel"] >= VICTORIAS_POR_NIVEL:
        jugador_actual["victorias_nivel"] = 0
        jugador_actual["monedas"] += nivel_info["monedas"]
        jugador_actual["ayudas"] = jugador_actual.get("ayudas", 0) + 1

        if nivel_info["recompensa"] not in jugador_actual["insignias"]:
            jugador_actual["insignias"].append(nivel_info["recompensa"])

        if nivel_actual < len(NIVELES):
            jugador_actual["nivel"] += 1
            avance_nivelado = True
        else:
            # Se completa la campaña y se entrega la recompensa final una sola vez.
            jugador_actual["nivel"] = len(NIVELES)
            jugador_actual["campaña_completada"] = True
            avance_nivelado = True

    guardar_historial()


def registrar_derrota():
    jugador_actual["partidas"] += 1
    jugador_actual["derrotas"] += 1
    guardar_historial()


# ============================================================
# CAPA 3: PRESENTACIÓN
# ============================================================

# Tema visual: arcade colorido y moderno
FONDO = "#D8EEF5"
PANEL = "#FFFFFF"
PANEL_INTERNO = "#EAF5F8"
BLANCO = "#173B53"
TEXTO_SUAVE = "#456477"
AZUL = "#087F8C"
VERDE = "#087A50"
ROJO = "#B62F4C"
NARANJA = "#A65A08"
MORADO = "#6943A8"
ROSA = "#A34876"
AMARILLO = "#9A5900"
TURQUESA = "#13A89E"

canvas_ahorcado = None
lbl_palabra = None
lbl_fallos = None
lbl_mensaje = None
lbl_estado = None
lbl_nivel = None
lbl_jugador = None
lbl_monedas = None
entrada_letra = None
btn_enviar = None
btn_siguiente = None
btn_ayuda = None
lbl_ayudas = None
canvas_progreso = None
fallos_dibujados = 0
animacion_ahorcado_id = None


def dibujar_ahorcado(canvas, num_fallos, animar=False):
    """Robot de rescate con volumen simulado y montaje animado en ocho etapas."""
    global animacion_ahorcado_id
    if animacion_ahorcado_id is not None:
        try:
            canvas.after_cancel(animacion_ahorcado_id)
        except tk.TclError:
            pass
        animacion_ahorcado_id = None

    def pintar(t=1):
        canvas.delete('all')
        canvas.configure(bg='#17265B')
        for y in range(0, 285, 5):
            k = y / 285
            color = '#%02x%02x%02x' % (int(217-83*k), int(245-54*k), int(249-39*k))
            canvas.create_rectangle(0,y,235,y+5,fill=color,outline='')
        canvas.create_oval(145,48,209,112,fill='#FFF0C7',outline='')
        for x in range(0,235,32):
            canvas.create_line(x,120,x,246,fill='#B3D8E3',width=1)
        canvas.create_rectangle(0,246,235,285,fill='#9CBCCB',outline='')
        # Estructura metálica del reto y cable de suspensión del robot.
        canvas.create_oval(12,251,222,269,fill='#18234B',outline='')
        canvas.create_rectangle(16,253,219,261,fill='#7188A9',outline='#D5E9FF')
        canvas.create_rectangle(22,29,34,253,fill='#7188A9',outline='#D5E9FF',width=2)
        canvas.create_rectangle(22,29,161,40,fill='#91A8C7',outline='#D5E9FF',width=2)
        canvas.create_line(30,75,65,36,fill='#91A8C7',width=7)
        canvas.create_line(25,43,25,249,fill='#E5F5FF',width=2)
        balanceo = 9 * math.sin(t * math.pi * 4) * (1-t) if animar else 0
        if num_fallos:
            canvas.create_line(151,40,151+balanceo,59,fill='#FFD166',width=3)
            canvas.create_oval(147,35,155,43,fill='#D5E9FF',outline='#405575')
        canvas.create_text(117,15,text=f'ROBOT • {num_fallos}/8',fill='#17445B',font=('Arial',10,'bold'))
        def pieza(n, dibujo):
            if num_fallos < n: return
            antes=set(canvas.find_all())
            dibujo()
            for item in set(canvas.find_all())-antes:
                # Reducir el robot para dejar espacio a la estructura y al cable.
                canvas.scale(item, 0, 0, 0.82, 0.82)
                canvas.move(item, 56 + balanceo, 33)
                if animar and n == num_fallos and n != 1:
                    canvas.move(item, 0, -12*(1-t))
        def metal(x1,y1,x2,y2):
            canvas.create_rectangle(x1+3,y1+3,x2+3,y2+3,fill='#111B39',outline='')
            canvas.create_rectangle(x1,y1,x2,y2,fill='#7188A9',outline='#D5E9FF',width=2)
            canvas.create_rectangle(x1+3,y1+3,x2-3,y1+7,fill='#E5F5FF',outline='')
            canvas.create_rectangle(x2-6,y1+8,x2-2,y2-3,fill='#405575',outline='')
        def casco():
            canvas.create_oval(79,38,158,111,fill='#111B39',outline='')
            canvas.create_oval(75,32,154,105,fill='#91A8C7',outline='#E1F4FF',width=3)
            canvas.create_arc(81,38,148,99,start=25,extent=125,style=tk.ARC,outline='white',width=3)
            metal(69,57,82,83); metal(148,57,161,83)
            canvas.create_rectangle(87,52,142,86,fill='#142B50',outline='#42D6FF',width=2)
            for x in (102,127):
                canvas.create_oval(x-5,60,x+5,70,fill='#FFCA66' if num_fallos>=7 else '#54F0D1',outline='')
            canvas.create_line(107,78,122,78,fill='#BCEEFF',width=2)
        def torso():
            metal(105,100,125,117)
            canvas.create_polygon(83,113,147,113,155,130,142,174,88,174,75,130,fill='#7188A9',outline='#E1F4FF',width=2)
            canvas.create_polygon(83,113,147,113,139,126,91,126,fill='#D8E9FF',outline='')
            canvas.create_polygon(147,127,155,130,142,174,130,174,fill='#405575',outline='')
            canvas.create_oval(101,131,129,159,fill='#173D65',outline='#D5E9FF',width=2)
            canvas.create_oval(107,137,123,153,fill='#54F0D1',outline='')
        def brazo(x):
            canvas.create_oval(x-10,115,x+10,135,fill='#526C91',outline='#D5E9FF',width=2)
            metal(x-8,133,x+8,157)
            canvas.create_oval(x-8,153,x+8,169,fill='#283C62',outline='#A9C7E9',width=2)
            metal(x-9,167,x+9,188)
            canvas.create_oval(x-9,185,x+9,201,fill='#A8BED8',outline='#E1F4FF')
        def pierna(x):
            metal(x-12,180,x+12,207)
            canvas.create_oval(x-9,201,x+9,219,fill='#283C62',outline='#A9C7E9',width=2)
            metal(x-11,216,x+11,239)
            metal(x-15,237,x+15,248)
        pieza(1, casco)
        pieza(2, torso)
        pieza(3, lambda: brazo(64))
        pieza(4, lambda: brazo(166))
        pieza(5, lambda: metal(91,174,139,185))
        pieza(6, lambda: pierna(100))
        pieza(7, lambda: pierna(130))
        def final():
            canvas.create_line(95,72,108,72,fill='#FF6685',width=3)
            canvas.create_line(121,72,134,72,fill='#FF6685',width=3)
        pieza(8, final)
        if num_fallos >= 8:
            canvas.create_text(117,275,text="¡INTÉNTALO DE NUEVO!",fill="#633B00",font=("Arial",9,"bold"))
        if animar and t < 1:
            for x,y in ((35,70),(200,95),(40,210),(195,220)):
                r=3+8*t
                canvas.create_line(x-r,y,x+r,y,fill='#FFD166',width=2)
                canvas.create_line(x,y-r,x,y+r,fill='#FFD166',width=2)
    def paso(i=0):
        global animacion_ahorcado_id
        pintar(min(1,i/12))
        animacion_ahorcado_id = canvas.after(30,lambda: paso(i+1)) if i<12 else None
    if animar: paso()
    else: pintar()

def actualizar_pantalla(mensaje="", color_mensaje=TEXTO_SUAVE):
    """Actualiza el tablero y los datos del jugador."""
    global fallos_dibujados
    nuevo_error = fallos > fallos_dibujados
    dibujar_ahorcado(canvas_ahorcado, fallos, animar=nuevo_error)
    fallos_dibujados = fallos
    lbl_palabra.config(text=obtener_palabra_oculta())
    lbl_fallos.config(text=f"ERRORES: {fallos} / {MAX_FALLOS}")

    if fallos >= 6:
        lbl_fallos.config(fg=ROJO)
    elif fallos >= 4:
        lbl_fallos.config(fg=NARANJA)
    else:
        lbl_fallos.config(fg=AZUL)

    nivel = jugador_actual["nivel"]
    nombre = nombre_nivel(nivel)
    progreso_nivel = jugador_actual["victorias_nivel"]
    lbl_jugador.config(text=f"JUGADOR: {jugador_actual['nombre']}")
    lbl_nivel.config(
        text=f"NIVEL {nivel}: {nombre}  |  VICTORIAS: {progreso_nivel}/{VICTORIAS_POR_NIVEL}"
    )
    lbl_monedas.config(text=f"🪙  {jugador_actual['monedas']} MONEDAS")
    lbl_ayudas.config(text=f"✨  AYUDAS DISPONIBLES: {jugador_actual.get('ayudas', 0)}")
    if canvas_progreso is not None:
        canvas_progreso.delete("all")
        ancho = 300
        canvas_progreso.create_rectangle(0, 0, ancho, 13, fill="#B9DCE4", outline="")
        proporcion = min(1, progreso_nivel / VICTORIAS_POR_NIVEL)
        canvas_progreso.create_rectangle(
            0, 0, ancho * proporcion, 13, fill=TURQUESA, outline=""
        )
    btn_ayuda.config(
        state="normal" if not juego_terminado and jugador_actual.get("ayudas", 0) > 0 else "disabled",
        bg="#7353BA" if jugador_actual.get("ayudas", 0) > 0 else "#E0E6EB"
    )
    lbl_mensaje.config(text=mensaje, fg=color_mensaje)

    if juego_terminado:
        entrada_letra.config(state="disabled")
        btn_enviar.config(state="disabled")
        btn_siguiente.config(state="normal")
        btn_siguiente.config(
            text="CONTINUAR AL SIGUIENTE NIVEL" if avance_nivelado else "SIGUIENTE PALABRA"
        )
        if palabra_esta_completa():
            lbl_estado.config(text="¡PALABRA DESCUBIERTA!", fg=VERDE)
        else:
            lbl_estado.config(text="FIN DE LA PARTIDA", fg=ROJO)
    else:
        entrada_letra.config(state="normal")
        btn_enviar.config(state="normal")
        btn_siguiente.config(state="disabled")
        lbl_estado.config(text="¡TÚ PUEDES DESCUBRIRLA!", fg=AZUL)
        entrada_letra.focus_set()


def palabra_esta_completa():
    return all(letra in letras_probadas for letra in palabra_secreta)


def al_enviar_letra(evento=None):
    """Procesa la letra y registra el resultado en el perfil."""
    if juego_terminado:
        return

    texto = entrada_letra.get()
    entrada_letra.delete(0, tk.END)
    estado, mensaje = evaluar_letra(texto)

    colores = {
        "acierto": VERDE, "gana": VERDE,
        "fallo": ROJO, "pierde": ROJO,
        "invalida": NARANJA, "repetida": NARANJA,
    }

    if estado == "gana":
        nivel_antes = jugador_actual["nivel"]
        registrar_victoria()
        if avance_nivelado:
            nivel_completado = NIVELES[nivel_antes - 1]
            recompensa = nivel_completado["recompensa"]
            monedas = nivel_completado["monedas"]

            if nivel_antes < len(NIVELES):
                mensaje = (
                    f"¡FELICIDADES, {jugador_actual['nombre'].upper()}! "
                    f"¡Completaste el nivel {nivel_antes}!\\n"
                    f"Recompensa: {recompensa}, {monedas} monedas y 1 ayuda.\\n"
                    f"¡Vamos al siguiente nivel: {nombre_nivel(jugador_actual['nivel'])}!"
                )
                messagebox.showinfo(
                    "¡NIVEL COMPLETADO!",
                    f"¡Excelente trabajo, {jugador_actual['nombre']}!\\n\\n"
                    f"Has superado el nivel {nivel_antes}.\\n"
                    f"Recompensa: {recompensa} + {monedas} monedas + 1 ayuda.\\n\\n"
                    f"¡Vamos al siguiente nivel: {nombre_nivel(jugador_actual['nivel'])}!"
                )
            else:
                mensaje = (
                    f"¡FELICIDADES, {jugador_actual['nombre'].upper()}! "
                    f"¡Has completado todos los niveles! Eres MAESTRO."
                )
                messagebox.showinfo(
                    "¡ERES UN MAESTRO!",
                    f"¡Increíble, {jugador_actual['nombre']}!\\n\\n"
                    f"Has completado todos los niveles y ganado la insignia de maestro.\\n"
                    f"Recompensa: {recompensa} + {monedas} monedas + 1 ayuda."
                )
        else:
            faltan = VICTORIAS_POR_NIVEL - jugador_actual["victorias_nivel"]
            mensaje = f"¡Muy bien! Ganaste esta ronda. Te falta(n) {faltan} victoria(s) para completar el nivel."
    elif estado == "pierde":
        registrar_derrota()

    actualizar_pantalla(mensaje, colores.get(estado, TEXTO_SUAVE))


def usar_ayuda():
    """Consume una ayuda ganada y revela una letra de la palabra actual."""
    global juego_terminado
    if juego_terminado:
        return

    ayudas = jugador_actual.get("ayudas", 0)
    if ayudas <= 0:
        messagebox.showinfo("Sin ayudas", "Completa un nivel para ganar una ayuda.")
        actualizar_pantalla("No tienes ayudas disponibles.", NARANJA)
        return

    letras_ocultas = sorted(set(palabra_secreta) - set(letras_probadas))
    if not letras_ocultas:
        actualizar_pantalla("¡Ya descubriste todas las letras!", VERDE)
        return

    letra_revelada = random.choice(letras_ocultas)
    letras_probadas.append(letra_revelada)
    jugador_actual["ayudas"] = ayudas - 1

    if palabra_esta_completa():
        juego_terminado = True
        mensaje = f"¡La ayuda reveló la última letra: {letra_revelada}! ¡Palabra descubierta!"
        nivel_antes = jugador_actual["nivel"]
        registrar_victoria()
        if avance_nivelado and nivel_antes < len(NIVELES):
            mensaje += f" ¡Felicidades! Pasaste al nivel {nombre_nivel(jugador_actual['nivel'])}."
            messagebox.showinfo(
                "¡NIVEL COMPLETADO!",
                f"¡Excelente, {jugador_actual['nombre']}!\n\n"
                f"Completaste el nivel {nivel_antes}.\n"
                f"Ganaste {NIVELES[nivel_antes - 1]['monedas']} monedas y 1 ayuda.\n\n"
                f"¡Vamos al siguiente nivel: {nombre_nivel(jugador_actual['nivel'])}!"
            )
        elif avance_nivelado:
            mensaje += " ¡Completaste todos los niveles! Eres MAESTRO."
            messagebox.showinfo(
                "¡ERES UN MAESTRO!",
                f"¡Increíble, {jugador_actual['nombre']}!\n\n"
                "Has completado todos los niveles y ganado tu recompensa final."
            )
    else:
        mensaje = f"¡Ayuda utilizada! La letra {letra_revelada} fue revelada."

    guardar_historial()
    actualizar_pantalla(mensaje, VERDE)


def al_reiniciar_juego():
    """Prepara la siguiente palabra."""
    iniciar_partida()
    entrada_letra.config(state="normal")
    entrada_letra.delete(0, tk.END)
    actualizar_pantalla("¡Nuevo reto! Adivina la palabra y consigue recompensas.", TEXTO_SUAVE)


def mostrar_historial():
    """Abre una ventana con el historial de todos los jugadores."""
    ventana_historial = tk.Toplevel(ventana)
    ventana_historial.title("Historial de jugadores")
    ventana_historial.geometry("600x420")
    ventana_historial.configure(bg=FONDO)
    ventana_historial.transient(ventana)

    tk.Label(
        ventana_historial, text="HISTORIAL DE JUGADORES",
        font=("Arial", 17, "bold"), bg=FONDO, fg=BLANCO
    ).pack(pady=(18, 5))

    tk.Label(
        ventana_historial, text="Clasificación según victorias acumuladas",
        font=("Arial", 9), bg=FONDO, fg=TEXTO_SUAVE
    ).pack(pady=(0, 12))

    marco = tk.Frame(ventana_historial, bg=PANEL, padx=12, pady=12)
    marco.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 18))

    lista = tk.Listbox(
        marco, font=("Consolas", 10), bg=PANEL_INTERNO, fg=BLANCO,
        selectbackground="#0369A1", relief=tk.FLAT, height=12
    )
    lista.pack(fill=tk.BOTH, expand=True)

    jugadores = sorted(
        historial["jugadores"].values(),
        key=lambda j: (j.get("victorias", 0), j.get("monedas", 0)),
        reverse=True
    )

    if not jugadores:
        lista.insert(tk.END, "Todavía no hay jugadores registrados.")
    else:
        for posicion, datos in enumerate(jugadores, start=1):
            nombre = datos.get("nombre", "Jugador")
            nivel = datos.get("nivel", 1)
            victorias = datos.get("victorias", 0)
            partidas = datos.get("partidas", 0)
            monedas = datos.get("monedas", 0)
            linea = (
                f"{posicion:>2}. {nombre:<18.18} "
                f"Nivel {nivel} - {nombre_nivel(nivel):<10} "
                f"Victorias: {victorias:<3} Partidas: {partidas:<3} Monedas: {monedas}"
            )
            lista.insert(tk.END, linea)

    tk.Button(
        ventana_historial, text="CERRAR",
        font=("Arial", 9, "bold"), bg="#334155", fg=BLANCO,
        activebackground="#475569", relief=tk.FLAT,
        padx=20, pady=8, command=ventana_historial.destroy
    ).pack(pady=(0, 15))


def iniciar_como_nuevo(entrada_nombre):
    """Registra un jugador nuevo con un nombre."""
    nombre = entrada_nombre.get().strip()
    if not nombre:
        messagebox.showwarning("Falta el nombre", "Escribe tu nombre para crear el jugador.")
        return

    clave = nombre.casefold()
    if clave in historial["jugadores"]:
        messagebox.showinfo(
            "Jugador existente",
            "Ese nombre ya está registrado. Selecciónalo en la lista para continuar."
        )
        return

    perfil = crear_perfil(nombre)
    historial["jugadores"][clave] = perfil
    guardar_historial()
    seleccionar_jugador(clave)


def continuar_jugador():
    """Abre el perfil seleccionado en la lista de jugadores."""
    seleccion = lista_jugadores_ui.curselection()
    if not seleccion:
        messagebox.showwarning("Selecciona un jugador", "Elige tu nombre de la lista.")
        return

    clave = lista_jugadores_ui.get(seleccion[0])
    seleccionar_jugador(clave)


def seleccionar_jugador(clave):
    """Carga un perfil y entra al juego."""
    global jugador_actual
    jugador_actual = historial["jugadores"][clave]
    jugador_actual.setdefault("ayudas", 0)
    pantalla_inicio.pack_forget()
    pantalla_juego.pack(fill=tk.BOTH, expand=True)
    al_reiniciar_juego()


def crear_pantalla_inicio():
    """Pantalla inicial con tarjetas coloridas y acceso al historial."""
    global pantalla_inicio, lista_jugadores_ui

    pantalla_inicio = tk.Frame(ventana, bg=FONDO)
    pantalla_inicio.pack(fill=tk.BOTH, expand=True)

    franja = tk.Frame(pantalla_inicio, bg="#087F8C", height=8)
    franja.pack(fill=tk.X)

    tk.Label(
        pantalla_inicio, text="🎯  ¡EL GRAN DESAFÍO DEL AHORCADO!  🎯",
        font=("Arial", 23, "bold"), bg=FONDO, fg=AMARILLO
    ).pack(pady=(25, 7))

    tk.Label(
        pantalla_inicio,
        text="Adivina palabras • supera niveles • gana monedas • consigue insignias",
        font=("Segoe UI", 11, "bold"), bg=FONDO, fg=TEXTO_SUAVE
    ).pack(pady=(0, 22))

    contenido = tk.Frame(pantalla_inicio, bg=FONDO)
    contenido.pack(fill=tk.BOTH, expand=True, padx=42, pady=5)

    # Tarjeta para nuevos jugadores.
    panel_nuevo = tk.Frame(
        contenido, bg="#FFFFFF", padx=24, pady=22,
        highlightthickness=2, highlightbackground="#9AD9E3"
    )
    panel_nuevo.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

    tk.Label(
        panel_nuevo, text="🚀", font=("Arial", 30),
        bg="#FFFFFF", fg="#173B53"
    ).pack(anchor="w")

    tk.Label(
        panel_nuevo, text="NUEVA AVENTURA",
        font=("Arial", 14, "bold"), bg="#FFFFFF", fg=AZUL
    ).pack(anchor="w", pady=(3, 12))

    tk.Label(
        panel_nuevo, text="Crea tu jugador y comienza desde el nivel NOVATO.",
        font=("Arial", 9), bg="#FFFFFF", fg="#173B53",
        wraplength=300, justify="left"
    ).pack(anchor="w", pady=(0, 12))

    entrada_nombre = tk.Entry(
        panel_nuevo, font=("Arial", 12, "bold"), bg="#FFFFFF",
        fg="#182044", insertbackground="#182044", relief=tk.FLAT
    )
    entrada_nombre.pack(fill=tk.X, ipady=9, pady=(0, 13))

    tk.Button(
        panel_nuevo, text="✨  CREAR JUGADOR Y JUGAR",
        font=("Segoe UI", 10, "bold"), bg="#087F8C", fg="#FFFFFF",
        activebackground="#9AD9E3", relief=tk.FLAT,
        padx=12, pady=12, cursor="hand2",
        command=lambda: iniciar_como_nuevo(entrada_nombre)
    ).pack(fill=tk.X)

    # Tarjeta para jugadores que ya tienen progreso.
    panel_antiguo = tk.Frame(
        contenido, bg="#FFFFFF", padx=24, pady=22,
        highlightthickness=2, highlightbackground="#F2C69A"
    )
    panel_antiguo.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(12, 0))

    tk.Label(
        panel_antiguo, text="🏆", font=("Arial", 30),
        bg="#FFFFFF", fg="#173B53"
    ).pack(anchor="w")

    tk.Label(
        panel_antiguo, text="CONTINUAR AVENTURA",
        font=("Arial", 14, "bold"), bg="#FFFFFF", fg=ROSA
    ).pack(anchor="w", pady=(3, 12))

    tk.Label(
        panel_antiguo, text="Elige tu perfil para recuperar tu nivel y tus premios.",
        font=("Arial", 9), bg="#FFFFFF", fg="#173B53",
        wraplength=300, justify="left"
    ).pack(anchor="w", pady=(0, 8))

    lista_jugadores_ui = tk.Listbox(
        panel_antiguo, height=4, font=("Segoe UI", 11, "bold"),
        bg="#EAF5F8", fg="#173B53", selectbackground="#087F8C",
        selectforeground="#FFFFFF", relief=tk.FLAT,
        highlightthickness=1, highlightbackground="#A5D7E0"
    )
    lista_jugadores_ui.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

    for clave, datos in sorted(
        historial["jugadores"].items(),
        key=lambda elemento: elemento[1].get("nombre", "").casefold()
    ):
        lista_jugadores_ui.insert(tk.END, clave)

    tk.Button(
        panel_antiguo, text="▶  CONTINUAR PARTIDA",
        font=("Segoe UI", 10, "bold"), bg="#BCEAD7", fg="#102A35",
        activebackground="#53F2A2", relief=tk.FLAT,
        padx=12, pady=12, cursor="hand2",
        command=continuar_jugador
    ).pack(fill=tk.X)

    tk.Button(
        pantalla_inicio, text="📊  VER HISTORIAL DE JUGADORES",
        font=("Segoe UI", 10, "bold"), bg="#F5B942", fg="#252044",
        activebackground="#FFE66D", relief=tk.FLAT,
        padx=20, pady=10, cursor="hand2",
        command=mostrar_historial
    ).pack(pady=(12, 18))

def crear_interfaz_juego():
    """Tablero colorido estilo arcade."""
    global pantalla_juego
    global canvas_ahorcado, lbl_palabra, lbl_fallos, lbl_mensaje
    global lbl_estado, lbl_nivel, lbl_jugador, lbl_monedas
    global entrada_letra, btn_enviar, btn_siguiente, btn_ayuda, lbl_ayudas
    global canvas_progreso

    pantalla_juego = tk.Frame(ventana, bg=FONDO)

    # Encabezado destacado.
    encabezado = tk.Frame(pantalla_juego, bg="#087F8C", padx=24, pady=15)
    encabezado.pack(fill=tk.X)

    tk.Label(
        encabezado, text="🎮  AHORCADO: DESAFÍO DE CAMPEONES",
        font=("Arial", 19, "bold"), bg="#087F8C", fg="#FFFFFF"
    ).pack(anchor="w")

    barra_jugador = tk.Frame(pantalla_juego, bg=FONDO)
    barra_jugador.pack(fill=tk.X, padx=28, pady=(12, 8))

    lbl_jugador = tk.Label(
        barra_jugador, text="JUGADOR:",
        font=("Segoe UI", 10, "bold"), bg=FONDO, fg="#173B53"
    )
    lbl_jugador.pack(side=tk.LEFT)

    lbl_nivel = tk.Label(
        barra_jugador, text="NIVEL 1: NOVATO",
        font=("Segoe UI", 10, "bold"), bg=FONDO, fg=AZUL
    )
    lbl_nivel.pack(side=tk.LEFT, padx=14)

    lbl_monedas = tk.Label(
        barra_jugador, text="🪙  0 MONEDAS",
        font=("Segoe UI", 10, "bold"), bg=FONDO, fg=AMARILLO
    )
    lbl_monedas.pack(side=tk.RIGHT)

    canvas_progreso = tk.Canvas(
        pantalla_juego, width=300, height=13,
        bg=FONDO, highlightthickness=0
    )
    canvas_progreso.pack(anchor="w", padx=28, pady=(0, 10))

    contenedor = tk.Frame(pantalla_juego, bg=FONDO)
    contenedor.pack(fill=tk.BOTH, expand=True, padx=28, pady=(0, 20))

    # Panel principal de juego.
    panel_izquierdo = tk.Frame(
        contenedor, bg="#FFFFFF", padx=22, pady=18,
        highlightthickness=2, highlightbackground="#9AD9E3"
    )
    panel_izquierdo.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 14))

    lbl_estado = tk.Label(
        panel_izquierdo, text="⚡ ¡TÚ PUEDES DESCUBRIRLA!",
        font=("Arial", 11, "bold"), bg="#FFFFFF", fg=AMARILLO
    )
    lbl_estado.pack(anchor="w")

    lbl_fallos = tk.Label(
        panel_izquierdo, text="ERRORES: 0 / 8",
        font=("Arial", 11, "bold"), bg="#FFFFFF", fg=AZUL
    )
    lbl_fallos.pack(anchor="w", pady=(8, 13))

    tk.Label(
        panel_izquierdo, text="🔐  PALABRA SECRETA",
        font=("Segoe UI", 11, "bold"), bg="#FFFFFF", fg=ROSA
    ).pack(anchor="w", pady=(0, 7))

    marco_palabra = tk.Frame(
        panel_izquierdo, bg="#E5F6FA", padx=10, pady=17,
        highlightthickness=1, highlightbackground="#A5D7E0"
    )
    marco_palabra.pack(fill=tk.X)

    lbl_palabra = tk.Label(
        marco_palabra, text="", font=("Courier New", 23, "bold"),
        bg="#E5F6FA", fg=AMARILLO
    )
    lbl_palabra.pack()

    tk.Label(
        panel_izquierdo, text="⌨️  ESCRIBE UNA LETRA",
        font=("Segoe UI", 11, "bold"), bg="#FFFFFF", fg="#173B53"
    ).pack(anchor="w", pady=(17, 7))

    marco_entrada = tk.Frame(panel_izquierdo, bg="#FFFFFF")
    marco_entrada.pack(anchor="w", fill=tk.X)

    entrada_letra = tk.Entry(
        marco_entrada, width=5, font=("Arial", 17, "bold"),
        justify="center", bg="#FFFFFF", fg="#182044",
        insertbackground="#182044", relief=tk.FLAT, bd=0
    )
    entrada_letra.pack(side=tk.LEFT, ipady=9, padx=(0, 9))
    entrada_letra.bind("<Return>", al_enviar_letra)

    btn_enviar = tk.Button(
        marco_entrada, text="🚀  PROBAR LETRA",
        font=("Segoe UI", 10, "bold"), bg="#087F8C", fg="#FFFFFF",
        activebackground="#9AD9E3", relief=tk.FLAT,
        padx=15, pady=12, cursor="hand2", command=al_enviar_letra
    )
    btn_enviar.pack(side=tk.LEFT)

    lbl_ayudas = tk.Label(
        panel_izquierdo, text="✨  AYUDAS DISPONIBLES: 0",
        font=("Segoe UI", 10, "bold"), bg="#FFFFFF", fg=MORADO
    )
    lbl_ayudas.pack(anchor="w", pady=(13, 5))

    btn_ayuda = tk.Button(
        panel_izquierdo, text="💡  USAR AYUDA: REVELAR UNA LETRA",
        font=("Segoe UI", 10, "bold"), bg="#7353BA", fg="#FFFFFF",
        activebackground="#E3D8FF", relief=tk.FLAT,
        padx=12, pady=9, cursor="hand2", command=usar_ayuda,
        state="disabled"
    )
    btn_ayuda.pack(anchor="w")

    lbl_mensaje = tk.Label(
        panel_izquierdo, text="", font=("Segoe UI", 11, "bold"),
        bg="#FFFFFF", fg=TEXTO_SUAVE, wraplength=420,
        justify="left", anchor="w"
    )
    lbl_mensaje.pack(fill=tk.X, pady=(13, 9))

    btn_siguiente = tk.Button(
        panel_izquierdo, text="➡️  SIGUIENTE PALABRA",
        font=("Segoe UI", 10, "bold"), bg="#BCEAD7", fg="#102A35",
        activebackground="#53F2A2", relief=tk.FLAT,
        padx=14, pady=11, cursor="hand2",
        command=al_reiniciar_juego, state="disabled"
    )
    btn_siguiente.pack(anchor="w")

    # Panel de ilustración.
    panel_derecho = tk.Frame(
        contenedor, bg="#FFFFFF", padx=15, pady=15,
        highlightthickness=2, highlightbackground="#F2C69A"
    )
    panel_derecho.pack(side=tk.RIGHT, fill=tk.Y)

    tk.Label(
        panel_derecho, text="🏆  TU RETO",
        font=("Arial", 11, "bold"), bg="#FFFFFF", fg=ROSA
    ).pack(pady=(0, 10))

    canvas_ahorcado = tk.Canvas(
        panel_derecho, width=235, height=285,
        bg="#20264D", highlightthickness=1,
        highlightbackground="#B3D9E0"
    )
    canvas_ahorcado.pack()

    tk.Label(
        panel_derecho,
        text="¡Completa 2 palabras para subir de nivel!\nGana monedas, insignias y ayudas.",
        font=("Segoe UI", 10, "bold"), bg="#FFFFFF", fg=AMARILLO,
        wraplength=205, justify="center"
    ).pack(pady=(12, 0))

def main():
    global ventana, lista_palabras, historial

    lista_palabras = cargar_palabras(ARCHIVO_PALABRAS)
    historial = cargar_historial()

    ventana = tk.Tk()
    ventana.title("🎮 Ahorcado | Desafío por niveles")
    ventana.geometry("1000x680")
    ventana.minsize(900, 610)
    ventana.configure(bg=FONDO)

    if not lista_palabras:
        ventana.withdraw()
        messagebox.showerror(
            "No se encontraron palabras",
            "No se encontraron palabras válidas en 'palabras.txt'.\n\n"
            "Coloca el archivo junto al programa y agrega al menos una palabra por línea."
        )
        ventana.destroy()
        return

    crear_interfaz_juego()
    crear_pantalla_inicio()
    ventana.mainloop()


if __name__ == "__main__":
    main()
