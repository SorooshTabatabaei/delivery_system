import pytest

from exceptions import (
    CourierPayloadExceededError,
    InvalidTransitStateError,
    MaxDeliveryAttemptsReachedError,
)
from models import FreightPackage, PackageDimensions, ShipmentStage
from services import CourierDispatchManager


@pytest.mark.parametrize(
    "length, width, height, actual, expected_volume_kg, expected_chargeable",
    [
        pytest.param(10, 10, 10, 1.0, 0.2, 1.0, id="small-box"),
        pytest.param(50, 50, 40, 2.0, 20.0, 20.0, id="bulky-light"),
        pytest.param(20, 20, 20, 5.0, 1.6, 5.0, id="compact-heavy"),
        pytest.param(20, 25, 20, 2.0, 2.0, 2.0, id="equal-weights"),
    ],
)
def test_volumetric_chargeable_weight(
    length, width, height, actual, expected_volume_kg, expected_chargeable
):
    dims = PackageDimensions(length, width, height, actual)
    assert dims.volumetric_weight_kg == pytest.approx(expected_volume_kg)
    assert dims.chargeable_weight_kg == pytest.approx(expected_chargeable)


def test_courier_overload_prevention(motorcycle_courier):
    manager = CourierDispatchManager()
    manager.register_courier(motorcycle_courier)
    assert motorcycle_courier.max_capacity_kg == 25.0
    dims = PackageDimensions(10, 10, 10, actual_weight_kg=30.0)
    pkg = FreightPackage(dimensions=dims)

    with pytest.raises(CourierPayloadExceededError):
        manager.assign_to_courier(pkg, motorcycle_courier.id)

    assert pkg.stage == ShipmentStage.CREATED
    assert pkg.assigned_courier_id is None
    assert motorcycle_courier.current_payload_kg == 0.0


def test_max_attempts_exceeded_triggers_return(heavy_van_courier, standard_box):
    manager = CourierDispatchManager()
    manager.register_courier(heavy_van_courier)
    pkg = FreightPackage(dimensions=standard_box)
    manager.assign_to_courier(pkg, heavy_van_courier.id)

    for attempt, reason in enumerate(["Recipient not home", "Gate locked"], start=1):
        manager.record_delivery_attempt(pkg.id, success=False, reason=reason)
        assert pkg.stage == ShipmentStage.OUT_FOR_DELIVERY
        assert len(pkg.delivery_attempts) == attempt

    with pytest.raises(MaxDeliveryAttemptsReachedError):
        manager.record_delivery_attempt(pkg.id, success=False, reason="Address not found")

    assert pkg.stage == ShipmentStage.RETURNED_TO_SENDER
    assert len(pkg.delivery_attempts) == 3
    assert all(not attempt.success for attempt in pkg.delivery_attempts)



@pytest.mark.parametrize("retry", [False, True], ids=["first-try", "after-retry"])
def test_successful_dispatch_and_delivery(motorcycle_courier, standard_box, retry):
    manager = CourierDispatchManager()
    manager.register_courier(motorcycle_courier)
    pkg = FreightPackage(dimensions=standard_box)
    assert pkg.stage == ShipmentStage.CREATED

    manager.assign_to_courier(pkg, motorcycle_courier.id)
    assert pkg.stage == ShipmentStage.DISPATCHED
    assert pkg.assigned_courier_id == motorcycle_courier.id
    assert motorcycle_courier.current_payload_kg == standard_box.chargeable_weight_kg

    if retry:
        manager.record_delivery_attempt(pkg.id, success=False, reason="No answer")
        assert pkg.stage == ShipmentStage.OUT_FOR_DELIVERY
        assert motorcycle_courier.current_payload_kg == standard_box.chargeable_weight_kg

    manager.record_delivery_attempt(pkg.id, success=True)
    assert pkg.stage == ShipmentStage.DELIVERED
    assert motorcycle_courier.current_payload_kg == 0.0

    with pytest.raises(InvalidTransitStateError):
        manager.record_delivery_attempt(pkg.id, success=True)


@pytest.mark.xfail(
    reason="Recipient signature capture is not implemented yet",
    raises=NotImplementedError,
    strict=True,
)
def test_recipient_digital_signature(motorcycle_courier, standard_box):
    manager = CourierDispatchManager()
    manager.register_courier(motorcycle_courier)
    pkg = FreightPackage(dimensions=standard_box)
    manager.assign_to_courier(pkg, motorcycle_courier.id)

    record_signature = getattr(manager, "record_signature", None)
    if record_signature is None:
        raise NotImplementedError("CourierDispatchManager.record_signature is missing")

    signature = "sample-recipient-signature"
    record_signature(pkg.id, signature)
    assert pkg.recipient_signature == signature
