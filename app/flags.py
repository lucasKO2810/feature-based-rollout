from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from flagsmith import Flagsmith
from flagsmith.models import DefaultFlag

from app.config import Settings


class FlagNames:
    NEW_CHECKOUT = "new_checkout"
    BETA_PRICING = "beta_pricing"
    WELCOME_MESSAGE = "welcome_message"


@dataclass(frozen=True)
class FeatureDecision:
    enabled: bool
    value: Any = None
    source: str = "fallback"


DEFAULT_FLAGS: dict[str, FeatureDecision] = {
    FlagNames.NEW_CHECKOUT: FeatureDecision(
        enabled=False,
        value="classic",
        source="fallback",
    ),
    FlagNames.BETA_PRICING: FeatureDecision(
        enabled=False,
        value="standard",
        source="fallback",
    ),
    FlagNames.WELCOME_MESSAGE: FeatureDecision(
        enabled=True,
        value="Welcome to the Flagsmith PoC.",
        source="fallback",
    ),
}


class FeatureFlagProvider(Protocol):
    def get_flag(
        self,
        name: str,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> FeatureDecision:
        ...

    def all_known_flags(
        self,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> dict[str, FeatureDecision]:
        ...


def default_decision(flag_name: str) -> FeatureDecision:
    return DEFAULT_FLAGS.get(
        flag_name,
        FeatureDecision(enabled=False, value=None, source="fallback"),
    )


def default_flag_handler(flag_name: str) -> DefaultFlag:
    decision = default_decision(flag_name)
    return DefaultFlag(enabled=decision.enabled, value=decision.value)


class LocalFallbackFlagProvider:
    def get_flag(
        self,
        name: str,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> FeatureDecision:
        return default_decision(name)

    def all_known_flags(
        self,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> dict[str, FeatureDecision]:
        return DEFAULT_FLAGS.copy()


class FlagsmithFeatureFlagProvider:
    def __init__(self, settings: Settings) -> None:
        self._client = Flagsmith(
            environment_key=settings.flagsmith_environment_key,
            api_url=settings.flagsmith_api_url,
            request_timeout_seconds=settings.flagsmith_request_timeout_seconds,
            enable_local_evaluation=settings.flagsmith_enable_local_evaluation,
            default_flag_handler=default_flag_handler,
            application_metadata={
                "name": settings.app_name,
                "version": "0.1.0",
            },
        )

    def get_flag(
        self,
        name: str,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> FeatureDecision:
        try:
            flags = self._get_flags(identity=identity, traits=traits)
            flag = flags.get_flag(name)
            return FeatureDecision(
                enabled=flag.enabled,
                value=flag.value,
                source="flagsmith_default" if flag.is_default else "flagsmith",
            )
        except Exception as exc:
            decision = default_decision(name)
            return FeatureDecision(
                enabled=decision.enabled,
                value=decision.value,
                source=f"fallback:{exc.__class__.__name__}",
            )

    def all_known_flags(
        self,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> dict[str, FeatureDecision]:
        return {
            flag_name: self.get_flag(
                flag_name,
                identity=identity,
                traits=traits,
            )
            for flag_name in DEFAULT_FLAGS
        }

    def _get_flags(
        self,
        *,
        identity: str | None,
        traits: dict[str, Any] | None,
    ):
        if identity:
            return self._client.get_identity_flags(
                identifier=identity,
                traits=traits or {},
                transient=True,
            )
        return self._client.get_environment_flags()


def build_flag_provider(settings: Settings) -> FeatureFlagProvider:
    if not settings.flagsmith_environment_key:
        return LocalFallbackFlagProvider()
    return FlagsmithFeatureFlagProvider(settings)

