BEGIN;

ALTER TABLE public.rentals
    ADD COLUMN created_at TIMESTAMPTZ;

ALTER TABLE public.rentals
    ALTER COLUMN created_at SET DEFAULT now();

COMMIT;