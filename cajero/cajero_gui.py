import flet as ft
import requests
import os
import time
import sys
import json
import hashlib
import asyncio

class CashMachineAutomaton:
    def __init__(self):
        self.current_state = 'q0'
        self.transitions = {
            ('q0', 't'): ('q1', 'ε'),
            ('q1', 'p'): ('qw1', 'req_p'),
            ('q1', 'c'): ('q0', 'ε'),
            ('qw1', 'bok_p'): ('q2', 'ε'),
            ('qw1', 'berr_p'): ('q_err1', 'ε'),
            ('qw1', 'b_bloqueo'): ('q_err3', 'ε'),
            ('qw1', 't_out'): ('q_err1', 'ε'),
            ('q2', 'm'): ('qw2', 'req_m'),
            ('q2', 's'): ('qw3', 'req_s'),
            ('q2', 'c'): ('q0', 'ε'),
            ('qw2', 'bok_m'): ('q_db', 'ε'),
            ('qw2', 'berr_m'): ('q_err2', 'ε'),
            ('qw2', 't_out'): ('q_err2', 'ε'),
            ('qw3', 'bok_s'): ('q_show_s', 'ε'),
            ('qw3', 't_out'): ('q_err1', 'ε'),
            ('q_show_s', 'c'): ('q2', 'ε'),
            ('q_db', 'ε'): ('q0', 'b_tc'),
            ('q_err1', 'r'): ('q0', 'ε'),
            ('q_err2', 'r'): ('q0', 'ε'),
            ('q_err3', 'ε'): ('q0', 'ε')
        }

    def process_event(self, input_symbol):
        key = (self.current_state, input_symbol)
        if key in self.transitions:
            new_state, output_symbol = self.transitions[key]
            self.current_state = new_state
            return output_symbol
        return "LOGIC_LOCK"

