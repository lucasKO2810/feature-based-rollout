from __future__ import annotations

from html import escape
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import HTMLResponse

from app.config import Settings, get_settings
from app.flags import (
    FeatureDecision,
    FeatureFlagProvider,
    FlagNames,
    build_flag_provider,
)


def get_flag_provider(request: Request) -> FeatureFlagProvider:
    return request.app.state.flag_provider


FlagProviderDep = Annotated[FeatureFlagProvider, Depends(get_flag_provider)]


def create_app(
    settings: Settings | None = None,
    flag_provider: FeatureFlagProvider | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        description="Python PoC for introducing feature flags with Flagsmith.",
    )
    app.state.settings = resolved_settings
    app.state.flag_provider = flag_provider or build_flag_provider(resolved_settings)

    @app.get("/", response_class=HTMLResponse)
    def index(
        provider: FlagProviderDep,
        identity: str | None = Query(default=None),
        plan: str = Query(default="free"),
    ) -> str:
        traits = {"plan": plan}
        flags = provider.all_known_flags(identity=identity, traits=traits)
        checkout = escape(_checkout_variant(flags[FlagNames.NEW_CHECKOUT]))
        pricing = escape(_pricing_copy(flags[FlagNames.BETA_PRICING]))
        welcome = escape(str(flags[FlagNames.WELCOME_MESSAGE].value))
        identity_text = escape(identity or "anonymous visitor")
        plan_text = escape(plan)

        return f"""
        <!doctype html>
        <html lang="en">
          <head>
            <meta charset="utf-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1" />
            <title>{resolved_settings.app_name}</title>
            <style>
              body {{
                margin: 0;
                color: #17212b;
                background: #f4f7fb;
                font-family: Arial, Helvetica, sans-serif;
              }}
              main {{
                max-width: 960px;
                margin: 0 auto;
                padding: 40px 20px;
              }}
              section {{
                background: #ffffff;
                border: 1px solid #d8e0ea;
                border-radius: 8px;
                padding: 24px;
                margin-block: 18px;
              }}
              h1, h2 {{
                margin-top: 0;
              }}
              code {{
                background: #eef3f8;
                border-radius: 4px;
                padding: 2px 5px;
              }}
              table {{
                border-collapse: collapse;
                width: 100%;
              }}
              th, td {{
                border-bottom: 1px solid #d8e0ea;
                padding: 10px 8px;
                text-align: left;
              }}
              .pill {{
                display: inline-block;
                border-radius: 999px;
                padding: 4px 10px;
                background: #e5f4ee;
                color: #12613f;
                font-size: 14px;
              }}
            </style>
          </head>
          <body>
            <main>
              <h1>{welcome}</h1>
              <p>
                Request context: <code>{identity_text}</code>,
                plan <code>{plan_text}</code>.
              </p>
              <section>
                <h2>Checkout</h2>
                <p class="pill">{checkout}</p>
              </section>
              <section>
                <h2>Pricing</h2>
                <p>{pricing}</p>
              </section>
              <section>
                <h2>Evaluated Flags</h2>
                <table>
                  <thead>
                    <tr>
                      <th>Flag</th>
                      <th>Enabled</th>
                      <th>Value</th>
                      <th>Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {_flag_rows(flags)}
                  </tbody>
                </table>
              </section>
            </main>
          </body>
        </html>
        """

    @app.get("/healthz")
    def healthz(request: Request) -> dict[str, str]:
        settings = _settings_from_request(request)
        return {
            "status": "ok",
            "environment": settings.app_env,
        }

    @app.get("/flags")
    def flags(
        provider: FlagProviderDep,
        identity: str | None = Query(default=None),
        plan: str = Query(default="free"),
        country: str = Query(default="DE"),
    ) -> dict[str, Any]:
        traits = {"plan": plan, "country": country}
        evaluated = provider.all_known_flags(identity=identity, traits=traits)
        return {
            "identity": identity,
            "traits": traits,
            "flags": _decisions_to_json(evaluated),
        }

    @app.get("/checkout")
    def checkout(
        provider: FlagProviderDep,
        identity: str | None = Query(default=None),
        plan: str = Query(default="free"),
    ) -> dict[str, Any]:
        decision = provider.get_flag(
            FlagNames.NEW_CHECKOUT,
            identity=identity,
            traits={"plan": plan},
        )
        return {
            "identity": identity,
            "variant": _checkout_variant(decision),
            "flag": _decision_to_json(decision),
        }

    @app.get("/pricing")
    def pricing(
        provider: FlagProviderDep,
        identity: str | None = Query(default=None),
        plan: str = Query(default="free"),
    ) -> dict[str, Any]:
        decision = provider.get_flag(
            FlagNames.BETA_PRICING,
            identity=identity,
            traits={"plan": plan},
        )
        return {
            "identity": identity,
            "copy": _pricing_copy(decision),
            "flag": _decision_to_json(decision),
        }

    return app


def _settings_from_request(request: Request) -> Settings:
    return request.app.state.settings


def _checkout_variant(decision: FeatureDecision) -> str:
    if decision.enabled:
        return str(decision.value or "new checkout")
    return "classic checkout"


def _pricing_copy(decision: FeatureDecision) -> str:
    if decision.enabled:
        return str(decision.value or "Beta pricing is enabled.")
    return "Standard pricing is active."


def _decision_to_json(decision: FeatureDecision) -> dict[str, Any]:
    return {
        "enabled": decision.enabled,
        "value": decision.value,
        "source": decision.source,
    }


def _decisions_to_json(
    decisions: dict[str, FeatureDecision],
) -> dict[str, dict[str, Any]]:
    return {
        flag_name: _decision_to_json(decision)
        for flag_name, decision in decisions.items()
    }


def _flag_rows(flags: dict[str, FeatureDecision]) -> str:
    return "".join(
        "<tr>"
        f"<td><code>{escape(name)}</code></td>"
        f"<td>{decision.enabled}</td>"
        f"<td>{escape(str(decision.value))}</td>"
        f"<td>{escape(decision.source)}</td>"
        "</tr>"
        for name, decision in flags.items()
    )


app = create_app()
