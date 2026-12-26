class DeliveryException(Exception):
    """Base domain exception for courier dispatch platform."""
    pass

class ValidationError(DeliveryException):
    pass

class CourierPayloadExceededError(DeliveryException):
    pass

class InvalidTransitStateError(DeliveryException):
    pass

class MaxDeliveryAttemptsReachedError(DeliveryException):
    pass
