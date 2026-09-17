import time
from datetime import datetime, time as dtime
from config import TIMEZONE, INSTALLATION_MODE, DATA_SOURCE
from price_store import get_prices
from decision_engine import process_day_schedule
from inverter_driver import apply_inverter_mode

def run_daemon():
    print(f"[DAEMON STARTED] Mode: {INSTALLATION_MODE} | Source: {DATA_SOURCE}")
    last_interval = None

    while True:
        try:
            now = datetime.now(TIMEZONE)
            today = now.date()
            current_interval = (now.hour, now.minute // 15)

            # Evaluate at the start of each 15-minute slot
            if current_interval != last_interval:
                print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] Interval Check...")

                # get_prices automatically downloads if cache is missing for 'today'
                prices = get_prices(today, source=DATA_SOURCE)
                schedule = process_day_schedule(prices, mode=INSTALLATION_MODE)

                # Identify active 15-minute slot target mode
                current_position = (now.hour * 4) + (now.minute // 15) + 1
                target_mode = schedule[current_position - 1]["target_mode"]

                # Trigger RS-232 command if state change is needed
                apply_inverter_mode(target_mode)

                last_interval = current_interval

        except Exception as err:
            print(f"[DAEMON ERROR] {err}")

        # Poll every 30 seconds
        time.sleep(30)

if __name__ == "__main__":
    run_daemon()