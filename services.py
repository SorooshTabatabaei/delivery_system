from typing import Dict, List, Set
from datetime import datetime
from exceptions import (
    ValidationError, CourierPayloadExceededError,
    InvalidTransitStateError, MaxDeliveryAttemptsReachedError
)
from models import (
    CourierVehicle, FreightPackage, PackageDimensions,
    ShipmentStage, DeliveryAttemptLog
)

class FreightCostCalculator:
    BASE_DISPATCH_FEE = 12.0
    RATE_PER_CHARGEABLE_KG = 3.5
    COD_PROCESSING_PERCENTAGE = 0.02  # 2% fee on cash on delivery collections

    @classmethod
    def calculate_shipping_quote(cls, dimensions: PackageDimensions, cod_amount: float = 0.0) -> float:
        chargeable_kg = dimensions.chargeable_weight_kg
        if chargeable_kg <= 0:
            raise ValidationError("Package weight must exceed zero.")

        weight_cost = chargeable_kg * cls.RATE_PER_CHARGEABLE_KG
        subtotal = cls.BASE_DISPATCH_FEE + weight_cost

        if cod_amount > 0:
            subtotal += (cod_amount * cls.COD_PROCESSING_PERCENTAGE)

        return round(subtotal, 2)


class CourierDispatchManager:
    MAX_ATTEMPTS_PERMITTED = 3

    ALLOWED_PROGRESSIONS: Dict[ShipmentStage, Set[ShipmentStage]] = {
        ShipmentStage.CREATED: {ShipmentStage.DISPATCHED},
        ShipmentStage.DISPATCHED: {ShipmentStage.OUT_FOR_DELIVERY},
        ShipmentStage.OUT_FOR_DELIVERY: {ShipmentStage.DELIVERED, ShipmentStage.RETURNED_TO_SENDER, ShipmentStage.OUT_FOR_DELIVERY},
        ShipmentStage.DELIVERED: set(),
        ShipmentStage.RETURNED_TO_SENDER: set()
    }

    def __init__(self):
        self.couriers: Dict[str, CourierVehicle] = {}
        self.packages: Dict[str, FreightPackage] = {}

    def register_courier(self, courier: CourierVehicle) -> None:
        self.couriers[courier.id] = courier

    def assign_to_courier(self, package: FreightPackage, courier_id: str) -> None:
        courier = self.couriers.get(courier_id)
        if not courier:
            raise ValidationError(f"Courier {courier_id} is unregistered.")

        required_payload = package.dimensions.chargeable_weight_kg
        if (courier.current_payload_kg + required_payload) > courier.max_capacity_kg:
            raise CourierPayloadExceededError(
                f"Courier capacity exceeded. Available: {courier.max_capacity_kg - courier.current_payload_kg}kg."
            )

        courier.current_payload_kg += required_payload
        package.assigned_courier_id = courier.id
        package.stage = ShipmentStage.DISPATCHED
        package.tracking_number = f"EXP-{package.id.upper()}"
        self.packages[package.id] = package

    def record_delivery_attempt(self, package_id: str, success: bool, reason: str = "") -> None:
        pkg = self.packages.get(package_id)
        if not pkg:
            raise ValidationError("Package not found.")

        if pkg.stage not in {ShipmentStage.DISPATCHED, ShipmentStage.OUT_FOR_DELIVERY}:
            raise InvalidTransitStateError(f"Cannot record attempt in current state: {pkg.stage.value}.")

        log_entry = DeliveryAttemptLog(timestamp=datetime.utcnow(), success=success, failure_reason=reason)
        pkg.delivery_attempts.append(log_entry)

        if success:
            pkg.stage = ShipmentStage.DELIVERED
            # Relieve courier payload
            if pkg.assigned_courier_id in self.couriers:
                self.couriers[pkg.assigned_courier_id].current_payload_kg -= pkg.dimensions.chargeable_weight_kg
        else:
            failed_count = sum(1 for a in pkg.delivery_attempts if not a.success)
            if failed_count >= self.MAX_ATTEMPTS_PERMITTED:
                pkg.stage = ShipmentStage.RETURNED_TO_SENDER
                raise MaxDeliveryAttemptsReachedError("Package failed 3 delivery attempts and must return to sender.")
            else:
                pkg.stage = ShipmentStage.OUT_FOR_DELIVERY
