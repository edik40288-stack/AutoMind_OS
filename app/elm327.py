from __future__ import annotations

import re
import time
from typing import Dict, List, Optional, Tuple

import serial
from serial.tools import list_ports

from .dtc_db import describe
from .models import DTC, LiveData


class ELM327Error(RuntimeError):
    pass


def available_ports() -> List[Dict[str, str]]:
    return [
        {
            "device": p.device,
            "description": p.description or "",
            "manufacturer": p.manufacturer or "",
        }
        for p in list_ports.comports()
    ]


class ELM327:
    def __init__(self, port: str, baudrate: int = 38400, timeout: float = 2.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser: Optional[serial.Serial] = None

    def connect(self) -> None:
        try:
            self.ser = serial.Serial(
                self.port,
                self.baudrate,
                timeout=self.timeout,
                write_timeout=self.timeout,
            )
            time.sleep(1.0)
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            self.command("ATZ", wait=1.2)
            self.command("ATE0")
            self.command("ATL0")
            self.command("ATS0")
            self.command("ATH0")
            self.command("ATSP0")
        except Exception as exc:
            self.close()
            raise ELM327Error(f"Не удалось подключиться к {self.port}: {exc}") from exc

    def close(self) -> None:
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.ser = None

    def command(self, cmd: str, wait: float = 0.15) -> str:
        if not self.ser:
            raise ELM327Error("Адаптер не подключён")
        self.ser.reset_input_buffer()
        self.ser.write((cmd.strip() + "\r").encode("ascii"))
        self.ser.flush()
        time.sleep(wait)

        chunks = []
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            data = self.ser.read(self.ser.in_waiting or 1)
            if data:
                chunks.append(data)
                if b">" in b"".join(chunks):
                    break
            else:
                time.sleep(0.03)

        text = b"".join(chunks).decode("ascii", errors="ignore")
        text = text.replace(">", "").replace("\r", "\n")
        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and line.strip().upper() != cmd.upper()
        ]
        return " ".join(lines)

    def adapter_name(self) -> str:
        return self.command("ATI")

    def protocol(self) -> str:
        return self.command("ATDP")

    @staticmethod
    def _hex_bytes(response: str) -> List[int]:
        cleaned = re.sub(r"[^0-9A-Fa-f]", "", response)
        if len(cleaned) % 2:
            cleaned = cleaned[:-1]
        return [int(cleaned[i:i+2], 16) for i in range(0, len(cleaned), 2)]

    def read_pid(self, pid: str) -> Optional[List[int]]:
        response = self.command(f"01{pid}")
        if any(x in response.upper() for x in ("NO DATA", "ERROR", "UNABLE", "?")):
            return None
        data = self._hex_bytes(response)
        target = [0x41, int(pid, 16)]
        for i in range(len(data) - 1):
            if data[i:i+2] == target:
                return data[i+2:]
        return None

    def read_live_data(self) -> LiveData:
        live = LiveData(raw={})

        pid_map = {
            "0C": "rpm",
            "05": "coolant",
            "0F": "intake",
            "0D": "speed",
            "11": "throttle",
            "06": "stft",
            "07": "ltft",
            "42": "voltage",
        }

        values: Dict[str, Optional[List[int]]] = {}
        for pid, name in pid_map.items():
            try:
                values[name] = self.read_pid(pid)
            except Exception:
                values[name] = None

        if values["rpm"] and len(values["rpm"]) >= 2:
            live.rpm = ((values["rpm"][0] * 256) + values["rpm"][1]) / 4
        if values["coolant"]:
            live.coolant_c = values["coolant"][0] - 40
        if values["intake"]:
            live.intake_air_c = values["intake"][0] - 40
        if values["speed"]:
            live.speed_kmh = values["speed"][0]
        if values["throttle"]:
            live.throttle_pct = round(values["throttle"][0] * 100 / 255, 1)
        if values["stft"]:
            live.fuel_trim_short_pct = round(values["stft"][0] * 100 / 128 - 100, 1)
        if values["ltft"]:
            live.fuel_trim_long_pct = round(values["ltft"][0] * 100 / 128 - 100, 1)
        if values["voltage"] and len(values["voltage"]) >= 2:
            live.battery_v = round(((values["voltage"][0] * 256) + values["voltage"][1]) / 1000, 2)

        for key, value in values.items():
            live.raw[key] = "" if value is None else " ".join(f"{b:02X}" for b in value)
        return live

    def read_dtcs(self) -> List[DTC]:
        response = self.command("03")
        if any(x in response.upper() for x in ("NO DATA", "ERROR", "UNABLE", "?")):
            return []

        data = self._hex_bytes(response)
        start = None
        for i in range(len(data) - 1):
            if data[i:i+2] == [0x43, 0x00] or data[i] == 0x43:
                start = i + 1
                break
        if start is None:
            return []

        payload = data[start:]
        if payload and payload[0] == 0x00:
            payload = payload[1:]

        dtcs: List[DTC] = []
        for i in range(0, len(payload) - 1, 2):
            a, b = payload[i], payload[i+1]
            if a == 0 and b == 0:
                continue
            family = "PCBU"[(a & 0xC0) >> 6]
            first = (a & 0x30) >> 4
            code = f"{family}{first}{a & 0x0F:X}{b:02X}"
            dtcs.append(DTC(code=code, description=describe(code)))
        return dtcs
