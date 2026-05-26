import json
import os
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
DB_FILE = "database.json"
REGISTRY_FILE = "atms_registry.json"

logging.basicConfig(
    filename="bank_audit.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("BankLogger")

class BankServerAutomaton:
    def __init__(self):
        self.current_state = 's0'
        self.transitions = {
            ('s0', 'req_p'): ('s1', 'ε'),
            ('s0', 'req_m'): ('s2', 'ε'),
            ('s0', 'req_s'): ('s3', 'ε'),
            ('s1', 'p_va'): ('s0', 'bok_p'),
            ('s1', 'p_in'): ('s0', 'berr_p'),
            ('s1', 'p_block'): ('s0', 'b_bloqueo'),
            ('s2', 's_suf'): ('s0', 'bok_m'),
            ('s2', 's_ins'): ('s0', 'berr_m'),
            ('s3', 's_ok'): ('s0', 'bok_s')
        }

    def process_event(self, input_symbol):
        key = (self.current_state, input_symbol)
        if key in self.transitions:
            new_state, output_symbol = self.transitions[key]
            self.current_state = new_state
            return output_symbol
        return "LOGIC_LOCK"

bank_machine = BankServerAutomaton()

class AuthBase(BaseModel):
    atm_id: str
    terminal_mac: str

class ATMRequest(AuthBase):
    event: str
    card_number: str = ""
    pin_hash: str = ""
    amount: float = 0.0

class StatusRequest(AuthBase):
    event_type: str
    total_funds: float

class TxRequest(AuthBase):
    card_number: str
    amount: float

def load_json(file_path):
    if not os.path.exists(file_path):
        return {}
    with open(file_path, 'r') as file:
        return json.load(file)

def save_json(file_path, data):
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=2)

def verify_terminal(atm_id: str, terminal_mac: str):
    registry = load_json(REGISTRY_FILE)
    if atm_id not in registry:
        logger.error(f"SECURITY - Terminal desconocida intentó conectar: {atm_id}")
        return False
    if registry[atm_id]["secret_hash"] != terminal_mac:
        logger.error(f"SECURITY - Fallo de integridad MAC para terminal: {atm_id}")
        return False
    return True

@app.post("/api/banco/status")
def update_status(req: StatusRequest):
    if not verify_terminal(req.atm_id, req.terminal_mac):
        raise HTTPException(status_code=401, detail="Unauthorized")
    logger.info(f"SYSTEM - [{req.atm_id}] {req.event_type}. Inventario Físico: ${req.total_funds:.2f}")
    return {"status": "ok"}

@app.post("/api/banco/commit")
def commit_transaction(req: TxRequest):
    if not verify_terminal(req.atm_id, req.terminal_mac):
        raise HTTPException(status_code=401, detail="Unauthorized")
    db_data = load_json(DB_FILE)
    if req.card_number in db_data:
        account = db_data[req.card_number]
        account["frozen_balance"] -= req.amount
        save_json(DB_FILE, db_data)
        logger.info(f"TX_CLOSED_COMMIT - Card {req.card_number}: Retiro exitoso de ${req.amount:.2f}")
    return {"status": "committed"}

@app.post("/api/banco/rollback")
def rollback_transaction(req: TxRequest):
    if not verify_terminal(req.atm_id, req.terminal_mac):
        raise HTTPException(status_code=401, detail="Unauthorized")
    db_data = load_json(DB_FILE)
    if req.card_number in db_data:
        account = db_data[req.card_number]
        account["balance"] += req.amount
        account["frozen_balance"] -= req.amount
        save_json(DB_FILE, db_data)
        logger.error(f"TX_CLOSED_ROLLBACK - Card {req.card_number}: Reversa aplicada de ${req.amount:.2f}")
    return {"status": "rolled_back"}

@app.post("/api/banco")
def process_atm_request(req: ATMRequest):
    if not verify_terminal(req.atm_id, req.terminal_mac):
        raise HTTPException(status_code=401, detail="Unauthorized")
        
    bank_machine.process_event(req.event)
    db_data = load_json(DB_FILE)
    db_response = ""
    extra_data = ""
    
    if bank_machine.current_state == 's1':
        if req.card_number in db_data:
            account = db_data[req.card_number]
            logger.info(f"AUTH - Card {req.card_number}: Validando hash criptográfico desde {req.atm_id}")
            if account["blocked"]:
                db_response = 'p_block'
            elif account["pin_hash"] == req.pin_hash:
                db_response = 'p_va'
                account["attempts"] = 3
            else:
                account["attempts"] -= 1
                if account["attempts"] <= 0:
                    account["blocked"] = True
                    db_response = 'p_block'
                    logger.warning(f"AUTH - Card {req.card_number}: Tarjeta bloqueada por seguridad")
                else:
                    db_response = 'p_in'
        else:
            db_response = 'p_in'
            
    elif bank_machine.current_state == 's2':
        if req.card_number in db_data:
            account = db_data[req.card_number]
            if account["balance"] >= req.amount:
                account["balance"] -= req.amount
                account["frozen_balance"] += req.amount
                db_response = 's_suf'
                logger.info(f"TX_PHASE_1 - Card {req.card_number}: Reserva de ${req.amount:.2f}. Estado PENDING")
            else:
                db_response = 's_ins'
        else:
            db_response = 's_ins'
            
    elif bank_machine.current_state == 's3':
        if req.card_number in db_data:
            account = db_data[req.card_number]
            extra_data = f"${account['balance']:.2f}"
            db_response = 's_ok'
        else:
            db_response = 's_ins'
            
    save_json(DB_FILE, db_data)
    final_output = bank_machine.process_event(db_response)
    return {"output": final_output, "data": extra_data}