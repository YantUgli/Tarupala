import pytest

from simulator.core import DEFAULT_DEVICES, Config, ConfigError, parse_devices


def test_defaults() -> None:
    config = Config.from_env({})
    assert config.ingest_url == "http://caddy/api/v1/ingest"
    assert [d for d, _ in config.devices] == ["TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"]
    assert config.max_interval_s == 30
    assert parse_devices(DEFAULT_DEVICES) == config.devices


def test_env_overrides() -> None:
    config = Config.from_env(
        {"SIM_INGEST_URL": "http://x/api/v1/ingest", "SIM_DEVICES": "TRP-SIM-09:k9", "SIM_MAX_INTERVAL_S": "12"}
    )
    assert config.ingest_url == "http://x/api/v1/ingest"
    assert config.devices == (("TRP-SIM-09", "k9"),)
    assert config.max_interval_s == 12


@pytest.mark.parametrize(
    "devices",
    [
        "TRP-D01:trp-demo-key-d01",
        "TRP-SIM-01:k",
        "TRP-SIM-02:k2,TRP-D01:k1",
        "TRP-SIM-02:k2, TRP-SIM-01 :k1",
    ],
)
def test_refuses_physical_board_and_server_device(devices: str) -> None:
    with pytest.raises(ConfigError, match="refusing"):
        Config.from_env({"SIM_DEVICES": devices})


@pytest.mark.parametrize("devices", ["TRP-SIM-02", "TRP-SIM-02:", ":key", "TRP-SIM-02:a,TRP-SIM-02:b", " , "])
def test_rejects_malformed_device_list(devices: str) -> None:
    with pytest.raises(ConfigError):
        parse_devices(devices)


def test_error_never_echoes_key() -> None:
    with pytest.raises(ConfigError) as exc:
        parse_devices("TRP-SIM-02:good,:very-secret-key")
    assert "very-secret-key" not in str(exc.value)


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_rejects_bad_max_interval(value: str) -> None:
    with pytest.raises(ConfigError):
        Config.from_env({"SIM_MAX_INTERVAL_S": value})


def test_main_exits_with_code_2_on_forbidden_device(monkeypatch: pytest.MonkeyPatch) -> None:
    from simulator.__main__ import main

    monkeypatch.setenv("SIM_DEVICES", "TRP-D01:trp-demo-key-d01")
    assert main() == 2
