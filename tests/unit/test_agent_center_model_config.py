from agent.application.agent_center.model_config import (
    resolve_policy_or_primary_model_config,
    resolve_shortcut_model_name,
)


def test_resolve_policy_or_primary_model_config_uses_policy_router_when_configured():
    config = resolve_policy_or_primary_model_config(
        get_user_api_key_fn=lambda: "primary-key",
        get_user_base_url_fn=lambda: "https://primary.example/v1",
        get_user_model_name_fn=lambda: "primary-model",
        get_user_policy_router_api_key_fn=lambda: "router-key",
        get_user_policy_router_base_url_fn=lambda: "https://router.example/v1",
        get_user_policy_router_model_name_fn=lambda: "router-model",
    )

    assert config.api_key == "router-key"
    assert config.base_url == "https://router.example/v1"
    assert config.model_name == "router-model"
    assert config.source == "policy_router"


def test_resolve_policy_or_primary_model_config_falls_back_to_primary_without_router_model():
    config = resolve_policy_or_primary_model_config(
        get_user_api_key_fn=lambda: "primary-key",
        get_user_base_url_fn=lambda: "https://primary.example/v1",
        get_user_model_name_fn=lambda: "primary-model",
        get_user_policy_router_api_key_fn=lambda: "router-key",
        get_user_policy_router_base_url_fn=lambda: "https://router.example/v1",
        get_user_policy_router_model_name_fn=lambda: "",
    )

    assert config.api_key == "primary-key"
    assert config.base_url == "https://primary.example/v1"
    assert config.model_name == "primary-model"
    assert config.source == "primary"


def test_resolve_policy_or_primary_model_config_uses_primary_credentials_for_router_gaps():
    config = resolve_policy_or_primary_model_config(
        get_user_api_key_fn=lambda: "primary-key",
        get_user_base_url_fn=lambda: "https://primary.example/v1",
        get_user_model_name_fn=lambda: "primary-model",
        get_user_policy_router_api_key_fn=lambda: None,
        get_user_policy_router_base_url_fn=lambda: None,
        get_user_policy_router_model_name_fn=lambda: "router-model",
    )

    assert config.api_key == "primary-key"
    assert config.base_url == "https://primary.example/v1"
    assert config.model_name == "router-model"
    assert config.source == "policy_router"


def test_resolve_shortcut_model_name_prefers_explicit_fast_model():
    config = resolve_shortcut_model_name(
        configured_fast_model="fast-model",
        primary_model_name="primary-model",
    )

    assert config.model_name == "fast-model"
    assert config.source == "fast_env"


def test_resolve_shortcut_model_name_uses_primary_before_default():
    config = resolve_shortcut_model_name(
        configured_fast_model="",
        primary_model_name="primary-model",
    )

    assert config.model_name == "primary-model"
    assert config.source == "primary"


def test_resolve_shortcut_model_name_has_default_last_resort():
    config = resolve_shortcut_model_name(
        configured_fast_model=None,
        primary_model_name=None,
    )

    assert config.model_name == "gpt-4o-mini"
    assert config.source == "default"
