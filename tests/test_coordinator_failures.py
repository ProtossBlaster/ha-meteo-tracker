"""Regression tests for coordinator failure logging and per-cycle caching."""

import asyncio
import importlib.util
import logging
import sys
import types
from pathlib import Path
from unittest.mock import AsyncMock, call

import pytest

pytest.importorskip("aiohttp")
component = Path(__file__).resolve().parents[1] / "custom_components" / "meteo_tracker"
pkg = types.ModuleType("meteo_tracker")
pkg.__path__ = [str(component)]
sys.modules.setdefault("meteo_tracker", pkg)

from meteo_tracker.api import InvalidApiKey, OpenWeatherError


@pytest.fixture
def coordinator_module(monkeypatch):
    """Load the real coordinator with minimal HA import stubs, not a HA harness."""

    class DataUpdateCoordinator:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, hass, logger, *, name, update_interval):
            self.hass = hass

    class ConfigEntryAuthFailed(Exception):
        pass

    class UpdateFailed(Exception):
        pass

    # Scope the stubs to this import so other tests never see them. We only
    # exercise _async_update_data, not HA's own logging or refresh machinery.
    with monkeypatch.context() as patch:
        for name, attrs in {
            "homeassistant.config_entries": {"ConfigEntry": object},
            "homeassistant.core": {"HomeAssistant": object, "State": object},
            "homeassistant.exceptions": {"ConfigEntryAuthFailed": ConfigEntryAuthFailed},
            "homeassistant.helpers.update_coordinator": {
                "DataUpdateCoordinator": DataUpdateCoordinator,
                "UpdateFailed": UpdateFailed,
            },
            "homeassistant.util": {"slugify": lambda value: value},
        }.items():
            stub = types.ModuleType(name)
            vars(stub).update(attrs)
            patch.setitem(sys.modules, name, stub)

        spec = importlib.util.spec_from_file_location(
            "meteo_tracker._test_coordinator", component / "coordinator.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


def _coordinator(module, locations, effects):
    """Build the real coordinator with named trackers and a mocked API."""
    states = {}
    trackers = []
    for name, coords in locations.items():
        tracker = f"device_tracker.{name}"
        trackers.append(tracker)
        if coords is not None:
            states[tracker] = types.SimpleNamespace(
                name=name,
                state="not_home",
                attributes={"latitude": coords[0], "longitude": coords[1]},
            )
    client = types.SimpleNamespace(
        async_one_call=AsyncMock(side_effect=effects),
        async_air_pollution=AsyncMock(return_value={"list": []}),
    )
    hass = types.SimpleNamespace(states=states)
    return module.MeteoTrackerCoordinator(hass, object(), client, trackers, 10)


def _warnings(caplog):
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == "meteo_tracker._test_coordinator"
        and record.levelno >= logging.WARNING
    ]


@pytest.mark.parametrize(
    "locations,effects,expected_error,expected_calls",
    [
        ({"a": (45.0, 5.0)}, ["timeout"], "timeout", [call(45.0, 5.0)]),
        (
            {"a": (45.0, 5.0), "b": (46.0, 6.0), "c": (45.00001, 5.0), "missing": None},
            ["timeout", "HTTP 500"],
            "HTTP 500",
            [call(45.0, 5.0), call(46.0, 6.0)],
        ),
    ],
)
def test_complete_failure_leaves_logging_to_ha(
    coordinator_module, caplog, locations, effects, expected_error, expected_calls
):
    coordinator = _coordinator(
        coordinator_module, locations, [OpenWeatherError(error) for error in effects]
    )
    with caplog.at_level(logging.WARNING), pytest.raises(
        coordinator_module.UpdateFailed, match=expected_error
    ):
        asyncio.run(coordinator._async_update_data())
    assert _warnings(caplog) == []
    assert coordinator.client.async_one_call.await_args_list == expected_calls
    coordinator.client.async_air_pollution.assert_not_awaited()
    assert coordinator.location_count == len(expected_calls)


