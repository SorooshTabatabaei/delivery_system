from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from typing import List, Optional
import uuid

class VehicleType(Enum):
    MOTORCYCLE = "motorcycle"        # Max 25kg
    VAN = "van"                      # Max 400kg
    REFRIGERATED_VAN = "refrigerated_van"  # Max 800kg
    TRUCK = "truck"                  # Max 3000kg

class ShipmentStage(Enum):
    CREATED = "created"
    DISPATCHED = "dispatched"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    RETURNED_TO_SENDER = "returned_to_sender"

@dataclass
class CourierVehicle:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    courier_name: str = ""
    vehicle_type: VehicleType = VehicleType.MOTORCYCLE
    current_payload_kg: float = 0.0

    @property
    def max_capacity_kg(self) -> float:
        if self.vehicle_type == VehicleType.MOTORCYCLE:
            return 25.0
        elif self.vehicle_type == VehicleType.VAN:
            return 400.0
        elif self.vehicle_type == VehicleType.REFRIGERATED_VAN:
            return 800.0
        return 3000.0

@dataclass
class PackageDimensions:
    length_cm: float
    width_cm: float
    height_cm: float
    actual_weight_kg: float

    @property
    def volumetric_weight_kg(self) -> float:
        # Standard air & express freight divisor is 5000
        return round((self.length_cm * self.width_cm * self.height_cm) / 5000.0, 2)

    @property
    def chargeable_weight_kg(self) -> float:
        return max(self.actual_weight_kg, self.volumetric_weight_kg)

@dataclass
class DeliveryAttemptLog:
    timestamp: datetime
    success: bool
    failure_reason: str = ""

@dataclass
class FreightPackage:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    tracking_number: str = ""
    recipient_address: str = ""
    dimensions: PackageDimensions = field(default_factory=lambda: PackageDimensions(10, 10, 10, 1.0))
    cash_on_delivery_amount: float = 0.0
    stage: ShipmentStage = ShipmentStage.CREATED
    assigned_courier_id: Optional[str] = None
    delivery_attempts: List[DeliveryAttemptLog] = field(default_factory=list)
