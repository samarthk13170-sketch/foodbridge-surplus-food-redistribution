-- =============================================================================
-- FoodBridge - PostgreSQL schema (Supabase PostgreSQL / Neon PostgreSQL)
-- =============================================================================
-- Safe to run more than once. Tables use IF NOT EXISTS. Functions use
-- CREATE OR REPLACE. Triggers are dropped and recreated.
--
-- Run from the project root with:
--     python database/init_db.py
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- Helper: set updated_at automatically on every UPDATE
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- -----------------------------------------------------------------------------
-- 1. users
--    One row for every donor, NGO and administrator account.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT users_role_check CHECK (role IN ('donor', 'ngo', 'admin')),
    CONSTRAINT users_email_format_check CHECK (
        email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'
    )
);

-- Case-insensitive unique email.
CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email_lower ON users (LOWER(email));
CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);

-- -----------------------------------------------------------------------------
-- 2. donor_profiles
--    Extra profile data for users with role = 'donor'.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS donor_profiles (
    user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    organization_name VARCHAR(200) NOT NULL,
    donor_type VARCHAR(30) NOT NULL DEFAULT 'other',
    contact_person VARCHAR(150),
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    pincode VARCHAR(10),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT donor_profiles_type_check CHECK (
        donor_type IN (
            'restaurant', 'hotel', 'event_organizer', 'canteen',
            'bakery', 'grocery', 'household', 'other'
        )
    ),
    CONSTRAINT donor_profiles_latitude_check CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT donor_profiles_longitude_check CHECK (longitude BETWEEN -180 AND 180)
);

CREATE INDEX IF NOT EXISTS idx_donor_profiles_city ON donor_profiles (city);

-- -----------------------------------------------------------------------------
-- 3. ngo_profiles
--    Extra profile data for users with role = 'ngo'.
--    Capacity is measured in meal portions per day.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ngo_profiles (
    user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    organization_name VARCHAR(200) NOT NULL,
    registration_number VARCHAR(100) NOT NULL,
    contact_person VARCHAR(150),
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    pincode VARCHAR(10),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    service_area_km NUMERIC(6, 2) NOT NULL DEFAULT 20.00,
    daily_capacity_portions NUMERIC(10, 2) NOT NULL,
    is_accepting BOOLEAN NOT NULL DEFAULT TRUE,
    verification_status VARCHAR(20) NOT NULL DEFAULT 'pending',
    verification_details TEXT,
    verification_notes TEXT,
    verified_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ngo_profiles_registration_number_key UNIQUE (registration_number),
    CONSTRAINT ngo_profiles_verification_status_check CHECK (
        verification_status IN ('pending', 'verified', 'rejected')
    ),
    CONSTRAINT ngo_profiles_service_area_check CHECK (
        service_area_km > 0 AND service_area_km <= 200
    ),
    CONSTRAINT ngo_profiles_capacity_check CHECK (daily_capacity_portions > 0),
    CONSTRAINT ngo_profiles_latitude_check CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT ngo_profiles_longitude_check CHECK (longitude BETWEEN -180 AND 180)
);

CREATE INDEX IF NOT EXISTS idx_ngo_profiles_city ON ngo_profiles (city);
CREATE INDEX IF NOT EXISTS idx_ngo_profiles_verification
    ON ngo_profiles (verification_status, is_accepting);

