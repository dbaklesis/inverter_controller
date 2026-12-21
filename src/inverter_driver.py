import time
from config import ENABLE_REAL_RS232, RS232_PORT

def set_inverter_priority_rs232(mode: str, port: str = RS232_PORT):
    """
    Sends raw serial commands over RS-232 to the ANENJI inverter.
    Port and real-drive toggle are dynamically pulled from config.json.
    """
    command_map = {
        "SUB": "POP00",
        "SGB": "POP00",  # Map SGB to SUB protocol byte POP00
        "SBU": "POP02",
    }

    cmd = command_map.get(mode)
    if not cmd:
        raise ValueError(f"Unknown mode: {mode}")

    if ENABLE_REAL_RS232:
        try:
            import serial
        except ImportError as err:
            raise RuntimeError(
                "pyserial is required when ENABLE_REAL_RS232 is true. "
                "Install it with: pip install pyserial"
            ) from err

        print(f"[RS232 REAL DRIVE] Opening {port} @ 2400 baud...")
        print(f"[RS232 REAL DRIVE] Transmitting Command: {cmd} via RS232...")
        with serial.Serial(port, 2400, timeout=2) as ser:
            ser.write(f"{cmd}\r".encode("utf-8"))
            ser.flush()
    else:
        print(
            f"[RS232 MOCK DRIVE] Real execution disabled in config.json. "
            f"(Target Port: {port} | Mode: {mode} -> Cmd: {cmd})"
        )


def apply_inverter_mode(mode: str, port: str = RS232_PORT):
    """
    Wrapper function called by daemon.py to execute inverter mode switching.
    """
    set_inverter_priority_rs232(mode=mode, port=port)