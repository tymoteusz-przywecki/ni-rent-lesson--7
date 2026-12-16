import pytest
from pydantic import ValidationError

from src.manager import Manager
from src.models import BlacklistedTenant, Parameters


def test_blacklisted_tenant_model():
    entry = BlacklistedTenant(
        name="Marek Dłużnik",
        reason="Brak płatności przez 3 miesiące",
    )
    assert entry.name == "Marek Dłużnik"
    assert entry.reason == "Brak płatności przez 3 miesiące"

    with pytest.raises(ValidationError):
        BlacklistedTenant(name="Marek Dłużnik")  # brak wymaganego pola reason


def test_blacklist_loaded_from_json():
    params = Parameters()
    assert params.blacklist_json_path == "data/blacklist.json"

    manager = Manager(params)
    assert isinstance(manager.blacklist, list)
    assert len(manager.blacklist) > 0
    for entry in manager.blacklist:
        assert isinstance(entry, BlacklistedTenant)
        assert isinstance(entry.name, str) and len(entry.name) > 0
        assert isinstance(entry.reason, str) and len(entry.reason) > 0


def test_is_tenant_blacklisted():
    manager = Manager(Parameters())
    manager.blacklist = [
        BlacklistedTenant(name="Tomasz Problem", reason="Zniszczenie mienia"),
        BlacklistedTenant(name="Katarzyna Spóźnialska", reason="Regularne zaległości w czynszu"),
    ]

    assert manager.is_tenant_blacklisted("Tomasz Problem") is True
    assert manager.is_tenant_blacklisted("Katarzyna Spóźnialska") is True
    assert manager.is_tenant_blacklisted("Jan Nowak") is False
    assert manager.is_tenant_blacklisted("") is False

    manager.blacklist = []
    assert manager.is_tenant_blacklisted("Tomasz Problem") is False