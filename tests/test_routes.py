from typing import Any

from fastapi.testclient import TestClient

from app.config import Settings
from app.flags import FeatureDecision, FlagNames
from app.main import create_app


class StubFlagProvider:
    def __init__(self, overrides: dict[str, FeatureDecision] | None = None) -> None:
        self.overrides = overrides or {}
        self.calls: list[dict[str, Any]] = []

    def get_flag(
        self,
        name: str,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> FeatureDecision:
        self.calls.append({"name": name, "identity": identity, "traits": traits})
        return self.overrides.get(
            name,
            FeatureDecision(enabled=False, value=None, source="stub"),
        )

    def all_known_flags(
        self,
        *,
        identity: str | None = None,
        traits: dict[str, Any] | None = None,
    ) -> dict[str, FeatureDecision]:
        self.calls.append({"name": "*", "identity": identity, "traits": traits})
        return {
            FlagNames.NEW_CHECKOUT: self.get_flag(
                FlagNames.NEW_CHECKOUT,
                identity=identity,
                traits=traits,
            ),
            FlagNames.BETA_PRICING: self.get_flag(
                FlagNames.BETA_PRICING,
                identity=identity,
                traits=traits,
            ),
            FlagNames.WELCOME_MESSAGE: self.get_flag(
                FlagNames.WELCOME_MESSAGE,
                identity=identity,
                traits=traits,
            ),
        }


def test_healthz_reports_environment() -> None:
    client = TestClient(
        create_app(
            settings=Settings(app_env="test"),
            flag_provider=StubFlagProvider(),
        )
    )

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "environment": "test"}


def test_checkout_uses_classic_variant_when_flag_is_disabled() -> None:
    provider = StubFlagProvider(
        {
            FlagNames.NEW_CHECKOUT: FeatureDecision(
                enabled=False,
                value="classic",
                source="stub",
            )
        }
    )
    client = TestClient(create_app(flag_provider=provider))

    response = client.get("/checkout?identity=alice&plan=free")

    assert response.status_code == 200
    assert response.json()["variant"] == "classic checkout"
    assert provider.calls[0]["traits"] == {"plan": "free"}


def test_checkout_uses_flag_value_when_enabled() -> None:
    provider = StubFlagProvider(
        {
            FlagNames.NEW_CHECKOUT: FeatureDecision(
                enabled=True,
                value="one-page checkout",
                source="stub",
            )
        }
    )
    client = TestClient(create_app(flag_provider=provider))

    response = client.get("/checkout?identity=alice&plan=pro")

    assert response.status_code == 200
    payload = response.json()
    assert payload["variant"] == "one-page checkout"
    assert payload["flag"]["source"] == "stub"


def test_flags_endpoint_passes_identity_and_traits() -> None:
    provider = StubFlagProvider()
    client = TestClient(create_app(flag_provider=provider))

    response = client.get("/flags?identity=bob&plan=team&country=US")

    assert response.status_code == 200
    payload = response.json()
    assert payload["identity"] == "bob"
    assert payload["traits"] == {"plan": "team", "country": "US"}
    assert provider.calls[0] == {
        "name": "*",
        "identity": "bob",
        "traits": {"plan": "team", "country": "US"},
    }

