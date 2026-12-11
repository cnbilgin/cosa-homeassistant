"""Hedef sıcaklık yazımının çalışma modunu bozmadığını doğrular."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.cosa.climate import (
    CosaClimate,
    PRESET_DISARI,
    PRESET_EVDE,
    PRESET_HAFTALIK,
    PRESET_MANUEL,
    PRESET_OTOMATIK,
    PRESET_UYKU,
)
from custom_components.cosa.const import (
    MODE_AUTO,
    MODE_MANUAL,
    MODE_SCHEDULE,
    OPTION_AWAY,
    OPTION_CUSTOM,
    OPTION_FROZEN,
    OPTION_HOME,
    OPTION_SLEEP,
)


class FakeCoordinator:
    """Coordinator yerine geçen basit sahte nesne."""

    def __init__(self, **endpoint):
        self.data = {"endpoint": endpoint, "forecast": {}}
        self.async_set_temperatures = AsyncMock(return_value=True)
        self.async_set_mode = AsyncMock(return_value=True)
        self.async_request_refresh = AsyncMock()


def make_entity(**endpoint) -> tuple[CosaClimate, FakeCoordinator]:
    coordinator = FakeCoordinator(**endpoint)
    entity = CosaClimate(coordinator, SimpleNamespace(entry_id="ep1"))
    entity.async_write_ha_state = lambda: None
    return entity, coordinator


@pytest.mark.parametrize("mode", [MODE_AUTO, MODE_SCHEDULE])
async def test_auto_modeda_hedef_degisince_mod_korunur(mode):
    entity, coordinator = make_entity(
        mode=mode,
        option=OPTION_HOME,
        homeTemperature=21.0,
        awayTemperature=18.0,
        sleepTemperature=19.0,
        customTemperature=20.0,
    )

    await entity.async_set_temperature(temperature=22.5)

    coordinator.async_set_mode.assert_not_called()
    coordinator.async_set_temperatures.assert_awaited_once_with(22.5, 18.0, 19.0, 20.0)
    assert entity.preset_mode == (
        PRESET_OTOMATIK if mode == MODE_AUTO else PRESET_HAFTALIK
    )
    assert entity.target_temperature == 22.5


@pytest.mark.parametrize(
    ("option", "expected"),
    [
        (OPTION_AWAY, (21.0, 23.0, 19.0, 20.0)),
        (OPTION_SLEEP, (21.0, 18.0, 23.0, 20.0)),
        (OPTION_CUSTOM, (21.0, 18.0, 19.0, 23.0)),
    ],
)
async def test_auto_modeda_aktif_profil_yazilir(option, expected):
    entity, coordinator = make_entity(
        mode=MODE_AUTO,
        option=option,
        homeTemperature=21.0,
        awayTemperature=18.0,
        sleepTemperature=19.0,
        customTemperature=20.0,
    )

    await entity.async_set_temperature(temperature=23.0)

    coordinator.async_set_mode.assert_not_called()
    coordinator.async_set_temperatures.assert_awaited_once_with(*expected)


async def test_profil_araligi_disindaki_deger_kirpilir():
    entity, coordinator = make_entity(
        mode=MODE_AUTO,
        option=OPTION_AWAY,
        homeTemperature=21.0,
        awayTemperature=18.0,
        sleepTemperature=19.0,
        customTemperature=20.0,
    )

    await entity.async_set_temperature(temperature=30.0)

    coordinator.async_set_temperatures.assert_awaited_once_with(21.0, 25.0, 19.0, 20.0)
    assert entity.target_temperature == 25.0


@pytest.mark.parametrize(
    ("option", "expected", "preset"),
    [
        (OPTION_HOME, (24.0, 18.0, 19.0, 20.0), PRESET_EVDE),
        (OPTION_AWAY, (21.0, 24.0, 19.0, 20.0), PRESET_DISARI),
        (OPTION_SLEEP, (21.0, 18.0, 24.0, 20.0), PRESET_UYKU),
        (OPTION_CUSTOM, (21.0, 18.0, 19.0, 24.0), PRESET_MANUEL),
    ],
)
async def test_manuel_modda_preset_korunur(option, expected, preset):
    entity, coordinator = make_entity(
        mode=MODE_MANUAL,
        option=option,
        homeTemperature=21.0,
        awayTemperature=18.0,
        sleepTemperature=19.0,
        customTemperature=20.0,
    )

    await entity.async_set_temperature(temperature=24.0)

    coordinator.async_set_mode.assert_not_called()
    coordinator.async_set_temperatures.assert_awaited_once_with(*expected)
    assert entity.preset_mode == preset


async def test_kapaliyken_hedef_degisince_manual_moda_gecer():
    entity, coordinator = make_entity(
        mode=MODE_MANUAL,
        option=OPTION_FROZEN,
        homeTemperature=21.0,
        awayTemperature=18.0,
        sleepTemperature=19.0,
        customTemperature=20.0,
    )

    await entity.async_set_temperature(temperature=24.0)

    coordinator.async_set_temperatures.assert_awaited_once_with(21.0, 18.0, 19.0, 24.0)
    coordinator.async_set_mode.assert_awaited_once_with(MODE_MANUAL, OPTION_CUSTOM)
