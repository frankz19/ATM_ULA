import requests
import os
import time
import sys
import select
import json
import hashlib

CHIP_FILE = ""
ATM_ID = ""
ATM_SECRET_KEY = ""
BANK_URL = ""

class CashMachineAutomaton:
    def __init__(self):
        self.current_state = 'q0'
        self.transitions = {
            ('q0', 't'): ('q1', 'ε'),
            ('q1', 'p'): ('qw1', 'req_p'),
            ('q1', 'c'): ('q0', 'ε'),
            ('q1', 't_idle'): ('q0', 'ε'),
            ('qw1', 'bok_p'): ('q2', 'ε'),
            ('qw1', 'berr_p'): ('q_err1', 'ε'),
            ('qw1', 'b_bloqueo'): ('q_err3', 'ε'),
            ('qw1', 't_out'): ('q_err1', 'ε'),
            ('q2', 'm'): ('qw2', 'req_m'),
            ('q2', 's'): ('qw3', 'req_s'),
            ('q2', 'c'): ('q0', 'ε'),
            ('q2', 't_idle'): ('q0', 'ε'),
            ('qw2', 'bok_m'): ('q_db', 'ε'),
            ('qw2', 'berr_m'): ('q_err2', 'ε'),
            ('qw2', 't_out'): ('q_err2', 'ε'),
            ('qw3', 'bok_s'): ('q_show_s', 'ε'),
            ('qw3', 't_out'): ('q_err1', 'ε'),
            ('q_show_s', 'c'): ('q2', 'ε'),
            ('q_show_s', 't_idle'): ('q0', 'ε'),
            ('q_db', 'ε'): ('q0', 'b_tc'),
            ('q_err1', 'r'): ('q0', 'ε'),
            ('q_err1', 't_idle'): ('q0', 'ε'),
            ('q_err2', 'r'): ('q0', 'ε'),
            ('q_err2', 't_idle'): ('q0', 'ε'),
            ('q_err3', 'ε'): ('q0', 'ε')
        }

    def process_event(self, input_symbol):
        key = (self.current_state, input_symbol)
        if key in self.transitions:
            new_state, output_symbol = self.transitions[key]
            self.current_state = new_state
            return output_symbol
        return "LOGIC_LOCK"

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_timed_input(prompt_text, timeout_seconds=20):
    print(prompt_text, end='', flush=True)
    ready_inputs, _, _ = select.select([sys.stdin], [], [], timeout_seconds)
    if ready_inputs:
        return sys.stdin.readline().strip()
    return None

def load_chip():
    with open(CHIP_FILE, 'r') as file:
        return json.load(file)

def save_inventory(new_inventory):
    chip_data = load_chip()
    chip_data["inventory"] = new_inventory
    with open(CHIP_FILE, 'w') as file:
        json.dump(chip_data, file, indent=2)

def calculate_total_funds():
    chip_data = load_chip()
    inventory = chip_data["inventory"]
    return sum(int(denom) * count for denom, count in inventory.items())

def get_mac():
    return hashlib.sha256(ATM_SECRET_KEY.encode()).hexdigest()

def notify_bank_status(event_type):
    funds = calculate_total_funds()
    try:
        res = requests.post(
            f"{BANK_URL}/status", 
            json={"atm_id": ATM_ID, "terminal_mac": get_mac(), "event_type": event_type, "total_funds": funds},
            timeout=10
        )
        res.raise_for_status()
        return True
    except requests.exceptions.RequestException:
        return False

