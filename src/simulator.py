from datetime import datetime

DEFAULT_INITIAL_MODE = "SBU"

def run_simulation(schedule: list, initial_mode: str = DEFAULT_INITIAL_MODE):
    """
    Simulates ANENJI ANJ 4000W Inverter RS-232 priority changes.
    Displays current price, reference peak price, and drop percentage for auditability.
    """
    print("\n" + "=" * 90)
    print("ANENJI ANJ 4000W / 24V INVERTER SIMULATION (RS-232 DRIVER MOCK)")
    print(f"Initial State: {initial_mode}")
    print("=" * 90)

    current_mode = initial_mode
    switch_count = 0

    for item in schedule:
        dt = datetime.fromisoformat(item["datetime"])
        target_mode = item["target_mode"]
        price = item["price_kwh"]
        ref_peak = item.get("ref_peak_avg", 0.0)

        # Calculate percentage drop relative to peak average if peak price exists
        if ref_peak > 0:
            diff_pct = ((ref_peak - price) / ref_peak) * 100.0
            price_info = f"Price: {price:.5f} €/kWh | Ref Peak Avg: {ref_peak:.5f} €/kWh | Drop: {diff_pct:5.1f}%"
        else:
            price_info = f"Price: {price:.5f} €/kWh (Time-based / Fixed Window)"

        # Log event only when state changes
        if target_mode != current_mode:
            switch_count += 1
            print(
                f"[{dt.strftime('%H:%M')}] "
                f"RS-232 COMMAND TRIGGERED -> Mode: {current_mode} => {target_mode:<3} | {price_info}"
            )
            current_mode = target_mode
    # when 0 switches occur
    if switch_count == 0:
        first_record = schedule[0]
        ref_peak = first_record.get("ref_peak_avg", 0.0)
        # Grab a sample midday record from index 40 (~10:00 AM)
        sample_midday = schedule[40]
        mid_price = sample_midday["price_kwh"]

        print(f"[NO SWITCHES] Target mode remained '{initial_mode}' throughout all 96 intervals.")
        if ref_peak > 0:
            diff_pct = ((ref_peak - mid_price) / ref_peak) * 100.0
            print(f"             Ref Peak Avg : {ref_peak:.5f} €/kWh")
            print(f"             Midday Price : {mid_price:.5f} €/kWh (Drop: {diff_pct:.1f}%)")
        

    print("=" * 90)
    print(f"Simulation Finished. Total RS-232 Commands Simulated: {switch_count}")
    print(f"Final Inverter Mode: {current_mode}")
    print("+" * 90)

    # Allows running simulator.py directly for quick unit testing
if __name__ == "__main__":
    from config import TIMEZONE, INSTALLATION_MODE
    from price_store import get_prices
    from decision_engine import process_day_schedule

    today = datetime.now(TIMEZONE).date()
    prices = get_prices(today)
    schedule = process_day_schedule(prices, mode=INSTALLATION_MODE)
    
    run_simulation(schedule)