import threading
import time
import pygame
from pygame.locals import *

# Mapping von pygame-Buttons zu nxbt-Button-Namen
BUTTON_MAPPING = {
    0: "A",
    1: "B",
    2: "X",
    3: "Y",
    4: "MINUS",
    5: "HOME",
    6: "PLUS",
    7: "L_STICK_PRESS",
    8: "R_STICK_PRESS",
    9: "L",
    10: "R",
    11: "DPAD_UP",
    12: "DPAD_DOWN",
    13: "DPAD_LEFT",
    14: "DPAD_RIGHT",
    15: "CAPTURE",
}

# Mapping von pygame-HAT zu nxbt-DPAD
HAT_TO_DPAD = {
    (0, 1): {"DPAD_UP": True},
    (0, -1): {"DPAD_DOWN": True},
    (-1, 0): {"DPAD_LEFT": True},
    (1, 0): {"DPAD_RIGHT": True},
    (1, 1): {"DPAD_UP": True, "DPAD_RIGHT": True},
    (1, -1): {"DPAD_DOWN": True, "DPAD_RIGHT": True},
    (-1, 1): {"DPAD_UP": True, "DPAD_LEFT": True},
    (-1, -1): {"DPAD_DOWN": True, "DPAD_LEFT": True},
}


class PyGameController:
    def __init__(self, controller_index=0):
        pygame.init()
        pygame.joystick.init()

        if pygame.joystick.get_count() == 0:
            raise RuntimeError("Kein Controller gefunden!")

        self.joystick = pygame.joystick.Joystick(controller_index)
        self.joystick.init()

        self.running = True
        self.input_lock = threading.Lock()

        print(f"Controller gefunden: {self.joystick.get_name()}")
        print(f"Achsen: {self.joystick.get_numaxes()}, Buttons: {self.joystick.get_numbuttons()}")

        # Starte Event-Loop in eigenem Thread
        self.thread = threading.Thread(target=self._event_loop, daemon=True)
        self.thread.start()

    def _event_loop(self):
        """Vereinfachte Event-Loop, die nur pygame-Events verarbeitet."""
        while self.running:
            pygame.event.pump()  # Verarbeite pygame-Events
            time.sleep(0.001)  # Kurze Pause, um CPU zu schonen

    def get_input(self):
        """Holt den aktuellen Input-Status und gibt ein nxbt-kompatibles Input-Paket zurück."""
        # Erstelle ein leeres nxbt-Input-Paket
        input_packet = self._create_empty_input()

        with self.input_lock:
            # Aktualisiere Button-Zustände
            for button_id in range(self.joystick.get_numbuttons()):
                pressed = self.joystick.get_button(button_id)
                self._update_button_in_packet(input_packet, button_id, pressed)

            # Aktualisiere Hat (DPAD)
            for hat_id in range(self.joystick.get_numhats()):
                hat_value = self.joystick.get_hat(hat_id)
                self._update_hat_in_packet(input_packet, hat_value)

            # Aktualisiere Achsen (Sticks)
            self._update_axes_in_packet(input_packet)

        return input_packet

    def _update_button_in_packet(self, packet, button_id, pressed):
        """Aktualisiert einen Button im Input-Paket."""
        nxbt_button = BUTTON_MAPPING.get(button_id)
        if nxbt_button:
            if nxbt_button == "L_STICK_PRESS":
                packet["L_STICK"]["PRESSED"] = pressed
            elif nxbt_button == "R_STICK_PRESS":
                packet["R_STICK"]["PRESSED"] = pressed
            else:
                packet[nxbt_button] = pressed

    def _update_hat_in_packet(self, packet, hat_value):
        """Aktualisiert den DPAD im Input-Paket basierend auf dem Hat-Wert."""
        # Reset DPAD
        for dpad in ["DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT"]:
            packet[dpad] = False

        # Setze neue DPAD-Werte
        if hat_value in HAT_TO_DPAD:
            for dpad, state in HAT_TO_DPAD[hat_value].items():
                packet[dpad] = state

    def _update_axes_in_packet(self, packet):
        """Aktualisiert die Stick-Positionen im Input-Paket."""
        # Linker Stick (oft Achse 0 und 1)
        if self.joystick.get_numaxes() >= 2:
            left_x = self.joystick.get_axis(0)
            left_y = self.joystick.get_axis(1)
            packet["L_STICK"]["X_VALUE"] = int(left_x * 100)
            packet["L_STICK"]["Y_VALUE"] = int(left_y * 100)

        # Rechter Stick (oft Achse 2 und 3)
        if self.joystick.get_numaxes() >= 4:
            right_x = self.joystick.get_axis(2)
            right_y = self.joystick.get_axis(3)
            packet["R_STICK"]["X_VALUE"] = int(right_x * 100)
            packet["R_STICK"]["Y_VALUE"] = int(right_y * 100)

        # Trigger (oft Achse 4 und 5)
        if self.joystick.get_numaxes() >= 5:
            left_trigger = self.joystick.get_axis(4)  # Oft ZL
            packet["ZL"] = left_trigger > 0.1
        if self.joystick.get_numaxes() >= 6:
            right_trigger = self.joystick.get_axis(5)  # Oft ZR
            packet["ZR"] = right_trigger > 0.1

    def _create_empty_input(self):
        """Erstellt ein leeres nxbt-Input-Paket mit der nxbt-Methode."""
        return {
            "L_STICK": {
                "PRESSED": False,
                "X_VALUE": 0,
                "Y_VALUE": 0,
                "LS_UP": False,
                "LS_LEFT": False,
                "LS_RIGHT": False,
                "LS_DOWN": False
            },
            "R_STICK": {
                "PRESSED": False,
                "X_VALUE": 0,
                "Y_VALUE": 0,
                "RS_UP": False,
                "RS_LEFT": False,
                "RS_RIGHT": False,
                "RS_DOWN": False
            },
            "DPAD_UP": False,
            "DPAD_LEFT": False,
            "DPAD_RIGHT": False,
            "DPAD_DOWN": False,
            "L": False,
            "ZL": False,
            "R": False,
            "ZR": False,
            "JCL_SR": False,
            "JCL_SL": False,
            "JCR_SR": False,
            "JCR_SL": False,
            "PLUS": False,
            "MINUS": False,
            "HOME": False,
            "CAPTURE": False,
            "Y": False,
            "X": False,
            "B": False,
            "A": False
        }

    def close(self):
        """Schließt den Controller und gibt Ressourcen frei."""
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        pygame.quit()

