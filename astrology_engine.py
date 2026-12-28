"""Vedic Astrology (Kundli) calculation engine using pyswisseph with Lahiri Ayanamsa."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

import swisseph as swe
from geopy.exc import GeopyError
from geopy.geocoders import Nominatim

from vedic_extras import enrich_kundli_report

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

# Built-in fallback coordinates for common Indian cities (lat, lon, timezone)
# Used automatically if Nominatim times out, rate-limits, or is blocked.
INDIAN_CITY_COORDS: dict[str, tuple[float, float, str]] = {
    "samastipur": (25.8629, 85.7811, "Asia/Kolkata"),
    "patna": (25.5941, 85.1376, "Asia/Kolkata"),
    "muzaffarpur": (26.1209, 85.3647, "Asia/Kolkata"),
    "darbhanga": (26.1542, 85.8918, "Asia/Kolkata"),
    "begusarai": (25.4182, 86.1272, "Asia/Kolkata"),
    "gaya": (24.7914, 85.0002, "Asia/Kolkata"),
    "bhagalpur": (25.2425, 86.9842, "Asia/Kolkata"),
    "purnia": (25.7771, 87.4753, "Asia/Kolkata"),
    "ranchi": (23.3441, 85.3096, "Asia/Kolkata"),
    "jamshedpur": (22.8046, 86.2029, "Asia/Kolkata"),
    "dhanbad": (23.7957, 86.4304, "Asia/Kolkata"),
    "delhi": (28.6139, 77.2090, "Asia/Kolkata"),
    "new delhi": (28.6139, 77.2090, "Asia/Kolkata"),
    "noida": (28.5355, 77.3910, "Asia/Kolkata"),
    "gurugram": (28.4595, 77.0266, "Asia/Kolkata"),
    "gurgaon": (28.4595, 77.0266, "Asia/Kolkata"),
    "ghaziabad": (28.6692, 77.4538, "Asia/Kolkata"),
    "faridabad": (28.4089, 77.3178, "Asia/Kolkata"),
    "mumbai": (19.0760, 72.8777, "Asia/Kolkata"),
    "pune": (18.5204, 73.8567, "Asia/Kolkata"),
    "nagpur": (21.1458, 79.0882, "Asia/Kolkata"),
    "nashik": (19.9975, 73.7898, "Asia/Kolkata"),
    "kolkata": (22.5726, 88.3639, "Asia/Kolkata"),
    "calcutta": (22.5726, 88.3639, "Asia/Kolkata"),
    "siliguri": (26.7271, 88.3953, "Asia/Kolkata"),
    "bengaluru": (12.9716, 77.5946, "Asia/Kolkata"),
    "bangalore": (12.9716, 77.5946, "Asia/Kolkata"),
    "mysuru": (12.2958, 76.6394, "Asia/Kolkata"),
    "hyderabad": (17.3850, 78.4867, "Asia/Kolkata"),
    "chennai": (13.0827, 80.2707, "Asia/Kolkata"),
    "coimbatore": (11.0168, 76.9558, "Asia/Kolkata"),
    "kochi": (9.9312, 76.2673, "Asia/Kolkata"),
    "thiruvananthapuram": (8.5241, 76.9366, "Asia/Kolkata"),
    "ahmedabad": (23.0225, 72.5714, "Asia/Kolkata"),
    "surat": (21.1702, 72.8311, "Asia/Kolkata"),
    "vadodara": (22.3072, 73.1812, "Asia/Kolkata"),
    "jaipur": (26.9124, 75.7873, "Asia/Kolkata"),
    "jodhpur": (26.2389, 73.0243, "Asia/Kolkata"),
    "udaipur": (24.5854, 73.7125, "Asia/Kolkata"),
    "lucknow": (26.8467, 80.9462, "Asia/Kolkata"),
    "kanpur": (26.4499, 80.3319, "Asia/Kolkata"),
    "varanasi": (25.3176, 82.9739, "Asia/Kolkata"),
    "banaras": (25.3176, 82.9739, "Asia/Kolkata"),
    "prayagraj": (25.4358, 81.8463, "Asia/Kolkata"),
    "allahabad": (25.4358, 81.8463, "Asia/Kolkata"),
    "agra": (27.1767, 78.0081, "Asia/Kolkata"),
    "gorakhpur": (26.7606, 83.3732, "Asia/Kolkata"),
    "bhopal": (23.2599, 77.4126, "Asia/Kolkata"),
    "indore": (22.7196, 75.8577, "Asia/Kolkata"),
    "gwalior": (26.2183, 78.1828, "Asia/Kolkata"),
    "chandigarh": (30.7333, 76.7794, "Asia/Kolkata"),
    "amritsar": (31.6340, 74.8723, "Asia/Kolkata"),
    "ludhiana": (30.9010, 75.8573, "Asia/Kolkata"),
    "dehradun": (30.3165, 78.0322, "Asia/Kolkata"),
    "haridwar": (29.9457, 78.1642, "Asia/Kolkata"),
    "shimla": (31.1048, 77.1734, "Asia/Kolkata"),
    "srinagar": (34.0837, 74.7973, "Asia/Kolkata"),
    "guwahati": (26.1445, 91.7362, "Asia/Kolkata"),
    "bhubaneswar": (20.2961, 85.8245, "Asia/Kolkata"),
    "raipur": (21.2514, 81.6296, "Asia/Kolkata"),
}

_GEOLOCATOR = Nominatim(
    user_agent="JyotishStudioVedicApp/1.3 (https://github.com/Arifspj/astrology-palmistry-backend)",
    timeout=4,
)
_TIMEZONE_FINDER = TimezoneFinder() if TimezoneFinder is not None else None


def _lookup_fallback_city(city: str, country: str) -> Optional[dict[str, Any]]:
    country_norm = country.strip().lower()
    if country_norm not in {"india", "in", "bharat", ""}:
        return None
    city_norm = " ".join(city.strip().lower().split())
    coords = INDIAN_CITY_COORDS.get(city_norm)
    if coords is None:
        return None
    lat, lon, tz_name = coords
    return {
        "query": f"{city.strip()}, {country.strip()}",
        "display_name": f"{city.strip().title()}, India (built-in fallback)",
        "city": city.strip(),
        "country": country.strip() or "India",
        "latitude": round(lat, 6),
        "longitude": round(lon, 6),
        "timezone": tz_name,
        "source": "builtin_fallback",
    }


def get_location_details(city: str, country: str) -> dict[str, Any]:
    """Fetch latitude, longitude, and IANA timezone from city and country.

    Tries Nominatim with a strict 4-second timeout first, and automatically falls
    back to the built-in Indian city table if Nominatim times out or blocks requests.
    """
    query = f"{city.strip()}, {country.strip()}"
    nominatim_error: Optional[str] = None

    try:
        location = _GEOLOCATOR.geocode(query, addressdetails=True, timeout=4)
    except (GeopyError, OSError, TimeoutError) as exc:
        location = None
        nominatim_error = str(exc)

    if location is not None:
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
            "source": "nominatim",
        }

    fallback = _lookup_fallback_city(city, country)
    if fallback is not None:
        return fallback

    if nominatim_error:
        raise RuntimeError(
            f"Geocoding timed out or failed for '{query}': {nominatim_error}. "
            "Use Optional coordinates override (Latitude/Longitude) to continue."
        )
    raise ValueError(
        f"Could not find coordinates for '{query}'. "
        "Check the spelling or enter Latitude/Longitude manually."
    )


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
    gender: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    tz_name: Optional[str] = None,
) -> dict[str, Any]:
    """Calculate Vedic Astrology planetary positions (Lahiri Ayanamsa) plus full report extras.

    If latitude/longitude are omitted, Nominatim (geopy) is used with a 4s timeout
    and automatic fallback to built-in Indian city coordinates.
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
            "source": "manual_override",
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

    # Outer planets (displayed in Planets table alongside the 9 classical Vedic grahas).
    outer_planets: dict[str, dict[str, Any]] = {}
    for english_name, vedic_name, planet_id in [
        ("Uranus", "Arun", swe.URANUS),
        ("Neptune", "Varun", swe.NEPTUNE),
        ("Pluto", "Yam", swe.PLUTO),
    ]:
        xx, _ = swe.calc_ut(jd_ut, planet_id, calc_flags)
        pdata = _format_sidereal_position(
            sidereal_longitude=float(xx[0]) % 360.0,
            lagna_rashi_index=lagna_rashi_index,
            speed_lon=float(xx[3]),
            is_node=False,
        )
        pdata["vedic_name"] = vedic_name
        outer_planets[english_name] = pdata

    moon_data = planets["Moon"]
    sun_data = planets["Sun"]

    kundli = {
        "name": name.strip() if name else None,
        "gender": gender.strip() if gender else None,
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
        "outer_planets": outer_planets,
    }
    return enrich_kundli_report(kundli, utc_dt)
