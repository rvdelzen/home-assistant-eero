"""Entities whose resource is missing from the latest data are unavailable."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.eero import EeroEntity, EeroEntityDescription
from custom_components.eero.const import CONF_PREFIX_NETWORK_NAME, CONF_SUFFIX_CONNECTION_TYPE
from custom_components.eero.device_tracker import EeroDeviceTrackerEntity
from custom_components.eero.sensor import EeroSensorEntity
from custom_components.eero.switch import EeroSwitchEntity


class _Network:
    """Network stand-in: deliberately has no per-client attributes."""

    id = "net1"
    name = "Home"
    is_network = True
    resources: list = []


def _coordinator(resources):
    network = _Network()
    network.resources = resources
    return SimpleNamespace(
        data=SimpleNamespace(networks=[network]),
        last_update_success=True,
        async_add_listener=lambda *a, **k: None,
    )


MISC = {CONF_PREFIX_NETWORK_NAME: False, CONF_SUFFIX_CONNECTION_TYPE: False}


def _desc(key):
    return EeroEntityDescription(key=key, name=key.title())


def test_resource_missing_is_none():
    entity = EeroEntity(_coordinator([]), "net1", "client9", _desc("paused"), MISC)
    assert entity.resource is None
    assert entity.available is False
    assert entity.unique_id == "net1-client9-paused"


def test_resource_found():
    client = SimpleNamespace(id="client9", is_network=False)
    entity = EeroEntity(_coordinator([client]), "net1", "client9", _desc("paused"), MISC)
    assert entity.resource is client
    assert entity.available is True


def test_network_entity_unchanged():
    entity = EeroEntity(_coordinator([]), "net1", None, _desc("speed"), MISC)
    assert entity.resource is entity.network
    assert entity.available is True
    assert entity.unique_id == "net1-speed"


def test_missing_network_is_unavailable():
    coordinator = SimpleNamespace(
        data=SimpleNamespace(networks=[]), last_update_success=True
    )
    entity = EeroEntity(coordinator, "net1", "client9", _desc("paused"), MISC)
    assert entity.resource is None
    assert entity.available is False


@pytest.mark.parametrize("cls", [EeroSwitchEntity, EeroSensorEntity])
def test_reading_state_does_not_raise(cls):
    desc = _desc("paused")
    desc.native_value = lambda resource, key: getattr(resource, key)
    entity = cls(_coordinator([]), "net1", "client9", desc, MISC)
    assert entity.available is False
    # Home Assistant only reads state when available; the identity and
    # device properties it always reads must not raise either.
    assert entity.unique_id
    assert entity.name
    assert entity.device_info["identifiers"] == {("eero", "client9")}


def test_device_tracker_missing_resource():
    desc = _desc("connected")
    desc.source_type = "router"
    misc = dict(MISC, consider_home=0)
    entity = EeroDeviceTrackerEntity(_coordinator([]), "net1", "client9", desc, misc)
    assert entity.available is False
    assert entity.is_connected is False
    assert entity.ip_address is None
    assert entity.extra_state_attributes == {}
