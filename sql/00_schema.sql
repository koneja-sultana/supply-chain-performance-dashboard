-- Star schema for the supply chain dashboard. Snowflake-compatible DDL.
-- The same file is executed by scripts/02_clean.py against DuckDB.
-- PRIMARY KEY / FOREIGN KEY are informational in Snowflake (not enforced).

CREATE OR REPLACE TABLE dim_date (
    date_key      INTEGER       NOT NULL PRIMARY KEY,  -- yyyymmdd
    full_date     DATE          NOT NULL,
    year          SMALLINT      NOT NULL,
    quarter       SMALLINT      NOT NULL,
    month_num     SMALLINT      NOT NULL,
    month_start   DATE          NOT NULL,
    month_label   VARCHAR(7)    NOT NULL,              -- yyyy-mm
    day_of_week   SMALLINT      NOT NULL               -- 1 = Monday
);

CREATE OR REPLACE TABLE dim_customer_geo (
    geo_key       INTEGER       NOT NULL PRIMARY KEY,
    market        VARCHAR(30)   NOT NULL,
    region        VARCHAR(40)   NOT NULL,
    country       VARCHAR(60),
    state         VARCHAR(80),
    city          VARCHAR(80)
);

CREATE OR REPLACE TABLE dim_product (
    product_key      INTEGER       NOT NULL PRIMARY KEY,  -- source Product Card Id
    product_name     VARCHAR(200),
    category_id      INTEGER,
    category_name    VARCHAR(100),
    department_id    INTEGER,
    department_name  VARCHAR(100)
);

CREATE OR REPLACE TABLE dim_shipping (
    shipping_key  INTEGER       NOT NULL PRIMARY KEY,
    shipping_mode VARCHAR(30)   NOT NULL,
    mode_rank     SMALLINT      NOT NULL               -- 1 = fastest promised
);

CREATE OR REPLACE TABLE fact_order_items (
    order_item_id     INTEGER       NOT NULL PRIMARY KEY,
    order_id          INTEGER       NOT NULL,
    date_key          INTEGER       NOT NULL REFERENCES dim_date (date_key),
    product_key       INTEGER       NOT NULL REFERENCES dim_product (product_key),
    geo_key           INTEGER       NOT NULL REFERENCES dim_customer_geo (geo_key),
    shipping_key      INTEGER       NOT NULL REFERENCES dim_shipping (shipping_key),
    order_month       DATE          NOT NULL,
    order_status      VARCHAR(20)   NOT NULL,            -- 'EXCLUDED' = cancelled/held
    is_excluded       SMALLINT      NOT NULL,            -- 1 = cancelled/held, left out of KPIs
    quantity          SMALLINT      NOT NULL,
    unit_price        DECIMAL(10,2) NOT NULL,
    discount_amount   DECIMAL(10,2) NOT NULL,
    discount_rate     DECIMAL(5,2)  NOT NULL,
    sales             DECIMAL(12,2) NOT NULL,            -- list price x quantity
    item_total        DECIMAL(12,2) NOT NULL,            -- after discount
    profit            DECIMAL(12,2) NOT NULL,
    scheduled_days    SMALLINT      NOT NULL,
    real_days         SMALLINT      NOT NULL,
    delay_days        SMALLINT      NOT NULL,            -- real - scheduled
    is_late           SMALLINT      NOT NULL             -- 1 if delay_days > 0
);