-- -----------------------------------------------------------------------------
-- 4. donations
--    quantity_total     = quantity listed by the donor (never reduced)
--    quantity_remaining = quantity still free for new allocations
--    portions_total     = estimated meal portions (used for NGO capacity math)
--    image_data         = optional compressed image, max 512000 bytes
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS donations (
    id BIGSERIAL PRIMARY KEY,
    donor_id BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    food_name VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(30) NOT NULL,
    food_type VARCHAR(15) NOT NULL,
    quantity_total NUMERIC(10, 2) NOT NULL,
    quantity_remaining NUMERIC(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL DEFAULT 'portions',
    portions_total NUMERIC(10, 2) NOT NULL,
    preparation_time TIMESTAMPTZ NOT NULL,
    last_consumption_time TIMESTAMPTZ NOT NULL,
    pickup_address TEXT NOT NULL,
    pickup_latitude DOUBLE PRECISION NOT NULL,
    pickup_longitude DOUBLE PRECISION NOT NULL,
    contact_name VARCHAR(150),
    contact_phone VARCHAR(20),
    storage_instructions TEXT NOT NULL,
    handling_instructions TEXT NOT NULL,
    image_data BYTEA,
    image_mime_type VARCHAR(50),
    image_original_name VARCHAR(255),
    status VARCHAR(25) NOT NULL DEFAULT 'available',
    cancellation_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT donations_category_check CHECK (
        category IN (
            'cooked_meals', 'bakery', 'fruits_vegetables', 'dairy',
            'packaged_food', 'beverages', 'other'
        )
    ),
    CONSTRAINT donations_food_type_check CHECK (
        food_type IN ('vegetarian', 'non_vegetarian')
    ),
    CONSTRAINT donations_unit_check CHECK (
        unit IN ('portions', 'kg', 'litres', 'packets', 'boxes', 'other')
    ),
    CONSTRAINT donations_status_check CHECK (
        status IN (
            'available', 'partially_allocated', 'fully_allocated',
            'distributed', 'expired', 'cancelled'
        )
    ),
    CONSTRAINT donations_quantity_check CHECK (
        quantity_total > 0
        AND quantity_remaining >= 0
        AND quantity_remaining <= quantity_total
    ),
    CONSTRAINT donations_portions_check CHECK (portions_total > 0),
    CONSTRAINT donations_portions_unit_check CHECK (
        unit <> 'portions' OR portions_total = quantity_total
    ),
    CONSTRAINT donations_time_check CHECK (
        last_consumption_time > preparation_time
    ),
    CONSTRAINT donations_pickup_latitude_check CHECK (
        pickup_latitude BETWEEN -90 AND 90
    ),
    CONSTRAINT donations_pickup_longitude_check CHECK (
        pickup_longitude BETWEEN -180 AND 180
    ),
    CONSTRAINT donations_image_size_check CHECK (
        image_data IS NULL OR octet_length(image_data) <= 512000
    ),
    CONSTRAINT donations_image_mime_check CHECK (
        image_data IS NULL
        OR image_mime_type IN ('image/jpeg', 'image/png', 'image/webp')
    )
);

CREATE INDEX IF NOT EXISTS idx_donations_donor ON donations (donor_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_donations_status_expiry ON donations (status, last_consumption_time);
CREATE INDEX IF NOT EXISTS idx_donations_category ON donations (category);
CREATE INDEX IF NOT EXISTS idx_donations_created_at ON donations (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_donations_open
    ON donations (last_consumption_time)
    WHERE status IN ('available', 'partially_allocated');

-- -----------------------------------------------------------------------------
-- 5. allocations
--    One row = one NGO accepting part (or all) of one donation.
--    quantity  = amount in the donation's unit
--    portions  = estimated meal portions for this allocation (snapshot)
--    Active statuses that hold quantity:
--        accepted, pickup_scheduled, collected, distributed
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS allocations (
    id BIGSERIAL PRIMARY KEY,
    donation_id BIGINT NOT NULL REFERENCES donations(id) ON DELETE RESTRICT,
    ngo_id BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    quantity NUMERIC(10, 2) NOT NULL,
    portions NUMERIC(10, 2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'accepted',
    pickup_scheduled_at TIMESTAMPTZ,
    pickup_completed_at TIMESTAMPTZ,
    distributed_at TIMESTAMPTZ,
    accepted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    cancelled_at TIMESTAMPTZ,
    cancellation_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT allocations_quantity_check CHECK (quantity > 0),
    CONSTRAINT allocations_portions_check CHECK (portions > 0),
    CONSTRAINT allocations_status_check CHECK (
        status IN (
            'accepted', 'pickup_scheduled', 'collected',
            'distributed', 'cancelled', 'expired'
        )
    ),
    CONSTRAINT allocations_schedule_time_check CHECK (
        status <> 'pickup_scheduled' OR pickup_scheduled_at IS NOT NULL
    ),
    CONSTRAINT allocations_pickup_time_check CHECK (
        status NOT IN ('collected', 'distributed') OR pickup_completed_at IS NOT NULL
    ),
    CONSTRAINT allocations_distribution_time_check CHECK (
        status <> 'distributed' OR distributed_at IS NOT NULL
    )
);

CREATE INDEX IF NOT EXISTS idx_allocations_donation ON allocations (donation_id);
CREATE INDEX IF NOT EXISTS idx_allocations_ngo_status ON allocations (ngo_id, status);

-- One NGO can have only one active claim on the same donation at a time.
CREATE UNIQUE INDEX IF NOT EXISTS ux_allocations_active_donation_ngo
    ON allocations (donation_id, ngo_id)
    WHERE status IN ('accepted', 'pickup_scheduled', 'collected');

-- Backstop against over-allocation. The application also locks the donation
-- row and checks quantity_remaining inside a transaction before inserting.
CREATE OR REPLACE FUNCTION check_allocation_within_donation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_quantity_total NUMERIC(10, 2);
    v_allocated NUMERIC(10, 2);
BEGIN
    IF NEW.status IN ('accepted', 'pickup_scheduled', 'collected', 'distributed') THEN
        -- Lock the donation row so two concurrent allocations cannot both pass.
        SELECT quantity_total
          INTO v_quantity_total
          FROM donations
         WHERE id = NEW.donation_id
           FOR UPDATE;

        SELECT COALESCE(SUM(quantity), 0)
          INTO v_allocated
          FROM allocations
         WHERE donation_id = NEW.donation_id
           AND status IN ('accepted', 'pickup_scheduled', 'collected', 'distributed')
           AND id <> NEW.id;

        IF v_allocated + NEW.quantity > v_quantity_total THEN
            RAISE EXCEPTION
                'Allocation exceeds donation quantity: % requested, % already allocated, % total',
                NEW.quantity, v_allocated, v_quantity_total
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_allocations_within_donation ON allocations;
CREATE TRIGGER trg_allocations_within_donation
    BEFORE INSERT OR UPDATE ON allocations
    FOR EACH ROW
    EXECUTE FUNCTION check_allocation_within_donation();

-- -----------------------------------------------------------------------------
-- 6. donation_rejections
--    An NGO can decline a donation. Rejected donations are hidden from that
--    NGO's recommendations. Accepting creates a row in allocations instead.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS donation_rejections (
    id BIGSERIAL PRIMARY KEY,
    donation_id BIGINT NOT NULL REFERENCES donations(id) ON DELETE CASCADE,
    ngo_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT donation_rejections_unique UNIQUE (donation_id, ngo_id)
);

CREATE INDEX IF NOT EXISTS idx_donation_rejections_ngo
    ON donation_rejections (ngo_id);

-- -----------------------------------------------------------------------------
-- 7. notifications
--    In-app notifications for one user.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    notification_type VARCHAR(30) NOT NULL DEFAULT 'info',
    donation_id BIGINT REFERENCES donations(id) ON DELETE SET NULL,
    allocation_id BIGINT REFERENCES allocations(id) ON DELETE SET NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT notifications_type_check CHECK (
        notification_type IN (
            'info', 'donation', 'allocation', 'pickup',
            'verification', 'expiry', 'system'
        )
    ),
    CONSTRAINT notifications_read_time_check CHECK (
        (is_read = FALSE AND read_at IS NULL)
        OR (is_read = TRUE AND read_at IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_notifications_user
    ON notifications (user_id, is_read, created_at DESC);

-- -----------------------------------------------------------------------------
-- 8. status_history
--    Audit trail for donation, allocation and verification changes.
--    changed_by = user who made the change (NULL for system changes)
--    user_id    = subject user for ngo_verification / user events
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS status_history (
    id BIGSERIAL PRIMARY KEY,
    entity_type VARCHAR(20) NOT NULL,
    donation_id BIGINT REFERENCES donations(id) ON DELETE CASCADE,
    allocation_id BIGINT REFERENCES allocations(id) ON DELETE CASCADE,
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE,
    previous_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    changed_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT status_history_entity_type_check CHECK (
        entity_type IN ('donation', 'allocation', 'ngo_verification', 'user')
    ),
    CONSTRAINT status_history_reference_check CHECK (
        (
            entity_type = 'donation'
            AND donation_id IS NOT NULL
            AND allocation_id IS NULL
            AND user_id IS NULL
        )
        OR (
            entity_type = 'allocation'
            AND allocation_id IS NOT NULL
            AND donation_id IS NULL
            AND user_id IS NULL
        )
        OR (
            entity_type IN ('ngo_verification', 'user')
            AND donation_id IS NULL
            AND allocation_id IS NULL
            AND user_id IS NOT NULL
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_status_history_donation
    ON status_history (donation_id, created_at DESC)
    WHERE donation_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_status_history_allocation
    ON status_history (allocation_id, created_at DESC)
    WHERE allocation_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_status_history_user
    ON status_history (user_id, created_at DESC)
    WHERE user_id IS NOT NULL;

-- -----------------------------------------------------------------------------
-- updated_at triggers
-- -----------------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_users_updated_at ON users;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_donor_profiles_updated_at ON donor_profiles;
CREATE TRIGGER trg_donor_profiles_updated_at
    BEFORE UPDATE ON donor_profiles
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_ngo_profiles_updated_at ON ngo_profiles;
CREATE TRIGGER trg_ngo_profiles_updated_at
    BEFORE UPDATE ON ngo_profiles
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_donations_updated_at ON donations;
CREATE TRIGGER trg_donations_updated_at
    BEFORE UPDATE ON donations
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_allocations_updated_at ON allocations;
CREATE TRIGGER trg_allocations_updated_at
    BEFORE UPDATE ON allocations
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

COMMIT;
