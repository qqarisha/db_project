-- 4.2
-- мы не можем добавить в таблицу rental_returs фактическую дату возврата раньше, чем дата начала ареды в rental_cars
CREATE FUNCTION check_return_date_after_start()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.actual_return_date < (
        SELECT start_date
        FROM rental_cars
        WHERE rental_car_id = NEW.rental_car_id
    ) THEN RAISE EXCEPTION 'Дата возврата (%) не может быть раньше начала аренды', NEW.actual_return_date;
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_check_return_date_after_start
BEFORE INSERT OR UPDATE OF rental_car_id, actual_return_date
ON rental_returns
FOR EACH ROW
EXECUTE FUNCTION check_return_date_after_start();

-- мы не можем обновить start_end в rental_cars если есть запись в rental_return
CREATE FUNCTION prevent_start_date_change_after_return()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.start_date IS DISTINCT FROM OLD.start_date
       AND EXISTS (
           SELECT 1
           FROM rental_returns
           WHERE rental_car_id = NEW.rental_car_id
       ) THEN
        RAISE EXCEPTION 'Нельзя изменить start_date для rental_car_id %, так как возврат уже зафиксирован',
            NEW.rental_car_id;
    END IF;

    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_prevent_start_date_change_after_return
BEFORE UPDATE OF start_date
ON rental_cars
FOR EACH ROW
EXECUTE FUNCTION prevent_start_date_change_after_return();


-- автоматизирующий тригер. если в rental_cars не осталось записей с rental_id (из таблицы rental), то он сам обновляет статус в rental
-- внутренний проверяет остались ли строки в таблице rental_cars у которых нет в rental_return (то есть невозвращенные машины), если таких нет
-- то мы меняем в rental на comleted. иначе ничего не делаем
CREATE FUNCTION auto_complete_rental_when_all_returned()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_rental_id INTEGER;
BEGIN
    SELECT rental_id
    INTO v_rental_id
    FROM rental_cars
    WHERE rental_car_id = NEW.rental_car_id;

    IF NOT EXISTS (
        SELECT 1
        FROM rental_cars rc
        WHERE rc.rental_id = v_rental_id
          AND NOT EXISTS (
              SELECT 1
              FROM rental_returns rr
              WHERE rr.rental_car_id = rc.rental_car_id
          )
    ) THEN
        UPDATE rentals
        SET status = 'completed'
        WHERE rental_id = v_rental_id
          AND status = 'active';
    END IF;

    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_auto_complete_rental_when_all_returned
AFTER INSERT ON rental_returns
FOR EACH ROW
EXECUTE FUNCTION auto_complete_rental_when_all_returned();


-- 4.3 журнал аудита с таблицами cars rentals и rental_returns
CREATE TABLE audit_log (
    audit_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    old_data JSON,
    new_data JSON
);

CREATE FUNCTION log_entity_changes()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log (table_name, operation, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, NULL, to_json(NEW));
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log (table_name, operation, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, to_json(OLD), to_json(NEW));
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log (table_name, operation, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, to_json(OLD), NULL);
        RETURN OLD;
    END IF;

    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_audit_cars
AFTER INSERT OR UPDATE OR DELETE
ON cars
FOR EACH ROW
EXECUTE FUNCTION log_entity_changes();

CREATE TRIGGER trg_audit_rentals
AFTER INSERT OR UPDATE OR DELETE
ON rentals
FOR EACH ROW
EXECUTE FUNCTION log_entity_changes();

CREATE TRIGGER trg_audit_rental_returns
AFTER INSERT OR UPDATE OR DELETE
ON rental_returns
FOR EACH ROW
EXECUTE FUNCTION log_entity_changes();