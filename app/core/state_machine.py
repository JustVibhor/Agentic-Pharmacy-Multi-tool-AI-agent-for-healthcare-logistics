"""
Order State Machine
===================
All order state transitions are deterministic – no AI involved.
"""
from enum import Enum


class OrderStatus(str, Enum):
    INIT = "INIT"
    MEDICINE_CAPTURED = "MEDICINE_CAPTURED"
    CHECK_INVENTORY = "CHECK_INVENTORY"
    WAITING_FOR_PRESCRIPTION = "WAITING_FOR_PRESCRIPTION"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    APPROVED = "APPROVED"
    COLLECT_ADDRESS = "COLLECT_ADDRESS"
    COLLECT_PAYMENT = "COLLECT_PAYMENT"
    CONFIRMED = "CONFIRMED"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class OrderEvent(str, Enum):
    MEDICINE_INPUT = "MEDICINE_INPUT"           # User typed a medicine name
    INVENTORY_OK = "INVENTORY_OK"               # Medicine in stock, no Rx needed
    PRESCRIPTION_REQUIRED = "PRESCRIPTION_REQUIRED"  # Medicine needs prescription
    PRESCRIPTION_UPLOADED = "PRESCRIPTION_UPLOADED"  # User sent prescription image
    PHARMACIST_APPROVED = "PHARMACIST_APPROVED" # Pharmacist approved via admin
    PHARMACIST_REJECTED = "PHARMACIST_REJECTED" # Pharmacist rejected via admin
    ADDRESS_PROVIDED = "ADDRESS_PROVIDED"       # User provided delivery address
    PAYMENT_PROVIDED = "PAYMENT_PROVIDED"       # User confirmed payment mode
    ORDER_DISPATCHED = "ORDER_DISPATCHED"       # Pharmacy marks dispatched
    ORDER_DELIVERED = "ORDER_DELIVERED"         # Pharmacy marks delivered
    CANCEL = "CANCEL"                           # User or system cancels


# Transition table: (current_state, event) → next_state
_TRANSITIONS: dict[tuple[OrderStatus, OrderEvent], OrderStatus] = {
    (OrderStatus.INIT, OrderEvent.MEDICINE_INPUT): OrderStatus.MEDICINE_CAPTURED,

    (OrderStatus.MEDICINE_CAPTURED, OrderEvent.INVENTORY_OK): OrderStatus.CHECK_INVENTORY,
    (OrderStatus.MEDICINE_CAPTURED, OrderEvent.PRESCRIPTION_REQUIRED): OrderStatus.CHECK_INVENTORY,

    (OrderStatus.CHECK_INVENTORY, OrderEvent.INVENTORY_OK): OrderStatus.COLLECT_ADDRESS,
    (OrderStatus.CHECK_INVENTORY, OrderEvent.PRESCRIPTION_REQUIRED): OrderStatus.WAITING_FOR_PRESCRIPTION,

    (OrderStatus.WAITING_FOR_PRESCRIPTION, OrderEvent.PRESCRIPTION_UPLOADED): OrderStatus.WAITING_FOR_APPROVAL,

    (OrderStatus.WAITING_FOR_APPROVAL, OrderEvent.PHARMACIST_APPROVED): OrderStatus.APPROVED,
    (OrderStatus.WAITING_FOR_APPROVAL, OrderEvent.PHARMACIST_REJECTED): OrderStatus.REJECTED,

    (OrderStatus.APPROVED, OrderEvent.ADDRESS_PROVIDED): OrderStatus.COLLECT_ADDRESS,

    (OrderStatus.COLLECT_ADDRESS, OrderEvent.ADDRESS_PROVIDED): OrderStatus.COLLECT_PAYMENT,

    (OrderStatus.COLLECT_PAYMENT, OrderEvent.PAYMENT_PROVIDED): OrderStatus.CONFIRMED,

    (OrderStatus.CONFIRMED, OrderEvent.ORDER_DISPATCHED): OrderStatus.OUT_FOR_DELIVERY,

    (OrderStatus.OUT_FOR_DELIVERY, OrderEvent.ORDER_DELIVERED): OrderStatus.DELIVERED,
}

# States that can be cancelled by the user
_CANCELLABLE_STATES = {
    OrderStatus.INIT,
    OrderStatus.MEDICINE_CAPTURED,
    OrderStatus.CHECK_INVENTORY,
    OrderStatus.WAITING_FOR_PRESCRIPTION,
    OrderStatus.COLLECT_ADDRESS,
    OrderStatus.COLLECT_PAYMENT,
}


def transition(current: OrderStatus, event: OrderEvent) -> OrderStatus:
    """
    Returns the next state given the current state and an event.
    Raises ValueError if the transition is not valid.
    """
    if event == OrderEvent.CANCEL:
        if current in _CANCELLABLE_STATES:
            return OrderStatus.CANCELLED
        raise ValueError(f"Cannot cancel order in state '{current}'")

    key = (current, event)
    if key not in _TRANSITIONS:
        raise ValueError(
            f"Invalid transition: state='{current}' + event='{event}'"
        )
    return _TRANSITIONS[key]


def is_terminal(state: OrderStatus) -> bool:
    """Returns True if the order has reached a terminal state."""
    return state in {
        OrderStatus.DELIVERED,
        OrderStatus.REJECTED,
        OrderStatus.CANCELLED,
    }
