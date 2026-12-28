"""Verification script for astrology_engine.py using Lahiri Ayanamsa."""

from __future__ import annotations

import json
import sys

from astrology_engine import calculate_kundli


def main() -> None:
    sample_name = "Sample Native"
    sample_dob = "15 August 1998"
    sample_time = "14:30"
    sample_city = "Patna"
    sample_country = "India"

    print(
        f"Calculating Vedic Kundli for: {sample_dob}, {sample_time}, "
        f"{sample_city}, {sample_country}"
    )

    try:
        result = calculate_kundli(
            dob=sample_dob,
            birth_time=sample_time,
            city=sample_city,
            country=sample_country,
            name=sample_name,
        )
        geocoding_source = "Nominatim (geopy)"
    except RuntimeError as exc:
        # Fallback only if outbound network geocoding is blocked in an offline sandbox.
        print(f"\n[Note] Live Nominatim lookup unavailable ({exc}).")
        print("[Note] Retrying with known coordinates for Patna, India (25.5941°N, 85.1376°E, Asia/Kolkata)...")
        result = calculate_kundli(
            dob=sample_dob,
            birth_time=sample_time,
            city=sample_city,
            country=sample_country,
            name=sample_name,
            latitude=25.594095,
            longitude=85.137565,
            tz_name="Asia/Kolkata",
        )
        geocoding_source = "Fallback coordinates (offline environment)"

    print(f"\nGeocoding Source : {geocoding_source}")
    print(f"Coordinates      : {result['location']['latitude']}, {result['location']['longitude']}")
    print(f"Timezone         : {result['location']['timezone']}")
    print(f"Local DateTime   : {result['birth_details']['local_datetime']}")
    print(f"UTC DateTime     : {result['birth_details']['utc_datetime']}")
    print(f"Julian Day (UT)  : {result['birth_details']['julian_day_ut']}")
    print(f"Ayanamsa         : {result['ayanamsa']['system']} = {result['ayanamsa']['value_degrees']:.6f}°")

    print("\n=== Summary ===")
    for key, val in result["summary"].items():
        print(f"  {key:<18}: {val}")

    print("\n=== Ascendant & Planetary Positions (Sidereal / Vedic) ===")
    header = f"{'Body':<12} {'Vedic':<10} {'Rashi':<22} {'Deg':<12} {'Nakshatra (Pada)':<26} {'House':<6} {'Retro'}"
    print(header)
    print("-" * len(header))

    def print_row(label: str, pdata: dict) -> None:
        rashi_str = f"{pdata['rashi']} ({pdata['rashi_vedic']})"
        nak_str = f"{pdata['nakshatra']} ({pdata['pada']})"
        retro_str = "R" if pdata["retrograde"] else "-"
        print(
            f"{label:<12} {pdata['vedic_name']:<10} {rashi_str:<22} "
            f"{pdata['degree_dms']:<12} {nak_str:<26} {pdata['house']:<6} {retro_str}"
        )

    print_row("Ascendant", result["ascendant"])
    for planet_name, planet_data in result["planets"].items():
        print_row(planet_name, planet_data)

    # Sanity assertions to confirm math validity.
    expected_bodies = {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}
    assert set(result["planets"].keys()) == expected_bodies, "Missing expected planets!"
    rahu_lon = result["planets"]["Rahu"]["longitude"]
    ketu_lon = result["planets"]["Ketu"]["longitude"]
    diff = abs(((ketu_lon - rahu_lon) % 360.0) - 180.0)
    assert diff < 0.01, f"Ketu should be 180° opposite Rahu, got diff={diff}"
    for name, pdata in result["planets"].items():
        assert 0.0 <= pdata["longitude"] < 360.0, f"Invalid longitude for {name}"
        assert 1 <= pdata["house"] <= 12, f"Invalid house for {name}"
        assert 1 <= pdata["pada"] <= 4, f"Invalid pada for {name}"

    print("\n=== Full JSON Output Preview (truncated summary check passed) ===")
    print(json.dumps(result["summary"], indent=2))
    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    sys.exit(0)


if __name__ == "__main__":
    main()
