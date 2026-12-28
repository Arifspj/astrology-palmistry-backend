"""Vedic Astrology extras: Panchang/Avkahada, Numerology, Doshas, Vimshottari Dasha, and Remedies."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import swisseph as swe


# ---------------------------------------------------------------------------
# Panchang / Avkahada tables
# ---------------------------------------------------------------------------

TITHIS: list[str] = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dwadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dwadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya",
]

YOGAS_27: list[str] = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
]

MOVABLE_KARANAS: list[str] = [
    "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti (Bhadra)",
]

# 1-indexed by Rashi (Aries=1 .. Pisces=12)
RASHI_VARNA: dict[int, str] = {
    4: "Brahmin", 8: "Brahmin", 12: "Brahmin",
    1: "Kshatriya", 5: "Kshatriya", 9: "Kshatriya",
    2: "Vaishya", 6: "Vaishya", 10: "Vaishya",
    3: "Shudra", 7: "Shudra", 11: "Shudra",
}
RASHI_TATVA: dict[int, str] = {
    1: "Fire", 5: "Fire", 9: "Fire",
    2: "Earth", 6: "Earth", 10: "Earth",
    3: "Air", 7: "Air", 11: "Air",
    4: "Water", 8: "Water", 12: "Water",
}
RASHI_VASHYA: dict[int, str] = {
    1: "Chatushpada", 2: "Chatushpada", 3: "Dwipada", 4: "Jalachara",
    5: "Vanchar", 6: "Dwipada", 7: "Dwipada", 8: "Keeta",
    9: "Dwipada", 10: "Chatushpada", 11: "Dwipada", 12: "Jalachara",
}

# 0-indexed by Nakshatra (Ashwini=0 .. Revati=26)
NAK_GAN: list[str] = [
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya", "Deva", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva",
]
NAK_NADI: list[str] = [
    "Adi", "Madhya", "Ant", "Ant", "Madhya", "Adi", "Adi", "Madhya", "Ant",
    "Ant", "Madhya", "Adi", "Adi", "Madhya", "Ant", "Ant", "Madhya", "Adi",
    "Adi", "Madhya", "Ant", "Ant", "Madhya", "Adi", "Adi", "Madhya", "Ant",
]
NAK_YONI: list[str] = [
    "Ashwa", "Gaja", "Mesha", "Sarpa", "Sarpa", "Shwan", "Marjar", "Mesha", "Marjar",
    "Mooshak", "Mooshak", "Go", "Mahish", "Vyaghra", "Mahish", "Vyaghra", "Mrig", "Mrig",
    "Shwan", "Vanar", "Nakul", "Vanar", "Simha", "Ashwa", "Simha", "Go", "Gaja",
]
NAK_YUNJA: list[str] = [
    "Purva", "Purva", "Purva", "Purva", "Purva", "Purva", "Purva", "Purva", "Purva",
    "Madhya", "Madhya", "Madhya", "Madhya", "Madhya", "Madhya", "Madhya", "Madhya", "Madhya",
    "Antya", "Antya", "Antya", "Antya", "Antya", "Antya", "Antya", "Antya", "Antya",
]
# 4 Padas per Nakshatra (traditional Namakshara syllables)
NAK_SYLLABLES: list[list[str]] = [
    ["Chu", "Che", "Cho", "La"], ["Li", "Lu", "Le", "Lo"], ["A", "E", "U", "Ea"], ["O", "Va", "Vi", "Vu"],
    ["Ve", "Vo", "Ka", "Ki"], ["Ku", "Gha", "Ng", "Chha"], ["Ke", "Ko", "Ha", "Hi"], ["Hu", "He", "Ho", "Da"],
    ["Di", "Du", "De", "Do"], ["Ma", "Mee", "Mu", "Me"], ["Mo", "Ta", "Ti", "Tu"], ["Te", "To", "Pa", "Pi"],
    ["Pu", "Sha", "Na", "Tha"], ["Pe", "Po", "Ra", "Ri"], ["Ru", "Re", "Ro", "Ta"], ["Ti", "Tu", "Te", "To"],
    ["Na", "Ni", "Nu", "Ne"], ["No", "Ya", "Yi", "Yu"], ["Ye", "Yo", "Bha", "Bhi"], ["Bhu", "Dha", "Pha", "Dha"],
    ["Bhe", "Bho", "Ja", "Ji"], ["Khi", "Khu", "Khe", "Kho"], ["Ga", "Gi", "Gu", "Ge"], ["Go", "Sa", "Si", "Su"],
    ["Se", "So", "Da", "Di"], ["Du", "Tha", "Jha", "Da"], ["De", "Do", "Cha", "Chi"],
]

# ---------------------------------------------------------------------------
# Vimshottari Dasha tables (120-year cycle)
# ---------------------------------------------------------------------------

DASHA_ORDER: list[tuple[str, str, float]] = [
    ("Ketu", "KE", 7.0),
    ("Venus", "VE", 20.0),
    ("Sun", "SU", 6.0),
    ("Moon", "MO", 10.0),
    ("Mars", "MA", 7.0),
    ("Rahu", "RA", 18.0),
    ("Jupiter", "JU", 16.0),
    ("Saturn", "SA", 19.0),
    ("Mercury", "ME", 17.0),
]
DASHA_BY_LORD: dict[str, tuple[str, float]] = {name: (abbr, yrs) for name, abbr, yrs in DASHA_ORDER}
DAYS_PER_YEAR = 365.2425

# ---------------------------------------------------------------------------
# Numerology (Chaldean / Pythagorean-style radical/destiny map)
# ---------------------------------------------------------------------------

PLANET_NUMBER_INFO: dict[int, dict[str, Any]] = {
    1: {"ruler": "Sun", "color": "Gold, Orange", "day": "Sunday", "god": "Surya / Vishnu", "stone": "Ruby", "substone": "Red Garnet, Sunstone", "metal": "Gold / Copper", "mantra": "|| Om Hram Hrim Hraum Sah Suryaya Namah ||", "friendly": "1, 2, 3, 9", "neutral": "5", "evil": "6, 8"},
    2: {"ruler": "Moon", "color": "White, Silver", "day": "Monday", "god": "Shiva", "stone": "Pearl", "substone": "Moonstone, White Agate", "metal": "Silver", "mantra": "|| Om Som Somaya Namah ||", "friendly": "1, 2, 3, 7", "neutral": "5, 6", "evil": "4, 8, 9"},
    3: {"ruler": "Jupiter", "color": "Yellow", "day": "Tuesday, Thursday, Friday", "god": "Vishnu", "stone": "Yellow Sapphire", "substone": "Topaz, Yellow Tourmaline", "metal": "Gold", "mantra": "|| Om Hring Gurave Namah ||", "friendly": "7, 5, 6, 9", "neutral": "1, 2", "evil": "4, 8"},
    4: {"ruler": "Rahu", "color": "Blue, Grey", "day": "Saturday", "god": "Ganesha / Durga", "stone": "Hessonite (Gomed)", "substone": "Spessartite, Agate", "metal": "Silver / Panchdhatu", "mantra": "|| Om Bhram Bhrim Bhraum Sah Rahave Namah ||", "friendly": "5, 6, 7, 8", "neutral": "1, 3", "evil": "2, 9"},
    5: {"ruler": "Mercury", "color": "Green", "day": "Wednesday", "god": "Ganesha / Vishnu", "stone": "Emerald", "substone": "Peridot, Green Onyx", "metal": "Gold / Bronze", "mantra": "|| Om Bum Budhaya Namah ||", "friendly": "1, 4, 6", "neutral": "2, 3, 7, 8, 9", "evil": "-"},
    6: {"ruler": "Venus", "color": "White, Cream", "day": "Friday", "god": "Lakshmi", "stone": "Diamond", "substone": "White Sapphire, Opal", "metal": "Silver / Platinum", "mantra": "|| Om Shum Shukraya Namah ||", "friendly": "4, 5, 6, 8", "neutral": "3, 7, 9", "evil": "1, 2"},
    7: {"ruler": "Ketu", "color": "Smoky White, Light Green", "day": "Tuesday, Thursday", "god": "Ganesha", "stone": "Cat's Eye (Lehsuniya)", "substone": "Tiger's Eye, Moonstone", "metal": "Silver", "mantra": "|| Om Sram Srim Sraum Sah Ketave Namah ||", "friendly": "2, 3, 4, 6", "neutral": "1, 5", "evil": "8, 9"},
    8: {"ruler": "Saturn", "color": "Dark Blue, Black", "day": "Saturday", "god": "Shani / Hanuman", "stone": "Blue Sapphire", "substone": "Amethyst, Lapis Lazuli", "metal": "Iron / Silver", "mantra": "|| Om Sham Shanishcharaya Namah ||", "friendly": "4, 5, 6, 7", "neutral": "3", "evil": "1, 2, 9"},
    9: {"ruler": "Mars", "color": "Red, Coral", "day": "Tuesday", "god": "Hanuman", "stone": "Red Coral", "substone": "Carnelian, Red Jasper", "metal": "Copper / Gold", "mantra": "|| Om Kram Krim Kraum Sah Bhaumaya Namah ||", "friendly": "1, 2, 3", "neutral": "6, 7, 8", "evil": "4, 5"},
}

CHALDEAN_MAP: dict[str, int] = {
    "A": 1, "I": 1, "J": 1, "Q": 1, "Y": 1,
    "B": 2, "K": 2, "R": 2,
    "C": 3, "G": 3, "L": 3, "S": 3,
    "D": 4, "M": 4, "T": 4,
    "E": 5, "H": 5, "N": 5, "X": 5,
    "U": 6, "V": 6, "W": 6,
    "O": 7, "Z": 7,
    "F": 8, "P": 8,
}

# 12 Kaal Sarp types keyed by Rahu's house number (1..12)
KAAL_SARP_TYPES: dict[int, str] = {
    1: "Anant", 2: "Kulik", 3: "Vasuki", 4: "Shankhpal", 5: "Padma", 6: "Mahapadma",
    7: "Takshak", 8: "Karkotak", 9: "Shankhchur", 10: "Ghatak", 11: "Vishdhar", 12: "Sheshnag",
}

PLANET_GEMSTONES: dict[str, dict[str, str]] = {
    "Sun": {"gem": "Ruby (Manik)", "substone": "Red Garnet", "metal": "Gold / Copper", "finger": "Ring finger", "day": "Sunday", "rudraksha": "1 Mukhi / 12 Mukhi"},
    "Moon": {"gem": "Pearl (Moti)", "substone": "Moonstone", "metal": "Silver", "finger": "Little finger", "day": "Monday", "rudraksha": "2 Mukhi"},
    "Mars": {"gem": "Red Coral (Moonga)", "substone": "Carnelian", "metal": "Copper / Gold", "finger": "Ring finger", "day": "Tuesday", "rudraksha": "3 Mukhi"},
    "Mercury": {"gem": "Emerald (Panna)", "substone": "Peridot", "metal": "Gold", "finger": "Little finger", "day": "Wednesday", "rudraksha": "4 Mukhi"},
    "Jupiter": {"gem": "Yellow Sapphire (Pukhraj)", "substone": "Citrine / Topaz", "metal": "Gold", "finger": "Index finger", "day": "Thursday", "rudraksha": "5 Mukhi"},
    "Venus": {"gem": "Diamond / White Sapphire", "substone": "Opal / Zircon", "metal": "Silver / Platinum", "finger": "Middle / Ring finger", "day": "Friday", "rudraksha": "6 Mukhi"},
    "Saturn": {"gem": "Blue Sapphire (Neelam)", "substone": "Amethyst", "metal": "Silver / Panchdhatu", "finger": "Middle finger", "day": "Saturday", "rudraksha": "7 Mukhi"},
}


def _reduce_digit(n: int) -> int:
    n = abs(int(n))
    while n > 9:
        n = sum(int(ch) for ch in str(n))
    return n or 9


def compute_panchang_avkahada(ascendant: dict[str, Any], planets: dict[str, Any]) -> dict[str, Any]:
    """Compute classical Panchang & Avkahada chakra attributes from sidereal positions."""
    sun_lon = float(planets["Sun"]["longitude"]) % 360.0
    moon_lon = float(planets["Moon"]["longitude"]) % 360.0
    moon_rashi_idx = int(planets["Moon"]["rashi_index"])  # 1..12
    moon_house = int(planets["Moon"]["house"])

    # Tithi: each 12° of Moon - Sun elongation
    diff = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff // 12.0) % 30
    tithi_name = TITHIS[tithi_idx]

    # Yog: each 13°20' of (Sun + Moon)
    yog_sum = (sun_lon + moon_lon) % 360.0
    yog_idx = int(yog_sum // (360.0 / 27.0)) % 27
    yog_name = YOGAS_27[yog_idx]

    # Karan: half-tithi (6° each)
    half_tithi_num = int(diff // 6.0) + 1  # 1..60
    if half_tithi_num == 1:
        karan_name = "Kimstughna"
    elif half_tithi_num == 58:
        karan_name = "Shakuni"
    elif half_tithi_num == 59:
        karan_name = "Chatushpada"
    elif half_tithi_num == 60:
        karan_name = "Naga"
    else:
        karan_name = MOVABLE_KARANAS[(half_tithi_num - 2) % 7]

    # Paya based on Moon's house from Lagna
    if moon_house in {1, 6, 11}:
        paya = "Gold"
    elif moon_house in {2, 5, 9}:
        paya = "Silver"
    elif moon_house in {3, 7, 10}:
        paya = "Copper"
    else:
        paya = "Iron"
    # Traditional alternate check using Nakshatra-based Silver/Gold for Moon in 3rd from Lagna
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon // nak_span) % 27
    pada = int((moon_lon - nak_idx * nak_span) // (nak_span / 4.0)) + 1

    # Re-align Paya with standard North Indian house chart (2,5,9=Silver; 1,6,11=Gold; 3,7,10=Copper; 4,8,12=Iron)
    # Note: some traditions map Leo/Cancer/Pisces or 2,5,9 to Silver. Keep clean standard value.
    _ = ascendant  # kept for signature clarity

    return {
        "nakshatra": planets["Moon"]["nakshatra"],
        "nakshatra_lord": planets["Moon"]["nakshatra_lord"],
        "charan": pada,
        "sign": planets["Moon"]["rashi"],
        "sign_lord": planets["Moon"]["rashi_lord"],
        "ascendant": ascendant["rashi"],
        "tithi": tithi_name,
        "yog": yog_name,
        "karan": karan_name,
        "tatva": RASHI_TATVA[moon_rashi_idx],
        "paya": paya,
        "varna": RASHI_VARNA[moon_rashi_idx],
        "yoni": NAK_YONI[nak_idx],
        "yunja": NAK_YUNJA[nak_idx],
        "gan": NAK_GAN[nak_idx],
        "nadi": NAK_NADI[nak_idx],
        "vashya": RASHI_VASHYA[moon_rashi_idx],
        "name_alphabet": NAK_SYLLABLES[nak_idx][pada - 1],
    }


def compute_numerology(name: str, dob_iso: str) -> dict[str, Any]:
    """Compute Radical (Moolank), Destiny (Bhagyank), Name Number, and favourable guidance."""
    try:
        dt = datetime.strptime(dob_iso, "%Y-%m-%d")
        radical = _reduce_digit(dt.day)
        destiny = _reduce_digit(sum(int(ch) for ch in dt.strftime("%Y%m%d")))
    except ValueError:
        radical = 1
        destiny = 1

    name_sum = sum(CHALDEAN_MAP.get(ch, 0) for ch in (name or "").upper())
    name_number = _reduce_digit(name_sum) if name_sum > 0 else radical

    info = PLANET_NUMBER_INFO[radical]
    return {
        "radical_number": radical,
        "radical_ruler": info["ruler"],
        "destiny_number": destiny,
        "name_number": name_number,
        "friendly_number": info["friendly"],
        "neutral_number": info["neutral"],
        "evil_number": info["evil"],
        "lucky_day": info["day"],
        "lucky_color": info["color"],
        "lucky_god": info["god"],
        "lucky_stone": info["stone"],
        "lucky_substone": info["substone"],
        "lucky_metal": info["metal"],
        "lucky_mantra": info["mantra"],
    }


def compute_vimshottari_dasha(moon_lon: float, birth_utc: datetime) -> dict[str, Any]:
    """Compute Vimshottari Mahadasha timeline and current active dasha hierarchy."""
    nak_span = 360.0 / 27.0
    nak_idx = int((moon_lon % 360.0) // nak_span) % 27
    nak_progress = ((moon_lon % 360.0) - nak_idx * nak_span) / nak_span  # 0..1
    balance_fraction = 1.0 - nak_progress

    start_idx = nak_idx % 9
    now = datetime.now(timezone.utc)

    def fmt(dt_obj: datetime) -> str:
        return dt_obj.strftime("%d-%m-%Y %H:%M")

    # Build Mahadasha timeline starting from birth
    mahadashas: list[dict[str, Any]] = []
    cursor = birth_utc
    for offset in range(9):
        lord, abbr, full_years = DASHA_ORDER[(start_idx + offset) % 9]
        duration_years = full_years * balance_fraction if offset == 0 else full_years
        end_dt = cursor + timedelta(days=duration_years * DAYS_PER_YEAR)

        # Compute Antardashas within this Mahadasha (proportional when offset==0)
        antar_list: list[dict[str, Any]] = []
        sub_cursor = cursor if offset > 0 else end_dt - timedelta(days=full_years * DAYS_PER_YEAR)
        md_idx = (start_idx + offset) % 9
        for a_off in range(9):
            a_lord, a_abbr, a_years = DASHA_ORDER[(md_idx + a_off) % 9]
            a_span_days = (full_years * a_years / 120.0) * DAYS_PER_YEAR
            a_end = sub_cursor + timedelta(days=a_span_days)
            if a_end > birth_utc:
                shown_start = max(sub_cursor, birth_utc)
                antar_list.append(
                    {
                        "planet": a_lord,
                        "abbr": a_abbr,
                        "start": fmt(shown_start),
                        "end": fmt(a_end),
                        "start_iso": shown_start.isoformat(),
                        "end_iso": a_end.isoformat(),
                        "is_current": shown_start <= now < a_end,
                    }
                )
            sub_cursor = a_end

        mahadashas.append(
            {
                "planet": lord,
                "abbr": abbr,
                "years": round(duration_years, 2),
                "start": fmt(cursor),
                "end": fmt(end_dt),
                "start_iso": cursor.isoformat(),
                "end_iso": end_dt.isoformat(),
                "is_current": cursor <= now < end_dt,
                "antardashas": antar_list,
            }
        )
        cursor = end_dt

    # Locate current MD -> AD -> PD hierarchy
    current_md = next((m for m in mahadashas if m["is_current"]), mahadashas[0])
    current_ad = next((a for a in current_md["antardashas"] if a["is_current"]), current_md["antardashas"][0])

    # Compute current Pratyantardasha inside current AD
    ad_start = datetime.fromisoformat(current_ad["start_iso"])
    ad_end = datetime.fromisoformat(current_ad["end_iso"])
    ad_span_days = (ad_end - ad_start).total_seconds() / 86400.0
    ad_lord_idx = next(i for i, (n, _, _) in enumerate(DASHA_ORDER) if n == current_ad["planet"])
    pd_cursor = ad_start
    current_pd = {
        "planet": current_ad["planet"],
        "start": fmt(ad_start),
        "end": fmt(ad_end),
    }
    for p_off in range(9):
        p_lord, _, p_years = DASHA_ORDER[(ad_lord_idx + p_off) % 9]
        p_end = pd_cursor + timedelta(days=ad_span_days * (p_years / 120.0))
        if pd_cursor <= now < p_end:
            current_pd = {"planet": p_lord, "start": fmt(pd_cursor), "end": fmt(p_end)}
            break
        pd_cursor = p_end

    return {
        "system": "Vimshottari",
        "current": {
            "mahadasha": {"planet": current_md["planet"], "start": current_md["start"], "end": current_md["end"]},
            "antardasha": {"planet": current_ad["planet"], "start": current_ad["start"], "end": current_ad["end"]},
            "pratyantardasha": current_pd,
        },
        "mahadashas": mahadashas,
    }


def compute_doshas(ascendant: dict[str, Any], planets: dict[str, Any]) -> dict[str, Any]:
    """Compute Manglik, Kaal Sarp, Sadhesati, and Pitra Dosha checks with clear rules."""
    lagna_idx = int(ascendant["rashi_index"])
    moon_idx = int(planets["Moon"]["rashi_index"])
    mars_house = int(planets["Mars"]["house"])
    mars_rashi = planets["Mars"]["rashi"]
    mars_rashi_idx = int(planets["Mars"]["rashi_index"])
    mars_house_from_moon = ((mars_rashi_idx - moon_idx) % 12) + 1

    # 1. Manglik Dosha
    manglik_houses = {1, 2, 4, 7, 8, 12}
    from_lagna = mars_house in manglik_houses
    from_moon = mars_house_from_moon in manglik_houses
    cancellations: list[str] = []
    if mars_rashi in {"Aries", "Scorpio", "Capricorn"}:
        cancellations.append(f"Mars is strong in {mars_rashi} (own/exalted sign).")
    if mars_rashi == "Leo":
        cancellations.append(f"Mars is in Leo in House {mars_house}, which reduces intensity.")
    if planets["Jupiter"]["house"] == mars_house:
        cancellations.append("Jupiter joins Mars, softening harsh effects.")
    if planets["Ketu"]["house"] == mars_house:
        cancellations.append(f"Mars joins Ketu in {planets['Mars']['nakshatra']} Nakshatra (mild cancellation).")

    if not from_lagna and not from_moon:
        manglik_status = "Not Present"
        manglik_level = "none"
        manglik_summary = "Your chart does not show Manglik Dosha from Lagna or Moon."
    elif cancellations:
        manglik_status = "Mild / Cancelled"
        manglik_level = "mild"
        manglik_summary = "Mild Manglik influence exists, largely softened by planetary cancellations."
    else:
        manglik_status = "Present"
        manglik_level = "present"
        manglik_summary = f"Mars occupies House {mars_house} from Lagna (House {mars_house_from_moon} from Moon). Practical compatibility & calm communication help."

    # 2. Kaal Sarp Dosha (7 classical planets between Rahu and Ketu axis)
    rahu_lon = float(planets["Rahu"]["longitude"]) % 360.0
    ketu_lon = float(planets["Ketu"]["longitude"]) % 360.0
    classical = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    arc_forward = []  # between Rahu -> Ketu
    arc_backward = []  # between Ketu -> Rahu
    for pname in classical:
        p_lon = float(planets[pname]["longitude"]) % 360.0
        dist_from_rahu = (p_lon - rahu_lon) % 360.0
        if 0.0 < dist_from_rahu < 180.0:
            arc_forward.append(pname)
        else:
            arc_backward.append(pname)

    rahu_house = int(planets["Rahu"]["house"])
    ks_name = KAAL_SARP_TYPES.get(rahu_house, "Anant")
    if len(arc_forward) == 7 or len(arc_backward) == 7:
        ks_status = "Present"
        ks_level = "present"
        ks_summary = f"Full {ks_name} Kaal Sarp Yoga is formed (all 7 planets lie on one side of the Rahu–Ketu axis)."
    elif len(arc_forward) == 6 or len(arc_backward) == 6:
        outlier = arc_backward[0] if len(arc_forward) == 6 else arc_forward[0]
        ks_status = "Partial"
        ks_level = "mild"
        ks_summary = (
            f"Partial {ks_name} Kaal Sarp effect: 6 of 7 planets sit on one side of Rahu–Ketu "
            f"(only {outlier} sits outside, softening its impact)."
        )
    else:
        ks_status = "Not Present"
        ks_level = "none"
        ks_summary = "No Kaal Sarp Dosha — planets are well distributed on both sides of the Rahu–Ketu axis."

    # 3. Current Sadhesati Dosha (live Saturn transit vs natal Moon sign)
    now_utc = datetime.now(timezone.utc)
    now_jd = swe.julday(now_utc.year, now_utc.month, now_utc.day, now_utc.hour + now_utc.minute / 60.0)
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    sat_xx, _ = swe.calc_ut(now_jd, swe.SATURN, swe.FLG_SIDEREAL)
    transit_sat_rashi_idx = int((float(sat_xx[0]) % 360.0) // 30) + 1
    diff_sat = ((transit_sat_rashi_idx - moon_idx) % 12) + 1  # 12=rising, 1=peak, 2=setting
    if diff_sat == 12:
        ss_status, ss_level, ss_summary = "Active (Rising Phase)", "mild", "Transit Saturn is in the 12th sign from your Moon — focus on patience and savings."
    elif diff_sat == 1:
        ss_status, ss_level, ss_summary = "Active (Peak Phase)", "present", "Transit Saturn is over your Moon sign — stay disciplined, grounded, and calm."
    elif diff_sat == 2:
        ss_status, ss_level, ss_summary = "Active (Setting Phase)", "mild", "Transit Saturn is in the 2nd sign from Moon — wrapping up karmic lessons."
    else:
        ss_status, ss_level, ss_summary = "Not Present", "none", "You are currently NOT undergoing Sadhesati."

    # 4. Pitra Dosha (Sun/Moon conjunct Rahu/Ketu or 9th house Sun-Saturn affliction)
    sun_house = int(planets["Sun"]["house"])
    pitra_reasons: list[str] = []
    if sun_house in {planets["Rahu"]["house"], planets["Ketu"]["house"]}:
        pitra_reasons.append(f"Sun sits with Rahu/Ketu in House {sun_house}.")
    if moon_idx == planets["Rahu"]["rashi_index"] or moon_idx == planets["Ketu"]["rashi_index"]:
        pitra_reasons.append("Moon sits with Rahu/Ketu.")
    if pitra_reasons:
        pitra_status, pitra_level = "Mild / Present", "mild"
        pitra_summary = " ".join(pitra_reasons) + " Honour elders and practice simple gratitude/charity."
    else:
        pitra_status, pitra_level = "Not Present", "none"
        pitra_summary = "Your horoscope is free from major Pitra Dosha."

    return {
        "manglik": {
            "title": "Manglik Dosha",
            "status": manglik_status,
            "level": manglik_level,
            "summary": manglik_summary,
            "cancellations": cancellations,
            "mars_house_lagna": mars_house,
            "mars_house_moon": mars_house_from_moon,
        },
        "kalsarpa": {
            "title": "Kaal Sarp Dosha",
            "status": ks_status,
            "level": ks_level,
            "type": ks_name,
            "summary": ks_summary,
            "note": "Remember: Vedic yogas point to focus areas, not fixed bad luck — steady effort always outweighs hurdles.",
        },
        "sadhesati": {
            "title": "Sadhesati Dosha",
            "status": ss_status,
            "level": ss_level,
            "transit_saturn_rashi_index": transit_sat_rashi_idx,
            "summary": ss_summary,
        },
        "pitra": {
            "title": "Pitra Dosha",
            "status": pitra_status,
            "level": pitra_level,
            "summary": pitra_summary,
        },
    }


def compute_remedies(ascendant: dict[str, Any], planets: dict[str, Any], doshas: dict[str, Any]) -> dict[str, Any]:
    """Generate structured, practical Gemstone, Rudraksha, and Shani/general remedies."""
    lagna_lord = ascendant["rashi_lord"]
    lagna_idx = int(ascendant["rashi_index"])
    lord_by_rashi = {
        1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
        7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
    }
    fifth_lord = lord_by_rashi[((lagna_idx - 1 + 4) % 12) + 1]
    ninth_lord = lord_by_rashi[((lagna_idx - 1 + 8) % 12) + 1]

    friendly_lords = []
    for role, lord in [("Life Stone (Lagna Lord)", lagna_lord), ("Benefic Stone (5th Lord)", fifth_lord), ("Lucky Stone (9th Lord)", ninth_lord)]:
        if lord in PLANET_GEMSTONES and all(g["planet"] != lord for g in friendly_lords):
            g = PLANET_GEMSTONES[lord]
            friendly_lords.append({"role": role, "planet": lord, **g})

    sadhesati_tips = [
        "Respect elders, parents, and people who work under or alongside you.",
        "Chant or read Hanuman Chalisa on Saturdays for mental calm and focus.",
        "Donate simple essentials (dal, oil, black sesame, or clothes) as per comfort.",
        "Keep a consistent routine — Saturn rewards patience and discipline.",
    ]

    rudraksha_list = [
        {"mukhi": "5 Mukhi", "purpose": "Overall calm, clarity, and daily mental balance (safe for everyone)."},
    ]
    if lagna_lord in PLANET_GEMSTONES:
        rudraksha_list.append({
            "mukhi": PLANET_GEMSTONES[lagna_lord]["rudraksha"],
            "purpose": f"Strengthens Lagna Lord ({lagna_lord}) for energy and self-belief.",
        })
    if doshas["sadhesati"]["level"] != "none":
        rudraksha_list.append({
            "mukhi": "7 Mukhi",
            "purpose": "Traditionally recommended during Sadhesati for stability and patience.",
        })

    return {
        "gemstones": friendly_lords,
        "rudraksha": rudraksha_list,
        "sadhesati": {
            "is_active": doshas["sadhesati"]["level"] != "none",
            "summary": doshas["sadhesati"]["summary"],
            "tips": sadhesati_tips,
        },
        "general_note": "Always consult a trusted astrologer before wearing strong gemstones like Blue Sapphire or Diamond.",
    }


def enrich_kundli_report(kundli_data: dict[str, Any], birth_utc: datetime) -> dict[str, Any]:
    """Attach Panchang, Numerology, Doshas, Vimshottari Dasha, and Remedies to Kundli dict."""
    asc = kundli_data["ascendant"]
    planets = kundli_data["planets"]
    moon_lon = float(planets["Moon"]["longitude"])
    name = kundli_data.get("name") or ""
    dob = kundli_data["birth_details"]["dob"]

    doshas = compute_doshas(asc, planets)
    kundli_data["panchang"] = compute_panchang_avkahada(asc, planets)
    kundli_data["numerology"] = compute_numerology(name, dob)
    kundli_data["doshas"] = doshas
    kundli_data["dasha"] = compute_vimshottari_dasha(moon_lon, birth_utc)
    kundli_data["remedies"] = compute_remedies(asc, planets, doshas)
    return kundli_data
