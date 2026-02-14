import pygame_controller as pc
import time
from pathlib import Path
import json
from collections.abc import Mapping, Sequence
import nxbt

DATA_DIR = Path("data")
BASE_NAME = "nxbt_state"

def main():
    # ---- PyGame-Controller initialisieren (max. 2) ----
    pygame_controllers = []
    for i in range(1):
        try:
            ctrl = pc.PyGameController(i)
            pygame_controllers.append(ctrl)
            print(f"PyGame Controller {i} initialisiert.")
        except RuntimeError as e:
            print(f"PyGame Controller {i} nicht verfügbar: {e}")

    if not pygame_controllers:
        print("Kein PyGame Controller verfügbar. Beende.")
        return

    # ---- nxbt initialisieren ----
    nx = nxbt.Nxbt()
    print(f"Verfügbare Bluetooth-Adapter: {nx.get_available_adapters()}")

    nx_controllers = []
    for idx, pg_ctrl in enumerate(pygame_controllers):
        # Adapter kann bei Bedarf angepasst werden (hier fest /org/bluez/hci0)
        adapter = '/org/bluez/hci0'
        try:
            ctrl_idx = nx.create_controller(nxbt.PRO_CONTROLLER, adapter)
            print(f"Emulierter Controller {idx} erstellt (index={ctrl_idx}). Warte auf Verbindung zur Switch ...")
            nx.wait_for_connection(ctrl_idx)
            print(f"Controller {idx} verbunden.")
            nx_controllers.append(ctrl_idx)
        except Exception as e:
            print(f"Fehler beim Erstellen von Controller {idx}: {e}")
            return  # im Fehlerfall abbrechen (oder nur fehlschlagende ignorieren)

    # ---- Log-Datei vorbereiten ----
    ensure_data_dir()
    log_path = next_log_path()
    print(f"Logging to {log_path}")

    with open(log_path, 'w', encoding='utf-8') as log_file:
        running = True
        target_period = 1.0 / 120.0
        last_time = time.time()

        while running:
            try:
                start_loop = time.time()

                # Jeden Controller einzeln behandeln
                for idx, pg_ctrl in enumerate(pygame_controllers):
                    save_state(log_file,
                               idx, nx.state.get(nx_controllers[idx]),
                               pg_ctrl.get_input())

                # Framerate einhalten
                elapsed = time.time() - start_loop
                sleep_time = target_period - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)

            except KeyboardInterrupt:
                print("Abbruch durch Benutzer.")
                running = False
            except Exception as e:
                print(f"Fehler in Hauptschleife: {e}")
                running = False

def save_state(file, controller_index, state, pg_input):
    if state is None:
        entry = {
            "time": time.time(),
            "controller_index": controller_index,
            "missing_state": True,
            "pygame_input": pg_input
        }
    else:
        state_converted = convert_proxy(state)
        entry = {
            "time": time.time(),
            "controller_index": controller_index,
            "nxbt_state": state_converted.get("state"),
            "errors": state_converted.get("errors"),
            "direct_input": state_converted.get("direct_input"),
            "pygame_input": pg_input
        }

    file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    file.flush()

def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def next_log_path() -> Path:
    existing = sorted(DATA_DIR.glob(f"{BASE_NAME}_*.jsonl"))
    if not existing:
        idx = 1
    else:
        last = existing[-1].stem
        try:
            idx = int(last.split("_")[-1]) + 1
        except Exception:
            idx = len(existing) + 1
    return DATA_DIR / f"{BASE_NAME}_{idx:04d}.jsonl"

def convert_proxy(obj):
    """
    Rekursive Umwandlung von Manager-Proxies in normale Python-Objekte.
    - Mapping (z.B. DictProxy) → dict
    - Sequenz (z.B. Liste, aber kein String) → list
    - Sonstige Objekte → unverändert
    """
    if isinstance(obj, Mapping):
        return {k: convert_proxy(v) for k, v in obj.items()}
    if isinstance(obj, Sequence) and not isinstance(obj, str):
        return [convert_proxy(item) for item in obj]
    return obj

if __name__ == '__main__':
    main()