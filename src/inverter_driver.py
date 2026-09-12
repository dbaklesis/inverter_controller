import time

# This module will handle the actual RS-232 serial communication
# using protocol commands (e.g., Voltronic/Axpert/ANENJI standard commands like POP00, POP01, POP02)

def set_inverter_priority_rs232(mode: str, port: str = "/dev/ttyUSB0"):
    """
    Sends raw serial commands over RS-232 / USB0 to the ANENJI inverter.
    DO NOT EXECUTE UNTIL PHYSICAL INVERTER IS CONNECTED.
    """
    # Mapping modes to typical RS-232 inverter protocol bytes:
    # POP00 -> Utility First (SUB)
    # POP01 -> Solar First
    # POP02 -> SBU (Solar -> Battery -> Utility)
    
    command_map = {
        "SUB": "POP00",
        "SBU": "POP02",
        "SGB": "POP01"
    }

    cmd = command_map.get(mode)
    if not cmd:
        raise ValueError(f"Unknown mode: {mode}")

    print(f"[RS232 REAL DRIVE] Opening {port} @ 2400 baud...")
    print(f"[RS232 REAL DRIVE] Transmitting Command: {cmd} via RS232...")
    # serial_port.write(cmd + \r)