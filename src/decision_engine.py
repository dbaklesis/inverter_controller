from datetime import datetime
from config import INSTALLATION_MODE

# ANENJI Inverter Priority Modes:
# SUB  : Solar -> Grid (Utility) -> Battery (Grid charges battery / feeds load)
# SBU  : Solar -> Battery -> Grid (Utility)
# SGB  : Solar -> Grid (Utility) -> Battery (Solar first, Grid second, Battery third)

def get_season_analog(dt: datetime) -> str:
    """
    Analog Season Definition:
    - Summer: June 15 to September 15
    - Winter: September 16 to June 14
    """
    month = dt.month
    day = dt.day

    if (month == 6 and day >= 15) or (month in [7, 8]) or (month == 9 and day <= 15):
        return "SUMMER"
    return "WINTER"


def get_season_digital(dt: datetime) -> str:
    """
    Digital Season Definition:
    - High Summer  : June, July, August, September (Months 6, 7, 8, 9)
    - Spring-Autumn: October through May (Months 10, 11, 12, 1, 2, 3, 4, 5)
    """
    if dt.month in [6, 7, 8, 9]:
        return "HIGH_SUMMER"
    return "SPRING_AUTUMN"


def get_reference_peak_avg(records: list, peak_start_hour: int, peak_end_hour: int) -> float:
    """
    Calculates average price (€/kWh) during peak hours.
    """
    peak_prices = []
    for r in records:
        dt = datetime.fromisoformat(r["datetime"])
        if peak_start_hour <= dt.hour < peak_end_hour:
            peak_prices.append(r["price_kwh"])

    if not peak_prices:
        return 0.0
    return sum(peak_prices) / len(peak_prices)


def calculate_target_mode(dt: datetime, current_price_kwh: float, ref_peak_avg: float, mode: str) -> str:
    """
    Determines priority settings based on Analog vs Digital rules.
    """
    if mode == "ANALOG":
        season = get_season_analog(dt)
        hour = dt.hour

        if season == "SUMMER":
            # Summer: 15:00 to 17:00 -> Solar -> Grid (Charge Battery)
            if 15 <= hour < 17:
                return "SUB"
            else:
                return "SBU"
        else:
            # Winter: 03:00 to 05:00 -> Solar -> Grid (Charge Battery)
            if 3 <= hour < 5:
                return "SUB"
            else:
                return "SBU"

    elif mode == "DIGITAL":
        season = get_season_digital(dt)
        hour = dt.hour

        if season == "SPRING_AUTUMN":
            # Target Window: 09:00 to 17:00 | Reference Peak: 17:00 to 21:00
            if 9 <= hour < 17 and ref_peak_avg > 0:
                price_diff_pct = (ref_peak_avg - current_price_kwh) / ref_peak_avg

                if price_diff_pct >= 0.80:
                    return "SGB"  # Solar -> Grid -> Battery (>= 80% price drop)
                else:
                    return "SBU"  # Default off-peak / nominal behavior for <= 10% drop or standard rates
            else:
                return "SBU"

        elif season == "HIGH_SUMMER":
            # Target Window: 08:00 to 18:00 | Reference Peak: 20:00 to 23:00
            if 8 <= hour < 18 and ref_peak_avg > 0:
                price_diff_pct = (ref_peak_avg - current_price_kwh) / ref_peak_avg

                if price_diff_pct >= 0.80:
                    return "SGB"  # Solar -> Grid -> Battery (>= 80% price drop)
                else:
                    return "SBU"  # Solar -> Battery -> Grid
            else:
                return "SBU"

    return "SBU"


def process_day_schedule(records: list, mode: str = INSTALLATION_MODE, override_date=None) -> list:
    """
    Processes full 96-interval day schedule using specified decision rules.
    Supports optional override_date for testing different seasonal baselines.
    """
    eval_dt = override_date if override_date else datetime.fromisoformat(records[0]["datetime"])

    # Determine reference peak average price for Digital Mode threshold calculations
    ref_peak_avg = 0.0
    if mode == "DIGITAL":
        digital_season = get_season_digital(eval_dt)
        if digital_season == "SPRING_AUTUMN":
            ref_peak_avg = get_reference_peak_avg(records, peak_start_hour=17, peak_end_hour=21)
        else:
            ref_peak_avg = get_reference_peak_avg(records, peak_start_hour=20, peak_end_hour=23)

    schedule = []
    for record in records:
        dt = datetime.fromisoformat(record["datetime"])
        
        # If override_date is active, evaluate rules using override_date's month/season
        if override_date:
            dt = dt.replace(year=override_date.year, month=override_date.month, day=override_date.day)

        target_mode = calculate_target_mode(dt, record["price_kwh"], ref_peak_avg, mode)

        schedule.append({
            "datetime": record["datetime"],
            "price_kwh": record["price_kwh"],
            "target_mode": target_mode,
            "ref_peak_avg": ref_peak_avg,
        })

    return schedule