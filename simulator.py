"""
Simulation backend for the AI Consumer Simulator app.

Given a prompt and a library of personas, this module synthesizes
collective sentiment percentages and representative consumer quotes.
"""

from __future__ import annotations

import math
import os
import random
from typing import Dict, List, Optional, Sequence, Tuple

from openai import OpenAI, APIError  # type: ignore

SENTIMENT_BUCKETS = ("positive", "neutral", "negative")


def _get_openai_client() -> Optional[OpenAI]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def _score_persona(persona: Dict[str, object], prompt: str) -> float:
    """Derive a sentiment score in [-1, 1] based on persona traits and prompt cues."""
    score = 0.0

    values = persona.get("values", {})
    big_five = persona.get("big_five", {})
    goals = persona.get("goals", [])
    pain_points = persona.get("pain_points", [])

    # Value-driven modifiers
    if isinstance(values, dict):
        score += 0.08 * (float(values.get("trust", 3.0)) - 3.0)
        score += 0.06 * (float(values.get("family", 3.5)) - 3.5)

    if isinstance(big_five, dict):
        score += 0.07 * (float(big_five.get("openness", 3.0)) - 3.0)
        score += 0.05 * (float(big_five.get("conscientiousness", 3.0)) - 3.0)
        score -= 0.06 * (float(big_five.get("neuroticism", 3.0)) - 3.0)

    prompt_lower = prompt.lower()

    boosters = {
        "discount": 0.25,
        "offer": 0.20,
        "sustain": 0.15,
        "eco": 0.12,
        "fast": 0.10,
        "vernacular": 0.08,
        "cashback": 0.22,
        "installment": 0.18,
    }

    blockers = {
        "price hike": -0.35,
        "subscription": -0.18,
        "ads": -0.22,
        "tracking": -0.25,
        "data": -0.18,
        "delay": -0.20,
        "out of stock": -0.28,
    }

    for keyword, boost in boosters.items():
        if keyword in prompt_lower:
            score += boost

    for keyword, drag in blockers.items():
        if keyword in prompt_lower:
            score += drag

    if goals and any(word in prompt_lower for word in ("save", "budget", "value")):
        score += 0.1

    if pain_points and any(point in prompt_lower for point in ("delay", "fake", "return")):
        score -= 0.12

    score += random.gauss(0, 0.18)
    return max(-1.0, min(1.0, score))


def _bucket_score(score: float) -> str:
    if score > 0.15:
        return "positive"
    if score < -0.15:
        return "negative"
    return "neutral"


def _aggregate_sentiment(scores: Sequence[float]) -> Dict[str, float]:
    bucket_counts = {bucket: 0 for bucket in SENTIMENT_BUCKETS}
    for score in scores:
        bucket_counts[_bucket_score(score)] += 1

    total = len(scores)
    return {bucket: round(100 * count / total, 1) for bucket, count in bucket_counts.items()}


def _select_representative_personas(personas: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Pick personas across sentiment buckets and demographics for quotes."""
    sampled = random.sample(personas, k=min(9, len(personas)))
    sampled.sort(key=lambda p: (p.get("city_type"), p.get("age")))
    return sampled[:3]


def _format_persona_context(persona: Dict[str, object]) -> str:
    return (
        f"Name: {persona.get('name')}\n"
        f"Age: {persona.get('age')}, City: {persona.get('city')} ({persona.get('city_type')})\n"
        f"Shopping: {persona.get('shopping', {}).get('freq')} via {persona.get('shopping', {}).get('channel')}\n"
        f"Goals: {', '.join(persona.get('goals', []))}\n"
        f"Pain Points: {', '.join(persona.get('pain_points', []))}\n"
        f"Backstory: {persona.get('backstory')}"
    )


def _generate_quotes(
    client: Optional[OpenAI],
    prompt: str,
    personas: Sequence[Dict[str, object]],
) -> List[str]:
    """Generate up to three persona quote strings."""
    if not client:
        # Fallback deterministic quotes if OpenAI key missing.
        quotes = []
        for persona in personas:
            name = persona.get("name", "Consumer")
            channel = persona.get("shopping", {}).get("channel", "their go-to app")
            quotes.append(
                f"{name}: \"Sounds interesting, but mujhe delivery aur {channel} rewards ka clarity chahiye.\""
            )
        return quotes[:3]

    persona_context = "\n\n".join(_format_persona_context(p) for p in personas)
    try:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are simulating authentic Indian consumer voice lines in Hinglish. "
                        "Respond with concise, quote-style feedback grounded in provided persona details."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Prompt for testing: {prompt}\n\n"
                        "Persona snapshots:\n"
                        f"{persona_context}\n\n"
                        "Craft 3 distinct Hinglish quotes (max 25 words each) labelled with the persona's name."
                    ),
                },
            ],
        )
        text = response.output_text  # type: ignore[attr-defined]
    except APIError:
        return [
            "Simulated Consumer: \"Prompt ko samajh raha hoon, but mujhe thoda aur detail chahiye before final decision.\""
        ]

    quotes = [line.strip() for line in text.splitlines() if line.strip()]
    formatted: List[str] = []
    for quote in quotes:
        if ":" not in quote:
            formatted.append(f"Consumer: {quote}")
        else:
            formatted.append(quote)
        if len(formatted) == 3:
            break

    return formatted or [
        "Consumer: \"The concept is thik lag raha hai, par delivery aur support clear hona zaroori hai.\""
    ]


def simulate_collective_response(
    prompt: str,
    personas: Sequence[Dict[str, object]],
    client: Optional[OpenAI] = None,
) -> Dict[str, object]:
    """
    Run the simulation pipeline for a user prompt.

    Returns a dictionary with sentiment distribution, intensity score, and quotes.
    """
    if not prompt.strip():
        raise ValueError("Prompt is empty.")

    client = client or _get_openai_client()
    analysis_subset = random.sample(personas, k=min(120, len(personas)))
    scores = [_score_persona(p, prompt) for p in analysis_subset]
    distribution = _aggregate_sentiment(scores)
    intensity = round(sum(abs(score) for score in scores) / len(scores), 2)

    quotes = _generate_quotes(client, prompt, _select_representative_personas(analysis_subset))

    insight_summary = None
    if client:
        try:
            summary_response = client.responses.create(
                model="gpt-4o-mini",
                input=[
                    {
                        "role": "system",
                        "content": "Summarize survey insight in under 60 words with crisp Hinglish tone.",
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Prompt: {prompt}\nDistribution: {distribution}\nIntensity: {intensity}\n"
                            f"Quotes: {quotes}\nProvide one paragraph insight."
                        ),
                    },
                ],
            )
            insight_summary = summary_response.output_text  # type: ignore[attr-defined]
        except APIError:
            insight_summary = None

    if insight_summary is None:
        dominant_bucket = max(distribution.items(), key=lambda item: item[1])[0]
        tone = {
            "positive": "Majority ko idea pasand aa raha hai, par details clarify karo.",
            "neutral": "Log sun rahe hain but abhi wait-and-watch mode mein hain.",
            "negative": "Zyada log hesitant hain, trust build aur pricing clarity pe kaam karo.",
        }[dominant_bucket]
        insight_summary = tone

    return {
        "distribution": distribution,
        "intensity": intensity,
        "quotes": quotes,
        "insight": insight_summary,
    }


