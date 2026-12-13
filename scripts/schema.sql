-- VentureTable Database Schema
-- This is the contract. Any database implementation must match these tables and columns.

-- Users table
CREATE TABLE IF NOT EXISTS "User" (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Ventures table
CREATE TABLE IF NOT EXISTS "Venture" (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES "User"(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    budget INTEGER NOT NULL,
    target_customers TEXT NOT NULL,
    seats INTEGER NOT NULL,
    preferred_boroughs TEXT NOT NULL,  -- JSON array of borough names
    location_type TEXT NOT NULL,       -- 'zip', 'borough', 'point'
    location_value TEXT NOT NULL,      -- ZIP code, borough name, or 'lat,lon'
    radius_meters INTEGER,             -- only for point location_type
    address TEXT,                      -- free-text address for display/geocoding
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Business Plans table
CREATE TABLE IF NOT EXISTS "BusinessPlan" (
    id TEXT PRIMARY KEY,
    venture_id TEXT NOT NULL REFERENCES "Venture"(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending',  -- 'pending', 'running', 'completed', 'failed'
    job_id TEXT,                             -- for async job tracking
    sections_json TEXT,                      -- JSON of plan sections with figures
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

-- Citations table (linked to plan sections)
CREATE TABLE IF NOT EXISTS "Citation" (
    id TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL REFERENCES "BusinessPlan"(id) ON DELETE CASCADE,
    section TEXT NOT NULL,           -- 'concept', 'market', 'location', 'menu', 'costs', 'risks'
    source TEXT NOT NULL,            -- e.g., 'NYC DOHMH Inspections', 'US Census ACS 5-year 2023'
    as_of_date DATE NOT NULL,        -- date the data was current as of
    url TEXT                         -- optional source URL
);

-- Competitors table (NYC restaurant inspections, deduplicated by camis)
CREATE TABLE IF NOT EXISTS "Competitor" (
    camis TEXT PRIMARY KEY,
    dba TEXT NOT NULL,               -- doing business as name
    cuisine TEXT NOT NULL,           -- cuisine description
    borough TEXT NOT NULL,           -- borough name
    zipcode TEXT,                    -- ZIP code
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    grade TEXT,                      -- 'A', 'B', 'C', 'P', 'Z', or NULL
    score INTEGER,                   -- inspection score
    inspection_date DATE,            -- latest inspection date
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Area Statistics table (ZIP-level aggregates)
CREATE TABLE IF NOT EXISTS "AreaStats" (
    zipcode TEXT PRIMARY KEY,
    median_income INTEGER NOT NULL,  -- USD, from US Census ACS 5-year
    population INTEGER NOT NULL,     -- from US Census ACS 5-year
    borough TEXT NOT NULL,
    competitor_count_by_cuisine TEXT NOT NULL,  -- JSON: {"Italian": 12, "Chinese": 8, ...}
    as_of_date DATE NOT NULL,        -- date the income/population data is current as of
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Cost Bands table (assumptions per borough, editable by user)
CREATE TABLE IF NOT EXISTS "CostBand" (
    borough TEXT PRIMARY KEY,
    rent_min INTEGER NOT NULL,       -- monthly rent USD
    rent_max INTEGER NOT NULL,
    equipment_min INTEGER NOT NULL,  -- one-time equipment cost USD
    equipment_max INTEGER NOT NULL,
    staff_min INTEGER NOT NULL,      -- monthly staff cost USD
    staff_max INTEGER NOT NULL,
    source TEXT NOT NULL DEFAULT 'assumption',
    as_of_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_venture_user ON "Venture"(user_id);
CREATE INDEX IF NOT EXISTS idx_competitor_cuisine ON "Competitor"(cuisine);
CREATE INDEX IF NOT EXISTS idx_competitor_borough ON "Competitor"(borough);
CREATE INDEX IF NOT EXISTS idx_competitor_zipcode ON "Competitor"(zipcode);
CREATE INDEX IF NOT EXISTS idx_competitor_coords ON "Competitor"(latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_areastats_borough ON "AreaStats"(borough);
CREATE INDEX IF NOT EXISTS idx_businessplan_venture ON "BusinessPlan"(venture_id);
CREATE INDEX IF NOT EXISTS idx_citation_plan ON "Citation"(plan_id);