from app.flags import (
    DEFAULT_FLAGS,
    FeatureDecision,
    FlagNames,
    LocalFallbackFlagProvider,
    default_decision,
)


def test_default_decision_returns_known_fallback() -> None:
    decision = default_decision(FlagNames.NEW_CHECKOUT)

    assert decision.enabled is False
    assert decision.value == "classic"
    assert decision.source == "fallback"


def test_default_decision_returns_safe_unknown_fallback() -> None:
    decision = default_decision("does_not_exist")

    assert decision == FeatureDecision(enabled=False, value=None, source="fallback")


def test_local_fallback_provider_returns_copy_of_defaults() -> None:
    provider = LocalFallbackFlagProvider()

    flags = provider.all_known_flags()
    flags[FlagNames.NEW_CHECKOUT] = FeatureDecision(enabled=True)

    assert DEFAULT_FLAGS[FlagNames.NEW_CHECKOUT].enabled is False