def calculate_bills(amount, hw_inventory):
    denominations = [100, 50, 20, 10, 5, 1]
    bills_to_dispense = {}
    remaining = amount
    for denom in denominations:
        needed = remaining // denom
        available = hw_inventory.get(str(denom), 0)
        take = min(needed, available)
        if take > 0:
            bills_to_dispense[str(denom)] = take
            remaining -= (take * denom)
    if remaining == 0:
        return True, bills_to_dispense
    return False, {}


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("[!] ERROR FATAL: No se insertó un microchip de configuración.")
        sys.exit(1)
        
    CHIP_FILE = sys.argv[1]
    
    if not os.path.exists(CHIP_FILE):
        print(f"[!] ERROR FATAL: El chip '{CHIP_FILE}' no existe o está dañado.")
        sys.exit(1)
        
    try:
        chip_data = load_chip()
        ATM_ID = chip_data["config"]["ATM_ID"]
        ATM_SECRET_KEY = chip_data["config"]["ATM_SECRET_KEY"]
        BANK_URL = chip_data["config"]["BANK_URL"]
    except KeyError:
        print("[!] ERROR FATAL: Hardware inválido. Faltan configuraciones de red o identidad.")
        sys.exit(1)

    print("Iniciando hardware de red y conectando con el banco...")
    if not notify_bank_status("EN LÍNEA"):
        print("\n[!] ERROR CRÍTICO: No se pudo establecer conexión segura con el servidor bancario.")
        print("[!] Estado: FUERA DE SERVICIO.")
        sys.exit(1)

    my_cash_machine = CashMachineAutomaton()
    active_card = ""
    balance_display = ""
    cards_mock = {"1": "4111-2222-3333-4444", "2": "5555-6666-7777-8888"}

    try:
        while True:
            clear_screen()
            print("=======================================")
            print(f" CAJERO AUTOMÁTICO ULA ({ATM_ID})")
            print("=======================================\n")
            
            if my_cash_machine.current_state == 'q0':
                print("Tarjetas disponibles en su billetera:")
                print("  [1] Visa - Frank (Finaliza en 4444)")
                print("  [2] Mastercard - Invitado (Finaliza en 8888)")
                print("\n  [x] Apagar Máquina")
                print("---------------------------------------")
                
                event = input(">> Seleccione una tarjeta (1 o 2): ").strip()
                if event == 'x':
                    notify_bank_status("APAGADO_NORMAL")
                    break
                if event in cards_mock:
                    active_card = cards_mock[event]
                    my_cash_machine.process_event('t')
                else:
                    input("\n[!] Opción no válida. Presione Enter...")
                continue

            elif my_cash_machine.current_state == 'q1':
                print(f"Tarjeta detectada: {active_card}")
                print("Verificación de Seguridad.")
                print("---------------------------------------")
                
                pin_input = get_timed_input(">> Ingrese PIN numérico (o 'c' para cancelar): ", 20)
                if pin_input is None:
                    my_cash_machine.process_event('t_idle')
                    active_card = ""
                    continue
                if pin_input.lower() == 'c':
                    my_cash_machine.process_event('c')
                    active_card = ""
                    continue
                    
                hashed_pin = hashlib.sha256(pin_input.encode()).hexdigest()
                network_event = my_cash_machine.process_event('p')
                
                print("\nComunicando con el banco...")
                try:
                    payload = {
                        "atm_id": ATM_ID,
                        "terminal_mac": get_mac(),
                        "event": network_event, 
                        "card_number": active_card, 
                        "pin_hash": hashed_pin
                    }
                    res = requests.post(BANK_URL, json=payload, timeout=10)
                    res.raise_for_status()
                    bank_response = res.json()["output"]
                    my_cash_machine.process_event(bank_response)
                except requests.exceptions.RequestException:
                    my_cash_machine.process_event('t_out')
                continue

            elif my_cash_machine.current_state == 'q2':
                print("Menú Principal:")
                print("  [m] Retirar Efectivo")
                print("  [s] Consultar Saldo")
                print("  [c] Devolver Tarjeta y Salir")
                print("---------------------------------------")
                
                event = get_timed_input(">> Seleccione una opción: ", 20)
                if event is None:
                    my_cash_machine.process_event('t_idle')
                    active_card = ""
                    continue
                if event == 'c':
                    my_cash_machine.process_event('c')
                    active_card = ""
                    continue
                    
                if event == 'm':
                    amount_input_str = get_timed_input(">> Ingrese monto a retirar (Sin decimales): $", 20)
                    if amount_input_str is None:
                        my_cash_machine.process_event('t_idle')
                        active_card = ""
                        continue
                        
                    if '.' in amount_input_str or ',' in amount_input_str:
                        input("\n[!] ERROR: El cajero solo dispensa billetes enteros. Presione Enter...")
                        continue
                    if not amount_input_str.isdigit():
                        input("\n[!] ERROR: Ingrese un valor numérico válido. Presione Enter...")
                        continue
                        
                    amount_input = int(amount_input_str)
                    
                    current_inventory = load_chip()["inventory"]
                    can_dispense, bills_map = calculate_bills(amount_input, current_inventory)
                    
                    if not can_dispense:
                        print("\n[!] HARDWARE ERROR: No hay billetes físicos suficientes para esa combinación.")
                        input("Presione Enter para intentar otro monto...")
                        continue

                    network_event = my_cash_machine.process_event('m')
                    print("\nValidando fondos y procesando transacción...")
                    try:
                        base_payload = {"atm_id": ATM_ID, "terminal_mac": get_mac(), "card_number": active_card, "amount": float(amount_input)}
                        payload = {**base_payload, "event": network_event}
                        
                        res = requests.post(BANK_URL, json=payload, timeout=15)
                        res.raise_for_status()
                        bank_response = res.json()["output"]
                        
                        if bank_response == 'bok_m':
                            # Transacción en el banco aprobada, se procede a dispensar
                            for denom, count in bills_map.items():
                                current_inventory[denom] -= count
                            save_inventory(current_inventory)
                            
                            # Confirmar Commit final
                            requests.post(f"{BANK_URL}/commit", json=base_payload, timeout=10)
                            my_cash_machine.process_event('bok_m')
                        else:
                            my_cash_machine.process_event(bank_response)
                            
                    except requests.exceptions.RequestException:
                        requests.post(f"{BANK_URL}/rollback", json=base_payload, timeout=10)
                        my_cash_machine.process_event('t_out')
                    continue
                    
                elif event == 's':
                    network_event = my_cash_machine.process_event('s')
                    print("\nConsultando...")
                    try:
                        payload = {
                            "atm_id": ATM_ID,
                            "terminal_mac": get_mac(),
                            "event": network_event, 
                            "card_number": active_card
                        }
                        res = requests.post(BANK_URL, json=payload, timeout=10)
                        res.raise_for_status()
                        bank_response = res.json()["output"]
                        balance_display = res.json()["data"]
                        my_cash_machine.process_event(bank_response)
                    except requests.exceptions.RequestException:
                        my_cash_machine.process_event('t_out')
                    continue
                else:
                    input("\n[!] Opción no válida. Presione Enter para continuar...")
                    continue

            elif my_cash_machine.current_state == 'q_show_s':
                print("CONSULTA DE SALDO")
                print(f"Su saldo actual es: {balance_display}")
                print("---------------------------------------")
                event = get_timed_input(">> Presione Enter para volver al Menú Principal: ", 20)
                if event is None:
                    my_cash_machine.process_event('t_idle')
                    active_card = ""
                else:
                    my_cash_machine.process_event('c')
                continue

            elif my_cash_machine.current_state == 'q_err1':
                print("ERROR: Credenciales, Seguridad MAC o Falla de Red.")
                print("---------------------------------------")
                event = get_timed_input(">> Presione Enter para retirar tarjeta: ", 20)
                if event is None:
                    my_cash_machine.process_event('t_idle')
                else:
                    my_cash_machine.process_event('r')
                active_card = ""
                continue

            elif my_cash_machine.current_state == 'q_err2':
                print("ERROR: Saldo Insuficiente o Reversa Aplicada.")
                print("---------------------------------------")
                event = get_timed_input(">> Presione Enter para retirar tarjeta: ", 20)
                if event is None:
                    my_cash_machine.process_event('t_idle')
                else:
                    my_cash_machine.process_event('r')
                active_card = ""
                continue

            elif my_cash_machine.current_state in ['q_db', 'q_err3']:
                if my_cash_machine.current_state == 'q_db':
                    print("Operación Exitosa. Por favor, retire su dinero.")
                else:
                    print("TARJETA RETENIDA: Exceso de intentos permitidos.")
                print("---------------------------------------")
                print("Finalizando transacción...")
                time.sleep(3)
                my_cash_machine.process_event('ε')
                active_card = ""
                continue

    except KeyboardInterrupt:
        print("\n\n[!] ALERTA CRÍTICA: Corte de energía detectado (Ctrl+C).")
        print("[!] Ejecutando protocolo de batería de respaldo (Dying Gasp)...")
        time.sleep(1)
        notify_bank_status("APAGADO_FORZADO (CORTE DE ENERGÍA)")
        print("Estado reportado al banco. Apagando sistema...")
        sys.exit(0)