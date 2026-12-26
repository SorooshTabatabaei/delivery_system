import pytest
from exceptions import (
    CourierPayloadExceededError, InvalidTransitStateError,
    MaxDeliveryAttemptsReachedError
)
from models import PackageDimensions, FreightPackage, ShipmentStage
from services import FreightCostCalculator, CourierDispatchManager

@pytest.mark.parametrize("length,width,height,actual,expected_chargeable", [
    (10, 10, 10, 1.0, 1.0),    # Volumetric is 0.2kg, actual is 1.0kg -> chargeable = 1.0
    (50, 50, 40, 2.0, 20.0),   # Volumetric is 20kg, actual is 2kg -> chargeable = 20.0
    (20, 20, 20, 5.0, 5.0),    # Volumetric is 1.6kg, actual is 5kg -> chargeable = 5.0
])
def test_volumetric_chargeable_weight(length, width, height, actual, expected_chargeable):
    dims = PackageDimensions(length, width, height, actual)
    assert dims.chargeable_weight_kg == expected_chargeable

def test_courier_overload_prevention(motorcycle_courier):
    # Motorcycle capacity is 25kg
    manager = CourierDispatchManager()
    manager.register_courier(motorcycle_courier)

    overweight_dims = PackageDimensions(10, 10, 10, actual_weight_kg=30.0)
    pkg = FreightPackage(dimensions=overweight_dims)

    with pytest.raises(CourierPayloadExceededError):
        manager.assign_to_courier(pkg, motorcycle_courier.id)

def test_successful_dispatch_and_delivery(motorcycle_courier, standard_box):
    manager = CourierDispatchManager()
    manager.register_courier(motorcycle_courier)

    pkg = FreightPackage(dimensions=standard_box)
    manager.assign_to_courier(pkg, motorcycle_courier.id)

    assert pkg.stage == ShipmentStage.DISPATCHED
    assert motorcycle_courier.current_payload_kg == standard_box.chargeable_weight_kg

    manager.record_delivery_attempt(pkg.id, success=True)
    assert pkg.stage == ShipmentStage.DELIVERED
    assert motorcycle_courier.current_payload_kg == 0.0

def test_max_attempts_exceeded_triggers_return(heavy_van_courier, standard_box):
    manager = CourierDispatchManager()
    manager.register_courier(heavy_van_courier)

    pkg = FreightPackage(dimensions=standard_box)
    manager.assign_to_courier(pkg, heavy_van_courier.id)

    manager.record_delivery_attempt(pkg.id, success=False, reason="Recipient not home") # 1
    manager.record_delivery_attempt(pkg.id, success=False, reason="Gate locked")         # 2

    # 3rd failure must raise error and change status to RETURNED_TO_SENDER
    with pytest.raises(MaxDeliveryAttemptsReachedError):
        manager.record_delivery_attempt(pkg.id, success=False, reason="Address not found")

    assert pkg.stage == ShipmentStage.RETURNED_TO_SENDER
