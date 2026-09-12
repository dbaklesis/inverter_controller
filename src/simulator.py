from datetime import datetime

def run_simulation(schedule: list):
    """
    Simulates the ANENJI ANJ 4000W Inverter behavior and logs RS-232 trigger events.
    """
    print("\n" + "=" * 80)
    print("ANENJI ANJ 4000W / 24V INVERTER SIMULATION (RS-232 DRIVER MOCK)")
    print("=" * 80)

    current_mode = None
    switch_count = 0

    for item in schedule:
        dt = datetime.fromisoformat(item["datetime"])
        target_mode = item["target_mode"]
        price = item["price_kwh"]

        # Track mode transitions
        if target_mode != current_mode:
            switch_count += 1
            previous_mode = current_mode if current_mode else "INIT (UNKNOWN)"
            current_mode = target_mode

            print(
                f"[{dt.strftime('%H:%M')}] "
                f"RS-232 CMD TRIGGERED -> Change Mode: {previous_mode} => {current_mode} "
                f"| Market Price: {price:.5f} €/kWh"
            )

    print("=" * 80)
    print(f"Simulation Finished. Total RS-232 Commands Simulated: {switch_count}")
    print("=" * 80)

    # Allows running simulator.py directly for quick unit testing
if __name__ == "__main__":
    from config import TIMEZONE, INSTALLATION_MODE
    from price_store import get_prices
    from decision_engine import process_day_schedule

    today = datetime.now(TIMEZONE).date()
    prices = get_prices(today)
    schedule = process_day_schedule(prices, mode=INSTALLATION_MODE)
    
    run_simulation(schedule)