@pytest.mark.parametrize("failed_first", [True, False])
def test_partial_failure_warns_for_each_affected_tracker(
    coordinator_module, caplog, failed_first
):
    failed = {"a": (45.0, 5.0), "b": (45.00001, 5.0)}
    healthy = {"c": (46.0, 6.0), "d": (46.0, 6.00001)}
    weather = {"current": {"temp": 20}}
    error = OpenWeatherError("timeout")
    locations = {**failed, **healthy} if failed_first else {**healthy, **failed}
    locations["missing"] = None
    effects = [error, weather] if failed_first else [weather, error]
    expected_calls = [call(45.0, 5.0), call(46.0, 6.0)]
    if not failed_first:
        expected_calls.reverse()
    coordinator = _coordinator(coordinator_module, locations, effects)

    with caplog.at_level(logging.WARNING):
        rows = asyncio.run(coordinator._async_update_data())["trackers"]

    assert coordinator.client.async_one_call.await_args_list == expected_calls
    coordinator.client.async_air_pollution.assert_awaited_once_with(46.0, 6.0)
    assert coordinator.location_count == 2  # both attempted locations
    for name, (lat, lon) in failed.items():
        assert rows[f"device_tracker.{name}"] == {
            "name": name, "available": False, "latitude": lat, "longitude": lon,
        }
    for name, (lat, lon) in healthy.items():
        assert rows[f"device_tracker.{name}"] == {
            "name": name, "available": True, "latitude": lat, "longitude": lon,
            "onecall": weather, "air": {"list": []},
        }
    assert rows["device_tracker.missing"] == {
        "name": "Missing", "available": False, "latitude": None, "longitude": None,
    }
    assert _warnings(caplog) == [
        "Weather fetch failed for a: timeout",
        "Weather fetch failed for b: timeout",
    ]


def test_failed_location_is_retried_on_next_refresh(coordinator_module, caplog):
    weather = {"current": {"temp": 20}}
    coordinator = _coordinator(
        coordinator_module,
        {"a": (45.0, 5.0), "b": (45.00001, 5.0)},
        [OpenWeatherError("timeout"), weather],
    )
    with caplog.at_level(logging.WARNING), pytest.raises(coordinator_module.UpdateFailed):
        asyncio.run(coordinator._async_update_data())
    coordinator.client.async_one_call.assert_awaited_once_with(45.0, 5.0)
    assert coordinator.location_count == 1

    rows = asyncio.run(coordinator._async_update_data())["trackers"]
    assert all(row["available"] and row["onecall"] == weather for row in rows.values())
    assert coordinator.client.async_one_call.await_args_list == [
        call(45.0, 5.0), call(45.0, 5.0),
    ]
    coordinator.client.async_air_pollution.assert_awaited_once_with(45.0, 5.0)
    assert coordinator.location_count == 1
    assert _warnings(caplog) == []


def test_authentication_error_still_aborts_refresh(coordinator_module):
    error = InvalidApiKey("invalid key")
    coordinator = _coordinator(
        coordinator_module, {"a": (45.0, 5.0), "b": (46.0, 6.0)}, [error]
    )
    with pytest.raises(coordinator_module.ConfigEntryAuthFailed, match="invalid key") as exc:
        asyncio.run(coordinator._async_update_data())
    assert exc.value.__cause__ is error
    coordinator.client.async_one_call.assert_awaited_once_with(45.0, 5.0)
    coordinator.client.async_air_pollution.assert_not_awaited()


def test_air_pollution_failure_remains_optional(coordinator_module, caplog):
    weather = {"current": {"temp": 20}}
    coordinator = _coordinator(
        coordinator_module, {"a": (45.0, 5.0), "b": (45.00001, 5.0)}, [weather]
    )
    coordinator.client.async_air_pollution.side_effect = OpenWeatherError("air timeout")
    with caplog.at_level(logging.DEBUG):
        rows = asyncio.run(coordinator._async_update_data())["trackers"]
    assert all(
        row["available"] and row["onecall"] == weather and row["air"] is None
        for row in rows.values()
    )
    coordinator.client.async_one_call.assert_awaited_once_with(45.0, 5.0)
    coordinator.client.async_air_pollution.assert_awaited_once_with(45.0, 5.0)
    assert coordinator.location_count == 1
    assert not _warnings(caplog)
    assert sum("Air pollution fetch failed" in r.message for r in caplog.records) == 1


def test_no_coordinates_is_not_a_refresh_failure(coordinator_module, caplog):
    coordinator = _coordinator(coordinator_module, {"missing": None}, [])
    rows = asyncio.run(coordinator._async_update_data())["trackers"]
    assert rows == {
        "device_tracker.missing": {
            "name": "Missing", "available": False, "latitude": None, "longitude": None,
        }
    }
    coordinator.client.async_one_call.assert_not_awaited()
    coordinator.client.async_air_pollution.assert_not_awaited()
    assert coordinator.location_count == 0
    assert not _warnings(caplog)
