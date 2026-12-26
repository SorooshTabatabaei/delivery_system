import pytest
from models import CourierVehicle, VehicleType, FreightPackage, PackageDimensions

@pytest.fixture
def motorcycle_courier():
    return CourierVehicle(courier_name="Hassan", vehicle_type=VehicleType.MOTORCYCLE)

@pytest.fixture
def heavy_van_courier():
    return CourierVehicle(courier_name="Reza", vehicle_type=VehicleType.VAN)

@pytest.fixture
def standard_box():
    return PackageDimensions(length_cm=30, width_cm=20, height_cm=15, actual_weight_kg=2.0)
