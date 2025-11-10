"""
Persona generator module for the AI Consumer Simulator app.

This module fetches live demographic statistics for India from the World Bank API,
mixes them with hardcoded psychographic and behavioral baselines, and produces
1,000 realistic synthetic consumer personas with light Hinglish backstories.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional

import requests
import pandas as pd

# Constants
PERSONA_COUNT = 1_000
WORLD_BANK_BASE_URL = "https://api.worldbank.org/v2/country/IND/indicator"
DATA_DIR = Path("data")
PERSONA_CACHE_PATH = DATA_DIR / "personas.json"


class WorldBankAPIError(RuntimeError):
    """Raised when the World Bank API cannot be reached or parsed."""


def _fetch_indicator(indicator: str, year: Optional[int] = None) -> float:
    """Fetch the most recent value for an indicator from the World Bank API."""
    params = {
        "format": "json",
        "per_page": 1,
    }
    if year:
        params["date"] = year

    url = f"{WORLD_BANK_BASE_URL}/{indicator}"
    response = requests.get(url, params=params, timeout=10)
    if response.status_code != 200:
        raise WorldBankAPIError(f"World Bank API error {response.status_code} for {indicator}")

    payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise WorldBankAPIError(f"World Bank API returned unexpected payload for {indicator}")

    value = payload[1][0].get("value")
    if value is None:
        raise WorldBankAPIError(f"World Bank API returned null value for {indicator}")
    return float(value)


def _fetch_demographic_snapshot() -> Dict[str, float]:
    """Fetch demographic metrics to guide persona distributions."""
    indicators = {
        "population_total": "SP.POP.TOTL",
        "urban_percentage": "SP.URB.TOTL.IN.ZS",
        "youth_percentage": "SP.POP.0014.TO.ZS",
        "working_age_percentage": "SP.POP.1564.TO.ZS",
        "senior_percentage": "SP.POP.65UP.TO.ZS",
    }

    snapshot = {}
    for key, indicator in indicators.items():
        try:
            snapshot[key] = _fetch_indicator(indicator)
        except WorldBankAPIError:
            # Provide reasonable defaults if the API fails to respond.
            fallback_values = {
                "population_total": 1.4e9,
                "urban_percentage": 36.0,
                "youth_percentage": 26.0,
                "working_age_percentage": 67.0,
                "senior_percentage": 7.0,
            }
            snapshot[key] = fallback_values[key]
    return snapshot


FIRST_NAMES_MALE = [
    "Aarav",
    "Vivaan",
    "Aditya",
    "Arjun",
    "Vihaan",
    "Rahul",
    "Karthik",
    "Rohit",
    "Pranav",
    "Siddharth",
]

FIRST_NAMES_FEMALE = [
    "Aadhya",
    "Ananya",
    "Diya",
    "Isha",
    "Kavya",
    "Meera",
    "Nisha",
    "Priya",
    "Saanvi",
    "Tara",
]

SURNAMES = [
    "Sharma",
    "Iyer",
    "Patel",
    "Singh",
    "Das",
    "Reddy",
    "Gupta",
    "Khan",
    "Mukherjee",
    "Chaudhary",
]

CITIES_URBAN = [
    "Mumbai",
    "Delhi",
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Kolkata",
    "Pune",
    "Ahmedabad",
    "Jaipur",
    "Lucknow",
]

CITIES_RURAL = [
    "Kangra",
    "Satara",
    "Alappuzha",
    "Hassan",
    "Guntur",
    "Sikar",
    "Nashik outskirts",
    "Dhanbad rural belt",
    "Madurai outskirts",
    "Tinsukia",
]

SHOPPING_FREQUENCY_WEIGHTS = {
    "Weekly": 0.45,
    "Fortnightly": 0.25,
    "Monthly": 0.25,
    "Quarterly": 0.05,
}

SHOPPING_CHANNEL_WEIGHTS = {
    "Flipkart": 0.32,
    "Amazon": 0.30,
    "Meesho": 0.14,
    "BigBasket": 0.10,
    "Nykaa": 0.08,
    "Blinkit": 0.06,
}

GOALS_POOL = [
    "save money",
    "try new brands",
    "support local sellers",
    "get faster delivery",
    "find value-for-money products",
    "stay updated with trends",
    "reduce plastic waste",
    "discover healthy options",
]

PAIN_POINTS_POOL = [
    "slow delivery",
    "fake reviews",
    "returns are complicated",
    "quality mismatch",
    "high delivery fees",
    "lack of vernacular support",
    "unresponsive customer care",
    "payment failures",
]

PSYCHOGRAPHIC_BASELINES = {
    "values": {
        "family": 3.8,
        "trust": 3.1,
    },
    "big_five": {
        "openness": 3.3,
        "conscientiousness": 3.5,
        "extraversion": 3.2,
        "agreeableness": 3.6,
        "neuroticism": 2.9,
    },
}


def _weighted_choice(weights: Dict[str, float]) -> str:
    options = list(weights.keys())
    probs = list(weights.values())
    total = sum(probs)
    normalized = [p / total for p in probs]
    return random.choices(options, weights=normalized, k=1)[0]


def _random_name() -> str:
    if random.random() < 0.48:
        first = random.choice(FIRST_NAMES_FEMALE)
        suffix = random.choice(["", " ji"])
    else:
        first = random.choice(FIRST_NAMES_MALE)
        suffix = ""
    last = random.choice(SURNAMES)
    return f"{first}{suffix} {last}".strip()


def _sample_age(age_buckets: Dict[str, float]) -> int:
    """Sample an age using the provided distributions."""
    bucket_choice = random.choices(
        population=list(age_buckets.keys()),
        weights=list(age_buckets.values()),
        k=1,
    )[0]

    if bucket_choice == "youth":
        return random.randint(15, 24)
    if bucket_choice == "senior":
        return random.randint(60, 75)
    # default to working-age bucket
    return random.randint(25, 55)


def _noise(base: float, sigma: float = 0.35) -> float:
    value = random.gauss(base, sigma)
    return round(min(max(value, 1.0), 5.0), 2)


def _build_backstory(name: str, city: str, channel: str, freq: str) -> str:
    return (
        f"{name.split()[0]} {city} mein rehta/rahti hai, {freq.lower()} basis pe {channel} se shopping karta/karati hai, "
        "reviews check karke phir decision leta hai aur budgeting pe dhyaan deta hai."
    )


@dataclass
class Persona:
    id: int
    name: str
    age: int
    gender: str
    city: str
    city_type: str
    income_level: str
    values: Dict[str, float]
    big_five: Dict[str, float]
    shopping: Dict[str, str]
    goals: List[str]
    pain_points: List[str]
    backstory: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _sample_income(city_type: str, age: int) -> str:
    bands = ["low", "lower-middle", "upper-middle", "high"]
    weights = {
        "urban": [0.15, 0.40, 0.35, 0.10],
        "rural": [0.35, 0.40, 0.22, 0.03],
    }
    # Slight age adjustment
    adjustment = 0
    if age < 25:
        adjustment = -1
    elif age > 45:
        adjustment = 1

    probs = weights[city_type][:]
    if adjustment != 0:
        idx = max(0, min(len(bands) - 1, 1 + adjustment))
        probs[idx] += 0.05
        probs = [max(p, 0.01) for p in probs]
    return random.choices(bands, weights=probs, k=1)[0]


def _prepare_persona(
    persona_id: int,
    city_type: str,
    city: str,
    age: int,
) -> Persona:
    name = _random_name()
    gender = "female" if name.split()[0] in FIRST_NAMES_FEMALE else "male"
    freq = _weighted_choice(SHOPPING_FREQUENCY_WEIGHTS)
    channel = _weighted_choice(SHOPPING_CHANNEL_WEIGHTS)
    values = {k: _noise(v) for k, v in PSYCHOGRAPHIC_BASELINES["values"].items()}
    big_five = {k: _noise(v) for k, v in PSYCHOGRAPHIC_BASELINES["big_five"].items()}
    goals = random.sample(GOALS_POOL, k=2)
    pain_points = random.sample(PAIN_POINTS_POOL, k=2)
    backstory = _build_backstory(name, city, channel, freq)

    return Persona(
        id=persona_id,
        name=name,
        age=age,
        gender=gender,
        city=city,
        city_type=city_type,
        income_level=_sample_income(city_type, age),
        values=values,
        big_five=big_five,
        shopping={"freq": freq, "channel": channel},
        goals=goals,
        pain_points=pain_points,
        backstory=backstory,
    )


def generate_personas(count: int = PERSONA_COUNT, use_cache: bool = True) -> List[Dict[str, object]]:
    """
    Generate persona dictionaries.

    Parameters
    ----------
    count:
        Number of personas to generate (default: 1,000).
    use_cache:
        If True, reuse the cached persona JSON if present to avoid repeated API calls.

    Returns
    -------
    list[dict]
        Persona dictionaries ready for downstream consumption.
    """
    if use_cache and PERSONA_CACHE_PATH.exists():
        with PERSONA_CACHE_PATH.open("r", encoding="utf-8") as handle:
            cached = json.load(handle)
            if len(cached) >= count:
                return cached[:count]

    demo = _fetch_demographic_snapshot()
    urban_share = demo["urban_percentage"] / 100.0
    age_buckets = {
        "youth": demo["youth_percentage"],
        "working": demo["working_age_percentage"],
        "senior": demo["senior_percentage"],
    }

    personas: List[Persona] = []
    for idx in range(1, count + 1):
        city_type = "urban" if random.random() < urban_share else "rural"
        city = random.choice(CITIES_URBAN if city_type == "urban" else CITIES_RURAL)
        age = _sample_age(age_buckets)
        persona = _prepare_persona(idx, city_type, city, age)
        personas.append(persona)

    persona_dicts = [p.to_dict() for p in personas]

    DATA_DIR.mkdir(exist_ok=True)
    with PERSONA_CACHE_PATH.open("w", encoding="utf-8") as handle:
        json.dump(persona_dicts, handle, ensure_ascii=False, indent=2)

    return persona_dicts


def persona_statistics(personas: List[Dict[str, object]]) -> Dict[str, float]:
    """Compute quick statistics for debugging or analytics."""
    frame = pd.DataFrame(personas)
    ages = frame["age"]
    income_counts = frame["income_level"].value_counts(normalize=True)
    return {
        "count": len(personas),
        "age_mean": round(float(ages.mean()), 2),
        "age_median": float(ages.median()),
        "income_low_pct": round(100 * float(income_counts.get("low", 0.0)), 1),
        "income_high_pct": round(100 * float(income_counts.get("high", 0.0)), 1),
    }


if __name__ == "__main__":
    personas = generate_personas()
    stats = persona_statistics(personas)
    print(json.dumps({"stats": stats, "sample": personas[:3]}, indent=2, ensure_ascii=False))


