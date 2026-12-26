#!/usr/bin/env python3
"""Platform price, yearly Business amount, and Enterprise usage caps."""

import os
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("FLASK_ENV", "test")

from core.fikiri_stripe_manager import FikiriStripeManager, SubscriptionTier
from core.tier_usage_caps import TIER_USAGE_LIMITS, check_tier_usage_cap


def test_monthly_list_prices_stay_published():
    manager = FikiriStripeManager()
    tiers = manager.get_pricing_tiers()
    assert tiers["starter"]["monthly_price"] == 49.00
    assert tiers["growth"]["monthly_price"] == 99.00
    assert tiers["business"]["monthly_price"] == 199.00
    assert tiers["enterprise"]["monthly_price"] == 499.00


def test_business_yearly_matches_live_stripe_amount():
    manager = FikiriStripeManager()
    assert manager.products[SubscriptionTier.BUSINESS]["pricing"]["annual"] == 199000
    assert manager.get_pricing_tiers()["business"]["annual_price"] == 1990.00
    assert manager.products[SubscriptionTier.BUSINESS]["limits"]["user_limit"] == 3
    assert manager.products[SubscriptionTier.ENTERPRISE]["limits"]["user_limit"] == 3


def test_enterprise_caps_are_finite():
    manager = FikiriStripeManager()
    limits = manager.products[SubscriptionTier.ENTERPRISE]["limits"]
    assert TIER_USAGE_LIMITS["enterprise"]["ai_responses"] == 20000
    assert TIER_USAGE_LIMITS["enterprise"]["email_processing"] == 50000
    assert limits["ai_response_limit"] == 20000
    assert limits["email_limit"] == 50000


def test_enterprise_ai_cap_blocks_over_limit():
    db = MagicMock()
    with patch("core.tier_usage_caps.resolve_subscription_tier", return_value="enterprise"), patch(
        "core.tier_usage_caps.get_monthly_usage", return_value=20000
    ):
        allowed, message, code = check_tier_usage_cap(1, "ai_responses", projected_increment=1, db=db)
    assert allowed is False
    assert code == "PLAN_LIMIT_EXCEEDED"
    assert "20000" in message


def test_enterprise_ai_cap_allows_within_limit():
    db = MagicMock()
    with patch("core.tier_usage_caps.resolve_subscription_tier", return_value="enterprise"), patch(
        "core.tier_usage_caps.get_monthly_usage", return_value=19999
    ):
        allowed, message, code = check_tier_usage_cap(1, "ai_responses", projected_increment=1, db=db)
    assert allowed is True
    assert message == ""
    assert code == ""


def test_get_price_id_requires_configured_business_yearly_amount():
    manager = FikiriStripeManager()
    live_price = SimpleNamespace(
        id="price_business_year_1990",
        currency="usd",
        unit_amount=199000,
        recurring=SimpleNamespace(interval="year"),
    )
    other_price = SimpleNamespace(
        id="price_business_year_2149",
        currency="usd",
        unit_amount=214900,
        recurring=SimpleNamespace(interval="year"),
    )
    product = SimpleNamespace(id="prod_business", name="Fikiri Business")

    with patch("core.fikiri_stripe_manager.STRIPE_AVAILABLE", True), patch(
        "core.fikiri_stripe_manager.stripe"
    ) as mock_stripe:
        mock_stripe.Product.list.return_value = SimpleNamespace(data=[product])
        mock_stripe.Price.list.return_value = SimpleNamespace(data=[live_price, other_price])
        assert manager.get_price_id("business", "annual") == "price_business_year_1990"

        mock_stripe.Price.list.return_value = SimpleNamespace(data=[other_price])
        assert manager.get_price_id("business", "annual") is None
