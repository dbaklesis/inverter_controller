from datetime import datetime, date
from config import INSTALLATION_MODE, TIMEZONE

DEFAULT_INITIAL_MODE = "SBU"

def get_ref_peak_window_label(dt: datetime) -> str:
    """
    Returns the time window string represented by the Reference Peak Average.
    """
    # High Summer: June, July, August, September (Months 6, 7, 8, 9)
    if dt.month in [6, 7, 8, 9]:
        return "20:00 - 23:00 (High Summer Peak Window)"
    # Spring / Autumn / Winter: October through May
    return "17:00 - 21:00 (Spring/Autumn Peak Window)"


def run_simulation(
    schedule: list, 
    initial_mode: str = DEFAULT_INITIAL_MODE, 
    mode: str = INSTALLATION_MODE,
    simulated_date: date = None
):
    """
    Simulates ANENJI ANJ 4000W Inverter RS-232 priority changes.
    Displays installation mode, active reference peak window, and static peak baseline average in header.
    """
    first_dt = datetime.fromisoformat(schedule[0]["datetime"])
    
    # If simulated_date is provided, use it for header date and peak window resolution
    if simulated_date:
        header_date = simulated_date
        eval_dt = first_dt.replace(year=simulated_date.year, month=simulated_date.month, day=simulated_date.day)
    else:
        header_date = first_dt.date()
        eval_dt = first_dt

    peak_window_str = get_ref_peak_window_label(eval_dt)
    ref_peak_avg = schedule[0].get("ref_peak_avg", 0.0)

    print("\n" + "=" * 90)
    print(f"ANENJI ANJ 4000W / 24V INVERTER SIMULATION - {header_date.strftime('%Y-%m-%d')}")
    print(f"Installation Mode : {mode}")
    if mode.upper() == "DIGITAL":
        print(f"Ref Peak Window   : {peak_window_str}")
        print(f"Ref Peak Avg      : {ref_peak_avg:.5f} €/kWh")
    print(f"Initial State     : {initial_mode}")
    print("=" * 90)

    current_mode = initial_mode
    switch_count = 0

    for item in schedule:
        dt = datetime.fromisoformat(item["datetime"])
        target_mode = item["target_mode"]
        price = item["price_kwh"]

        # Build concise price info
        if mode.upper() == "DIGITAL" and ref_peak_avg > 0:
            diff_pct = ((ref_peak_avg - price) / ref_peak_avg) * 100.0
            price_info = f"Price: {price:.5f} €/kWh | Drop: {diff_pct:5.1f}%"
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

    # When 0 switches occur
    if switch_count == 0:
        sample_midday = schedule[40]  # Sample midday record (~10:00 AM)
        mid_price = sample_midday["price_kwh"]

        print(f"[NO SWITCHES] Target mode remained '{initial_mode}' throughout all 96 intervals.")
        if mode.upper() == "DIGITAL" and ref_peak_avg > 0:
            diff_pct = ((ref_peak_avg - mid_price) / ref_peak_avg) * 100.0
            print(f"             Sample Midday Price: {mid_price:.5f} €/kWh (Drop: {diff_pct:.1f}%)")

    print("=" * 90)
    print(f"Simulation Finished. Total RS-232 Commands Simulated: {switch_count}")
    print(f"Final Inverter Mode: {current_mode}")
    print("+" * 90)


if __name__ == "__main__":
    from price_store import get_prices
    from decision_engine import process_day_schedule

    today = datetime.now(TIMEZONE).date()
    prices_today = get_prices(today)

    # 1. Actual High Summer Run (September)
    print("\n>>> RUN 1: ACTUAL HIGH SUMMER RULES <<<")
    schedule_summer = process_day_schedule(prices_today, mode=INSTALLATION_MODE)
    run_simulation(schedule_summer, mode=INSTALLATION_MODE)

    # 2. Simulated Spring/Autumn Run (Forced October Rules on Today's Prices)
    print("\n>>> RUN 2: SIMULATED SPRING/AUTUMN RULES <<<")
    spring_autumn_date = date(2026, 10, 15)  # Triggers Spring/Autumn seasonal baseline
    schedule_spring_autumn = process_day_schedule(
        prices_today, 
        mode=INSTALLATION_MODE, 
        override_date=spring_autumn_date
    )
    run_simulation(
        schedule_spring_autumn, 
        mode=INSTALLATION_MODE, 
        simulated_date=spring_autumn_date
    )