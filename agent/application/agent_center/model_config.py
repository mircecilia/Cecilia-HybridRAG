from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ResolvedModelConfig:
    api_key: str
    base_url: str | None
    model_name: str
    source: str


@dataclass(frozen=True)
class ResolvedShortcutModelName:
    model_name: str
    source: str


def _read_config_value(reader: Callable[[], str | None]) -> str:
    return str(reader() or "").strip()


def resolve_policy_or_primary_model_config(
    *,
    get_user_api_key_fn: Callable[[], str | None],
    get_user_base_url_fn: Callable[[], str | None],
    get_user_model_name_fn: Callable[[], str | None],
    get_user_policy_router_api_key_fn: Callable[[], str | None],
    get_user_policy_router_base_url_fn: Callable[[], str | None],
    get_user_policy_router_model_name_fn: Callable[[], str | None],
) -> ResolvedModelConfig:
    primary_api_key = _read_config_value(get_user_api_key_fn)
    primary_base_url = _read_config_value(get_user_base_url_fn) or None
    primary_model_name = _read_config_value(get_user_model_name_fn)
    router_model_name = _read_config_value(get_user_policy_router_model_name_fn)

    if not router_model_name:
        return ResolvedModelConfig(
            api_key=primary_api_key,
            base_url=primary_base_url,
            model_name=primary_model_name,
            source="primary",
        )

    router_api_key = _read_config_value(get_user_policy_router_api_key_fn) or primary_api_key
    router_base_url = _read_config_value(get_user_policy_router_base_url_fn) or primary_base_url
    return ResolvedModelConfig(
        api_key=router_api_key,
        base_url=router_base_url,
        model_name=router_model_name,
        source="policy_router",
    )


def resolve_shortcut_model_name(
    *,
    configured_fast_model: str | None,
    primary_model_name: str | None,
    default_model_name: str = "gpt-4o-mini",
) -> ResolvedShortcutModelName:
    fast_model = str(configured_fast_model or "").strip()
    if fast_model:
        return ResolvedShortcutModelName(model_name=fast_model, source="fast_env")

    primary_model = str(primary_model_name or "").strip()
    if primary_model:
        return ResolvedShortcutModelName(model_name=primary_model, source="primary")

    return ResolvedShortcutModelName(
        model_name=str(default_model_name or "").strip() or "gpt-4o-mini",
        source="default",
    )
