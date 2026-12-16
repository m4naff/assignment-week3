CREATE TABLE dim_branch (
    branch_name VARCHAR PRIMARY KEY
);

CREATE TABLE dim_date (
    date_key DATE PRIMARY KEY,
    month_start DATE NOT NULL
);

CREATE TABLE dim_item (
    item_id INTEGER PRIMARY KEY,
    title VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    price DECIMAL(10, 2) NOT NULL CHECK (price > 0)
);

CREATE TABLE dim_person (
    person_sk BIGINT PRIMARY KEY,
    person_id INTEGER NOT NULL,
    name VARCHAR NOT NULL,
    home_branch VARCHAR NOT NULL REFERENCES dim_branch(branch_name),
    plan VARCHAR NOT NULL CHECK (plan IN ('standart', 'premium')),
    valid_from DATE NOT NULL,
    valid_to DATE,
    UNIQUE (person_id, valid_from),
    CHECK (valid_to IS NULL OR valid_from < valid_to)
);

CREATE TABLE fact_event (
    event_id INTEGER PRIMARY KEY,
    person_sk BIGINT NOT NULL REFERENCES dim_person(person_sk),
    item_id INTEGER NOT NULL REFERENCES dim_item(item_id),
    event_branch VARCHAR NOT NULL REFERENCES dim_branch(branch_name),
    date_key DATE NOT NULL REFERENCES dim_date(date_key),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10, 2) NOT NULL CHECK (unit_price > 0)
);
