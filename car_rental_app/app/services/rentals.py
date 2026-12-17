from psycopg.errors import RaiseException

from ..database import connection
from ..errors import OperationConflict, OperationInputError, RecordNotFound
from ..repositories import rentals
from ..schemas.rentals import RentalActivated, RentalCreate, RentalCreated, ReturnCreate, ReturnRegistered


def create_rental(body: RentalCreate) -> RentalCreated:
    with connection() as conn:
        rental_id = rentals.create_rental(conn, body.client_id, body.car_ids, body.start_date, body.end_date)
        return RentalCreated(rental_id=rental_id)


def activate_rental(rental_id: int) -> RentalActivated:
    with connection() as conn:
        rentals.activate_rental(conn, rental_id)
        return RentalActivated.model_validate(rentals.get_rental_status(conn, rental_id))


def register_return(rental_car_id: int, body: ReturnCreate) -> ReturnRegistered:
    try:
        with connection() as conn:
            car_id = rentals.register_return(conn, rental_car_id, body.actual_return_date, body.has_damage)
            return ReturnRegistered(rental_car_id=rental_car_id, car_id=car_id)
    except RaiseException as exc:
        # Функция и триггер используют P0001 для нескольких разных причин отказа.
        message = exc.diag.message_primary or ""
        print("REGISTER_RETURN ERROR:", repr(message))
        if message == f"Позиция аренды {rental_car_id} не найдена.":
            raise RecordNotFound("Позиция аренды не найдена.") from exc
        if message.startswith("Возврат возможен только для действующей аренды."):
            raise OperationConflict("Возврат возможен только для действующей аренды.") from exc
        if message.startswith("Дата возврата (") and message.endswith("не может быть раньше начала аренды"):
            raise OperationInputError("Дата возврата не может быть раньше начала аренды.") from exc
        raise