async def main(page: ft.Page):
    page.title = "Cajero Automático ULA"
    page.bgcolor = "#f0f4f8"
    page.window.width = 720
    page.window.height = 850
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    autómata = CashMachineAutomaton()
    
    app_state = {
        "buffer": "",
        "tarjeta": "",
        "saldo": "",
        "last_interaction": time.time(),
        "state_entered_time": None
    }

    def registrar_interaccion():
        app_state["last_interaction"] = time.time()
    
    motor_invisible = ft.ProgressRing(width=1, height=1, stroke_width=1, color="#f0f4f8", bgcolor="#f0f4f8")
    reloj_texto = ft.Text(value="", size=14, color="#64748b", weight=ft.FontWeight.BOLD, font_family="Courier")
    pantalla_texto = ft.Text(value="", size=18, color="#2b3a4a", font_family="Courier", text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.W_600)
    input_texto = ft.Text(value="", size=26, color="#1c7ed6", font_family="Courier", weight=ft.FontWeight.BOLD)

    def get_mac():
        return hashlib.sha256(ATM_SECRET_KEY.encode()).hexdigest()

    async def renderizar_pantalla():
        input_texto.value = app_state["buffer"]
        
        estados_finales = ['q_db', 'q_err1', 'q_err2', 'q_err3', 'q_show_s']
        if autómata.current_state in estados_finales:
            if app_state["state_entered_time"] is None:
                app_state["state_entered_time"] = time.time()
        else:
            app_state["state_entered_time"] = None

        if autómata.current_state == 'q0':
            pantalla_texto.value = (
                f"BIENVENIDO AL CAJERO ULA ({ATM_ID})\n\n"
                "Por favor, seleccione una opción lateral:\n\n"
                "[L1] Insertar Visa - Frank (4444)\n"
                "[L2] Insertar Mastercard (8888)\n\n"
                "[L4] Apagar Sistema"
            )
        elif autómata.current_state == 'q1':
            esmascarado = "*" * len(app_state["buffer"])
            input_texto.value = esmascarado
            pantalla_texto.value = (
                f"TARJETA DETECTADA: {app_state['tarjeta'][-4:]}\n\n"
                "Ingrese su PIN de seguridad utilizando\nel teclado inferior y presione ACEPTAR.\n\n"
                "[Botón Rojo] Cancelar operación"
            )
        elif autómata.current_state == 'q2':
            input_texto.value = ""
            pantalla_texto.value = (
                "MENÚ PRINCIPAL\n\n"
                "¿Qué transacción desea realizar hoy?\n\n"
                "[L1] Retirar Efectivo\n"
                "[L2] Consultar Saldo Actual\n\n"
                "[L4] Retirar Tarjeta y Salir"
            )
        elif autómata.current_state == 'q_show_s':
            pantalla_texto.value = (
                "CONSULTA DE SALDO DISPONIBLE\n\n"
                f"Su balance actual es: {app_state['saldo']}\n\n\n"
                "(Volviendo al menú en 4 segundos...)"
            )
        elif autómata.current_state == 'm_input':
            pantalla_texto.value = (
                "RETIRO DE FONDOS\n\n"
                "Ingrese el monto completo a retirar (USD):\n"
                "Presione el botón verde ACEPTAR al finalizar.\n\n"
                "[Botón Rojo] Cancelar transacción"
            )
        elif autómata.current_state in ['q_err1', 'q_err2']:
            pantalla_texto.value = (
                "¡TRANSACCIÓN RECHAZADA!\n"
                "PIN incorrecto, fondos insuficientes o falla de red.\n\n"
                "(Retirando tarjeta automáticamente...)"
            )
        elif autómata.current_state == 'q_db':
            pantalla_texto.value = "TRANSACCIÓN APROBADA.\nPor favor, retire su efectivo de la ranura.\n\n(Volviendo al menú en 4 segundos...)"
            
        page.update()

    async def monitor_tiempos():
        while True:
            await asyncio.sleep(0.5)
            try:
                ahora = time.time()
                reloj_texto.value = time.strftime("%Y-%m-%d %H:%M:%S")
                hubo_cambio = False
                
                estados_finales = ['q_db', 'q_err1', 'q_err2', 'q_err3', 'q_show_s']
                if autómata.current_state in estados_finales:
                    tiempo_entrada = app_state["state_entered_time"]
                    if tiempo_entrada is not None and (ahora - tiempo_entrada) >= 4:
                        if autómata.current_state == 'q_db':
                            autómata.current_state = 'q2'
                        elif autómata.current_state == 'q_show_s':
                            autómata.process_event('c')
                        else:
                            autómata.current_state = 'q0'
                            app_state["tarjeta"] = ""
                            
                        app_state["buffer"] = ""
                        app_state["state_entered_time"] = None
                        app_state["last_interaction"] = ahora
                        hubo_cambio = True
                        
                elif autómata.current_state != 'q0':
                    if (ahora - app_state["last_interaction"]) >= 20:
                        autómata.current_state = 'q0'
                        app_state["tarjeta"] = ""
                        app_state["buffer"] = ""
                        app_state["state_entered_time"] = None
                        app_state["last_interaction"] = ahora
                        hubo_cambio = True

                if hubo_cambio:
                    await renderizar_pantalla()
                
                page.update()
            except Exception:
                pass

    page.run_task(monitor_tiempos)

    async def btn_lateral_click(opcion):
        registrar_interaccion()
        
        if autómata.current_state == 'q0':
            if opcion == 'L1':
                app_state["tarjeta"] = "4111-2222-3333-4444"
                autómata.process_event('t')
            elif opcion == 'L2':
                app_state["tarjeta"] = "5555-6666-7777-8888"
                autómata.process_event('t')
            elif opcion == 'L4':
                try:
                    await page.window.close()
                except Exception:
                    pass
                return
                
        elif autómata.current_state == 'q2':
            if opcion == 'L1':
                autómata.current_state = 'm_input'
            elif opcion == 'L2':
                evt = autómata.process_event('s')
                try:
                    res = await asyncio.to_thread(requests.post, BANK_URL, json={"atm_id": ATM_ID, "terminal_mac": get_mac(), "event": evt, "card_number": app_state["tarjeta"]}, timeout=10)
                    app_state["saldo"] = res.json()["data"]
                    autómata.process_event(res.json()["output"])
                except:
                    autómata.process_event('t_out')
            elif opcion == 'L4':
                autómata.process_event('c')
                app_state["tarjeta"] = ""
                
        elif autómata.current_state == 'q_show_s' and opcion == 'L4':
            autómata.process_event('c')
            
        elif autómata.current_state in ['q_err1', 'q_err2'] and opcion == 'L4':
            autómata.process_event('r')
            app_state["tarjeta"] = ""

        app_state["buffer"] = ""
        await renderizar_pantalla()

    def make_lateral_click(opcion):
        async def on_click(e):
            await btn_lateral_click(opcion)
        return on_click

    async def numpad_click(tecla):
        registrar_interaccion()
        
        if tecla.isdigit():
            if autómata.current_state in ['q1', 'm_input']:
                app_state["buffer"] += tecla
                
        elif tecla == "BORRAR":
            app_state["buffer"] = app_state["buffer"][:-1]
            
        elif tecla == "CANCELAR":
            if autómata.current_state == 'q1':
                autómata.process_event('c')
                app_state["tarjeta"] = ""
            elif autómata.current_state == 'm_input':
                autómata.current_state = 'q2'
            elif autómata.current_state == 'q2':
                autómata.process_event('c')
                app_state["tarjeta"] = ""
            app_state["buffer"] = ""
                    
        elif tecla == "ACEPTAR":
            if autómata.current_state == 'q1' and app_state["buffer"] != "":
                pin_hash = hashlib.sha256(app_state["buffer"].encode()).hexdigest()
                evt = autómata.process_event('p')
                try:
                    res = await asyncio.to_thread(requests.post, BANK_URL, json={"atm_id": ATM_ID, "terminal_mac": get_mac(), "event": evt, "card_number": app_state["tarjeta"], "pin_hash": pin_hash}, timeout=10)
                    autómata.process_event(res.json()["output"])
                except:
                    autómata.process_event('t_out')
                app_state["buffer"] = ""
                
            elif autómata.current_state == 'm_input' and app_state["buffer"] != "":
                monto = int(app_state["buffer"])
                app_state["buffer"] = ""
                pantalla_texto.value = "ENVIANDO DATOS AL BANCO...\nPor favor, espere un momento."
                page.update()
                
                autómata.current_state = 'q2'
                evt = autómata.process_event('m')
                try:
                    payload = {"atm_id": ATM_ID, "terminal_mac": get_mac(), "card_number": app_state["tarjeta"], "amount": float(monto), "event": evt}
                    res = await asyncio.to_thread(requests.post, BANK_URL, json=payload, timeout=15)
                    resp = res.json()["output"]
                    if resp == 'bok_m':
                        await asyncio.to_thread(requests.post, f"{BANK_URL}/commit", json=payload, timeout=10)
                        autómata.process_event('bok_m')
                    else:
                        autómata.process_event(resp)
                except:
                    autómata.process_event('t_out')
                    
        await renderizar_pantalla()

    def make_numpad_click(tecla):
        async def on_click(e):
            await numpad_click(tecla)
        return on_click

    pantalla_cajero = ft.Container(
        content=ft.Column([pantalla_texto, input_texto], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        width=420, height=320, bgcolor="#e3fafc", border_radius=16, padding=25
    )

    col_izquierda = ft.Column([
        ft.Button(content=ft.Text("L1", color="#1c7ed6", weight=ft.FontWeight.BOLD), on_click=make_lateral_click("L1"), width=80, height=65, style=ft.ButtonStyle(bgcolor="#d0ebff", shape=ft.RoundedRectangleBorder(radius=10))),
        ft.Container(height=50),
        ft.Button(content=ft.Text("L2", color="#1c7ed6", weight=ft.FontWeight.BOLD), on_click=make_lateral_click("L2"), width=80, height=65, style=ft.ButtonStyle(bgcolor="#d0ebff", shape=ft.RoundedRectangleBorder(radius=10)))
    ], alignment=ft.MainAxisAlignment.CENTER)

    col_derecha = ft.Column([
        ft.Button(content=ft.Text("L3", color="#1c7ed6", weight=ft.FontWeight.BOLD), on_click=make_lateral_click("L3"), width=80, height=65, style=ft.ButtonStyle(bgcolor="#d0ebff", shape=ft.RoundedRectangleBorder(radius=10))),
        ft.Container(height=50),
        ft.Button(content=ft.Text("L4", color="#1c7ed6", weight=ft.FontWeight.BOLD), on_click=make_lateral_click("L4"), width=80, height=65, style=ft.ButtonStyle(bgcolor="#d0ebff", shape=ft.RoundedRectangleBorder(radius=10)))
    ], alignment=ft.MainAxisAlignment.CENTER)

    monitor = ft.Row([col_izquierda, pantalla_cajero, col_derecha], alignment=ft.MainAxisAlignment.CENTER)

    def crear_btn_num(texto, color="#d0ebff", text_color="#1c7ed6"):
        es_accion = len(texto) > 1
        ancho = 135 if es_accion else 85
        tam_fuente = 12 if es_accion else 16
        return ft.Button(
            content=ft.Text(texto, color=text_color, weight=ft.FontWeight.BOLD, size=tam_fuente), 
            width=ancho, height=65,
            on_click=make_numpad_click(texto),
            style=ft.ButtonStyle(bgcolor=color, shape=ft.RoundedRectangleBorder(radius=10))
        )

    teclado = ft.Column([
        ft.Row([crear_btn_num("1"), crear_btn_num("2"), crear_btn_num("3"), crear_btn_num("CANCELAR", "#ffc9c9", "#c92a2a")]),
        ft.Row([crear_btn_num("4"), crear_btn_num("5"), crear_btn_num("6"), crear_btn_num("BORRAR", "#fff3bf", "#b57200")]),
        ft.Row([crear_btn_num("7"), crear_btn_num("8"), crear_btn_num("9"), crear_btn_num("ACEPTAR", "#d3f9d8", "#2b8a3e")]),
        ft.Row([ft.Container(width=85), crear_btn_num("0"), ft.Container(width=85), ft.Container(width=135)])
    ], alignment=ft.MainAxisAlignment.CENTER, spacing=12)

    contenedor_teclado = ft.Container(
        content=teclado, padding=25, bgcolor="#a5d8ff", border_radius=20
    )

    layout_principal = ft.Column([
        ft.Container(expand=True),
        ft.Row([motor_invisible, reloj_texto, ft.Container(width=1)], alignment=ft.MainAxisAlignment.CENTER),
        ft.Text("ATM HARDWARE TERMINAL", size=16, weight=ft.FontWeight.BOLD, color="#74c0fc"),
        ft.Container(height=10),
        monitor,
        ft.Container(expand=True),
        contenedor_teclado,
        ft.Container(expand=True)
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)

    page.add(layout_principal)
    await renderizar_pantalla()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(1)
        
    CHIP_FILE = sys.argv[1]
    
    try:
        with open(CHIP_FILE, 'r') as file:
            chip_data = json.load(file)
            ATM_ID = chip_data["config"]["ATM_ID"]
            ATM_SECRET_KEY = chip_data["config"]["ATM_SECRET_KEY"]
            BANK_URL = chip_data["config"]["BANK_URL"]
    except Exception:
        sys.exit(1)

    ft.run(main)