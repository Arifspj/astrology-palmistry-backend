"""Vedic Astrology (Kundli) calculation engine using pyswisseph with Lahiri Ayanamsa."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

import swisseph as swe
from geopy.exc import GeopyError
from geopy.geocoders import Nominatim

try:
    from timezonefinder import TimezoneFinder
except ImportError:  # pragma: no cover - optional fallback if not yet installed
    TimezoneFinder = None  # type: ignore[assignment]


RASHIS: list[tuple[str, str, str]] = [
    ("Aries", "Mesha", "Mars"),
    ("Taurus", "Vrishabha", "Venus"),
    ("Gemini", "Mithuna", "Mercury"),
    ("Cancer", "Karka", "Moon"),
    ("Leo", "Simha", "Sun"),
    ("Virgo", "Kanya", "Mercury"),
    ("Libra", "Tula", "Venus"),
    ("Scorpio", "Vrishchika", "Mars"),
    ("Sagittarius", "Dhanu", "Jupiter"),
    ("Capricorn", "Makara", "Saturn"),
    ("Aquarius", "Kumbha", "Saturn"),
    ("Pisces", "Meena", "Jupiter"),
]

NAKSHATRAS: list[tuple[str, str]] = [
    ("Ashwini", "Ketu"),
    ("Bharani", "Venus"),
    ("Krittika", "Sun"),
    ("Rohini", "Moon"),
    ("Mrigashira", "Mars"),
    ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"),
    ("Pushya", "Saturn"),
    ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"),
    ("Purva Phalguni", "Venus"),
    ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"),
    ("Chitra", "Mars"),
    ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"),
    ("Anuradha", "Saturn"),
    ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"),
    ("Purva Ashadha", "Venus"),
    ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"),
    ("Dhanishta", "Mars"),
    ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"),
    ("Uttara Bhadrapada", "Saturn"),
    ("Revati", "Mercury"),
]

PLANET_IDS: list[tuple[str, str, int]] = [
    ("Sun", "Surya", swe.SUN),
    ("Moon", "Chandra", swe.MOON),
    ("Mars", "Mangal", swe.MARS),
    ("Mercury", "Budha", swe.MERCURY),
    ("Jupiter", "Guru", swe.JUPITER),
    ("Venus", "Shukra", swe.VENUS),
    ("Saturn", "Shani", swe.SATURN),
    ("Rahu", "Rahu", swe.MEAN_NODE),
]

_GEOLOCATOR = Nominatim(user_agent="vedic_astrology_palmistry_backend/1.0", timeout=10)
_TIMEZONE_FINDER = TimezoneFinder() if TimezoneFinder is not None else None


def get_location_details(city: str, country: str) -> dict[str, Any]:
    """Fetch latitude, longitude, and IANA timezone from city and country using Nominatim."""
    query = f"{city.strip()}, {country.strip()}"
    try:
        location = _GEOLOCATOR.geocode(query, addressdetails=True)
    except GeopyError as exc:
        raise RuntimeError(f"Geocoding request failed for '{query}': {exc}") from exc

    if location is None:
        raise ValueError(f"Could not find coordinates for location: '{query}'")

    latitude = float(location.latitude)
    longitude = float(location.longitude)
    tz_name = resolve_timezone(latitude, longitude, country)

    return {
        "query": query,
        "display_name": location.address,
        "city": city.strip(),
        "country": country.strip(),
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        "timezone": tz_name,
    }


def resolve_timezone(latitude: float, longitude: float, country: str = "") -> str:
    """Resolve an IANA timezone name from coordinates."""
    if _TIMEZONE_FINDER is not None:
        tz_name = _TIMEZONE_FINDER.timezone_at(lng=longitude, lat=latitude)
        if not tz_name:
            tz_name = _TIMEZONE_FINDER.closest_timezone_at(lng=longitude, lat=latitude)
        if tz_name:
            return tz_name

    # Lightweight fallback for India if timezonefinder is unavailable.
    if country.strip().lower() in {"india", "in", "bharat"}:
        return "Asia/Kolkata"

    raise ValueError(
        "Could not determine timezone for the given coordinates. "
        "Please ensure 'timezonefinder' is installed or provide an explicit timezone."
    )


def parse_birth_datetime(dob: str, birth_time: str, tz_name: str) -> tuple[datetime, datetime]:
    """Parse local DOB/time strings and return (local_dt, utc_dt)."""
    dob_clean = dob.strip()
    time_clean = birth_time.strip()

    date_formats = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %B %Y", "%d %b %Y", "%B %d, %Y")
    time_formats = ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M:%S %p")

    parsed_date = None
    for fmt in date_formats:
        try:
            parsed_date = datetime.strptime(dob_clean, fmt).date()
            break
        except ValueError:
            continue
    if parsed_date is None:
        raise ValueError(
            f"Unsupported date format '{dob}'. Use YYYY-MM-DD (e.g., 1998-08-15) or '15 August 1998'."
        )

    parsed_time = None
    for fmt in time_formats:
        try:
            parsed_time = datetime.strptime(time_clean, fmt).time()
            break
        except ValueError:
            continue
    if parsed_time is None:
        raise ValueError(
            f"Unsupported time format '{birth_time}'. Use HH:MM in 24-hour format (e.g., 14:30)."
        )

    tz = ZoneInfo(tz_name)
    local_dt = datetime.combine(parsed_date, parsed_time, tzinfo=tz)
    utc_dt = local_dt.astimezone(timezone.utc)
    return local_dt, utc_dt


def _format_sidereal_position(
    sidereal_longitude: float,
    lagna_rashi_index: int,
    speed_lon: float = 0.0,
    is_node: bool = False,
) -> dict[str, Any]:
    lon = sidereal_longitude % 360.0
    rashi_index = int(lon // 30)
    degree_in_rashi = lon % 30.0
    rashi_en, rashi_vedic, rashi_lord = RASHIS[rashi_index]

    nak_span = 360.0 / 27.0
    nak_index = int(lon // nak_span) % 27
    nak_offset = lon - (nak_index * nak_span)
    pada = int(nak_offset // (nak_span / 4.0)) + 1
    nak_name, nak_lord = NAKSHATRAS[nak_index]

    house = ((rashi_index - lagna_rashi_index) % 12) + 1
    retrograde = True if is_node else speed_lon < 0

    return {
        "longitude": round(lon, 4),
        "rashi_index": rashi_index + 1,
        "rashi": rashi_en,
        "rashi_vedic": rashi_vedic,
        "rashi_lord": rashi_lord,
        "degree_in_rashi": round(degree_in_rashi, 4),
        "degree_dms": _to_dms(degree_in_rashi),
        "nakshatra": nak_name,
        "nakshatra_lord": nak_lord,
        "pada": pada,
        "house": house,
        "retrograde": retrograde,
    }


def _to_dms(decimal_degrees: float) -> str:
    degrees = int(decimal_degrees)
    minutes_float = (decimal_degrees - degrees) * 60.0
    minutes = int(minutes_float)
    seconds = (minutes_float - minutes) * 60.0
    return f"{degrees:02d}°{minutes:02d}'{seconds:04.1f}\""


def calculate_kundli(
    dob: str,
    birth_time: str,
    city: str,
    country: str,
    name: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    tz_name: Optional[str] = None,
) -> dict[str, Any]:
    """Calculate Vedic Astrology planetary positions (Lahiri Ayanamsa).

    If latitude/longitude are omitted, Nominatim (geopy) is used to look up
    the coordinates and timezone for ``city`` and ``country``.
    """
    if latitude is None or longitude is None:
        location_info = get_location_details(city, country)
        lat = location_info["latitude"]
        lon = location_info["longitude"]
        resolved_tz = tz_name or location_info["timezone"]
    else:
        lat = float(latitude)
        lon = float(longitude)
        resolved_tz = tz_name or resolve_timezone(lat, lon, country)
        location_info = {
            "query": f"{city.strip()}, {country.strip()}",
            "display_name": f"{city.strip()}, {country.strip()}",
            "city": city.strip(),
            "country": country.strip(),
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
            "timezone": resolved_tz,
        }

    local_dt, utc_dt = parse_birth_datetime(dob, birth_time, resolved_tz)
    hour_ut = (
        utc_dt.hour
        + (utc_dt.minute / 60.0)
        + (utc_dt.second / 3600.0)
        + (utc_dt.microsecond / 3_600_000_000.0)
    )
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, hour_ut)

    # Configure Lahiri (Chitrapaksha) Ayanamsa for Indian Vedic Astrology.
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    ayanamsa = float(swe.get_ayanamsa_ut(jd_ut))
    calc_flags = swe.FLG_SIDEREAL | swe.FLG_SPEED

    # Sidereal Ascendant (Lagna). ascmc[0] is independent of house system.
    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P", swe.FLG_SIDEREAL)
    asc_lon = float(ascmc[0]) % 360.0
    lagna_rashi_index = int(asc_lon // 30)
    ascendant_data = _format_sidereal_position(asc_lon, lagna_rashi_index, speed_lon=0.0)
    ascendant_data["vedic_name"] = "Lagna"

    planets: dict[str, dict[str, Any]] = {}
    rahu_lon = 0.0
    for english_name, vedic_name, planet_id in PLANET_IDS:
        xx, _ = swe.calc_ut(jd_ut, planet_id, calc_flags)
        p_lon = float(xx[0]) % 360.0
        p_speed = float(xx[3])
        is_node = planet_id == swe.MEAN_NODE
        if is_node:
            rahu_lon = p_lon

        pdata = _format_sidereal_position(
            sidereal_longitude=p_lon,
            lagna_rashi_index=lagna_rashi_index,
            speed_lon=p_speed,
            is_node=is_node,
        )
        pdata["vedic_name"] = vedic_name
        planets[english_name] = pdata

    # Ketu is always exactly 180 degrees opposite Rahu.
    ketu_lon = (rahu_lon + 180.0) % 360.0
    ketu_data = _format_sidereal_position(
        sidereal_longitude=ketu_lon,
        lagna_rashi_index=lagna_rashi_index,
        is_node=True,
    )
    ketu_data["vedic_name"] = "Ketu"
    planets["Ketu"] = ketu_data

    moon_data = planets["Moon"]
    sun_data = planets["Sun"]

    return {
        "name": name.strip() if name else None,
        "birth_details": {
            "dob": local_dt.strftime("%Y-%m-%d"),
            "time": local_dt.strftime("%H:%M:%S"),
            "local_datetime": local_dt.isoformat(),
            "utc_datetime": utc_dt.isoformat(),
            "julian_day_ut": round(jd_ut, 6),
        },
        "location": location_info,
        "ayanamsa": {
            "system": "Lahiri (SIDM_LAHIRI)",
            "value_degrees": round(ayanamsa, 6),
        },
        "summary": {
            "lagna": f"{ascendant_data['rashi']} ({ascendant_data['rashi_vedic']})",
            "chandra_rashi": f"{moon_data['rashi']} ({moon_data['rashi_vedic']})",
            "janma_nakshatra": f"{moon_data['nakshatra']} (Pada {moon_data['pada']})",
            "surya_rashi": f"{sun_data['rashi']} ({sun_data['rashi_vedic']})",
        },
        "ascendant": ascendant_data,
        "planets": planets,
    }
