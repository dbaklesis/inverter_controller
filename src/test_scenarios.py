from datetime import datetime
from zoneinfo import ZoneInfo
from decision_engine import process_day_schedule, get_season_analog, get_season_digital
from simulator import run_simulation

TZ = ZoneInfo("Europe/Athens")

def generate_mock_prices(date_str, default_price=0.20, mid_day_price=0.02):
    """
    Generates a synthetic 96-record array for testing logic windows.
    """
    records = []
    base_dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=TZ)
    
    for i in range(96):
        hour = i // 4
        dt = base_dt.replace(hour=hour, minute=(i % 4) * 15)
        
        # Apply lower price during midday hours to test percentage thresholds
        price = mid_day_price if 8 <= hour < 18 else default_price
        
        records.append({
            "position": i + 1,
            "datetime": dt.isoformat(),
            "price_mwh": price * 1000.0,
            "price_kwh": price,
        })
    return records


def print_test_header(test_num: int, title: str, mode: str, date_str: str):
    """
    Prints window parameters for test auditability.
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=TZ)
    
    if mode == "ANALOG":
        season = get_season_analog(dt)
        eval_window = "15:00 - 17:00" if season == "SUMMER" else "03:00 - 05:00"
        ref_window = "N/A (Fixed Time Window)"
    else:
        season = get_season_digital(dt)
        eval_window = "09:00 - 17:00" if season == "SPRING_AUTUMN" else "08:00 - 18:00"
        ref_window = "17:00 - 21:00" if season == "SPRING_AUTUMN" else "20:00 - 23:00"

    print("\n\nS is Solar")
    print("G/U is Grid/Utility")
    print("B is Battery")
    print("\n" + "+" * 90)
    print(f"TEST {test_num}: {title.upper()}")
    print("=" * 90)
    print(f" Mode               : {mode}")
    print(f" Test Date          : {date_str} ({season})")
    print(f" Evaluation Window  : {eval_window}")
    print(f" Ref Peak Window    : {ref_window}")
    print("=" * 90)


def run_all_tests():
    # Test 1: Analog Summer
    print_test_header(1, "Analog Mode (Summer)", "ANALOG", "2026-07-15")
    prices1 = generate_mock_prices("2026-07-15")
    run_simulation(process_day_schedule(prices1, mode="ANALOG"))

    # Test 2: Analog Winter
    print_test_header(2, "Analog Mode (Winter)", "ANALOG", "2026-01-15")
    prices2 = generate_mock_prices("2026-01-15")
    run_simulation(process_day_schedule(prices2, mode="ANALOG"))

    # Test 3: Digital Spring-Autumn (80%+ Drop)
    print_test_header(3, "Digital Mode (Spring-Autumn | 80%+ Drop)", "DIGITAL", "2026-12-10")
    prices3 = generate_mock_prices("2026-12-10", default_price=0.20, mid_day_price=0.01)
    run_simulation(process_day_schedule(prices3, mode="DIGITAL"))

    # Test 4: Digital High Summer (80%+ Drop)
    print_test_header(4, "Digital Mode (High Summer | 80%+ Drop)", "DIGITAL", "2026-08-10")
    prices4 = generate_mock_prices("2026-08-10", default_price=0.20, mid_day_price=0.01)
    run_simulation(process_day_schedule(prices4, mode="DIGITAL"))

    # Test 5: Digital High Summer (10% or less Drop)
    print_test_header(5, "Digital Mode (High Summer | Flat 5% Drop)", "DIGITAL", "2026-08-10")
    prices5 = generate_mock_prices("2026-08-10", default_price=0.20, mid_day_price=0.19)
    run_simulation(process_day_schedule(prices5, mode="DIGITAL"))


if __name__ == "__main__":
    run_all_tests()