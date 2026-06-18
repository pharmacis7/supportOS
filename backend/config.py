"""Central configuration + cost model.

Every tunable parameter lives here. Settings are loaded from a `.env` file
(via pydantic-settings) so the same code runs unchanged in dev and prod.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Credentials ────────────────────────────────────────────────────────
    gemini_api_key: str = ""

    # ── Model tiers (cheapest → most capable) ──────────────────────────────
    tier1_model: str = "gemini-2.5-flash-lite"
    tier2_model: str = "gemini-2.5-flash"
    tier3_model: str = "gemini-2.5-pro"
    embed_model: str = "all-MiniLM-L6-v2"

    # ── Thresholds & guards ─────────────────────────────────────────────────
    confidence_threshold: float = 0.72
    cache_sim_threshold: float = 0.92
    daily_spend_cap_usd: float = 25.0
    human_cost_per_ticket_usd: float = 7.50

    # ── Server ──────────────────────────────────────────────────────────────
    api_key: str = ""  # leave blank to disable /resolve auth
    allowed_origins: str = "http://localhost:3000"

    # ── Storage paths ─────────────────────────────────────────────────────────
    chroma_path: str = "./chroma"
    db_path: str = "events.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()


# Gemini list price per 1M tokens (input / output), USD.
PRICES = {
    "gemini-2.5-flash-lite": {"in": 0.10, "out": 0.40},
    "gemini-2.5-flash":      {"in": 0.30, "out": 2.50},
    "gemini-2.5-pro":        {"in": 1.25, "out": 10.00},
}

# Gemini context caching bills cached input tokens at ~25% of the normal rate.
CACHE_READ_MULT = 0.25


def cost_usd(model: str, in_tokens: int, out_tokens: int, cached_tokens: int = 0) -> float:
    """Compute the USD cost of a single Gemini call.

    `in_tokens` (prompt_token_count) already includes any cached tokens, so we
    bill the non-cached remainder at full price and the cached portion at the
    discounted rate.
    """
    p = PRICES.get(model, {"in": 0.30, "out": 2.50})
    fresh_in = max(in_tokens - cached_tokens, 0)
    return round(
        fresh_in / 1_000_000 * p["in"]
        + out_tokens / 1_000_000 * p["out"]
        + cached_tokens / 1_000_000 * p["in"] * CACHE_READ_MULT,
        6,
    )
