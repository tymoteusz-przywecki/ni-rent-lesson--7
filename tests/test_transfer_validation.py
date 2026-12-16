import pytest

from src.manager import Manager
from src.models import Parameters, Transfer


def _transfer(amount_pln: float, tenant: str = 'tenant-1') -> Transfer:
    return Transfer(
        amount_pln=amount_pln,
        date='2025-01-10',
        settlement_year=2025,
        settlement_month=1,
        tenant=tenant,
    )


def test_default_transfer_limits():
    manager = Manager(Parameters())
    assert manager.transfer_min_amount_pln == 1.0
    assert manager.transfer_max_amount_pln == 10000.0


def test_repository_transfers_are_valid_with_default_limits():
    manager = Manager(Parameters())
    assert manager.validate_transfers() == []


def test_set_transfer_limits():
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)
    assert manager.transfer_min_amount_pln == 100.0
    assert manager.transfer_max_amount_pln == 5000.0


def test_set_transfer_limits_min_equal_max_is_allowed():
    manager = Manager(Parameters())
    manager.set_transfer_limits(2500.0, 2500.0)
    assert manager.transfer_min_amount_pln == 2500.0
    assert manager.transfer_max_amount_pln == 2500.0


def test_set_transfer_limits_min_greater_than_max_raises_and_keeps_old_limits():
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)

    with pytest.raises(ValueError):
        manager.set_transfer_limits(5000.0, 100.0)

    assert manager.transfer_min_amount_pln == 100.0
    assert manager.transfer_max_amount_pln == 5000.0


@pytest.mark.parametrize('amount, expected', [
    (99.99,   False),
    (100.0,   True),
    (100.01,  True),
    (2500.0,  True),
    (4999.99, True),
    (5000.0,  True),
    (5000.01, False),
    (0.0,     False),
    (-100.0,  False),
])
def test_is_transfer_amount_valid_boundaries(amount, expected):
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)
    assert manager.is_transfer_amount_valid(_transfer(amount)) is expected


@pytest.mark.parametrize('amount, expected', [
    (-1000.01, False),
    (-1000.0,  True),
    (-500.0,   True),
    (0.0,      True),
    (3000.0,   True),
    (3000.01,  False),
])
def test_is_transfer_amount_valid_with_negative_minimum_for_refunds(amount, expected):
    manager = Manager(Parameters())
    manager.set_transfer_limits(-1000.0, 3000.0)
    assert manager.is_transfer_amount_valid(_transfer(amount)) is expected


def test_is_transfer_amount_valid_when_min_equals_max():
    manager = Manager(Parameters())
    manager.set_transfer_limits(2500.0, 2500.0)
    assert manager.is_transfer_amount_valid(_transfer(2500.0)) is True
    assert manager.is_transfer_amount_valid(_transfer(2499.99)) is False
    assert manager.is_transfer_amount_valid(_transfer(2500.01)) is False


def test_validate_transfers_returns_invalid_transfers_in_original_order():
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)

    too_big = _transfer(5000.01, 'tenant-1')
    ok_min = _transfer(100.0, 'tenant-2')
    too_small = _transfer(99.99, 'tenant-3')
    ok_max = _transfer(5000.0, 'tenant-1')
    negative = _transfer(-50.0, 'tenant-2')

    manager.transfers = [too_big, ok_min, too_small, ok_max, negative]

    invalid = manager.validate_transfers()

    assert invalid == [too_big, too_small, negative]


def test_validate_transfers_all_valid_returns_empty_list():
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)
    manager.transfers = [_transfer(100.0), _transfer(2500.0), _transfer(5000.0)]

    assert manager.validate_transfers() == []


def test_validate_transfers_empty_transfers_list():
    manager = Manager(Parameters())
    manager.transfers = []

    assert manager.validate_transfers() == []


def test_validate_transfers_does_not_modify_transfers():
    manager = Manager(Parameters())
    manager.set_transfer_limits(100.0, 5000.0)
    transfers = [_transfer(50.0), _transfer(2500.0), _transfer(9000.0)]
    manager.transfers = list(transfers)

    manager.validate_transfers()

    assert manager.transfers == transfers


def test_validate_transfers_reacts_to_changed_limits():
    manager = Manager(Parameters())
    assert manager.validate_transfers() == []

    manager.set_transfer_limits(100.0, 2000.0)
    invalid = manager.validate_transfers()

    assert len(invalid) == 3
    assert all(t.amount_pln == 2500.0 for t in invalid)