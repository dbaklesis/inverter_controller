from datetime import datetime
from config import TIMEZONE, INSTALLATION_MODE
from price_store import get_prices
from decision_engine import process_day_schedule
from simulator import run_simulation

# HARDWARE CONNECTED FLAG
# Keep False while testing; set to True when RS-232 cable & inverter arrive.
ENABLE_REAL_RS232 = False

def main():
    today = datetime.now(TIMEZONE).date()
    print(f"ANJ Controller — Date: {today} | Installation: {INSTALLATION_MODE}")

    # 1. Fetch & Store Prices (ENTSO-E API / Local JSON)
    prices = get_prices(today, force_download=False)

    # 2. Decision Engine Processing (Analog/Digital Logic)
    schedule = process_day_schedule(prices, mode=INSTALLATION_MODE)

    # 3. Execution Phase
    if ENABLE_REAL_RS232:
        # Import real driver only when hardware is ready
        from inverter_driver import set_inverter_priority_rs232
        print("Executing on physical ANENJI inverter...")
        # (Pass current 15-min record to set_inverter_priority_rs232)
    else:
        # Run local simulator dry run
        run_simulation(schedule)

if __name__ == "__main__":
    main()