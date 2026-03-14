CREATE TABLE IF NOT EXISTS cap_alerts (
    identifier TEXT PRIMARY KEY,
    sent TEXT,
    onset TEXT,
    expires TEXT,
    event TEXT,
    headline TEXT,
    description TEXT,
    instruction TEXT,
    areas TEXT,
    polygons TEXT,
    cap_url TEXT,
    raw_xml TEXT,
    ba_region TEXT,
    ba_partidos TEXT,
    ba_localidades TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cap_alerts_sent ON cap_alerts(sent DESC);
CREATE INDEX IF NOT EXISTS idx_cap_alerts_expires ON cap_alerts(expires);
CREATE INDEX IF NOT EXISTS idx_cap_alerts_ba_region ON cap_alerts(ba_region);

CREATE TABLE IF NOT EXISTS cap_alert_partidos (
    identifier TEXT NOT NULL,
    partido TEXT NOT NULL,
    partido_normalized TEXT NOT NULL,
    PRIMARY KEY (identifier, partido),
    FOREIGN KEY (identifier) REFERENCES cap_alerts(identifier) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cap_alert_partidos_normalized
    ON cap_alert_partidos(partido_normalized);

CREATE TABLE IF NOT EXISTS cap_alert_localidades (
    identifier TEXT NOT NULL,
    localidad TEXT NOT NULL,
    localidad_normalized TEXT NOT NULL,
    PRIMARY KEY (identifier, localidad),
    FOREIGN KEY (identifier) REFERENCES cap_alerts(identifier) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cap_alert_localidades_normalized
    ON cap_alert_localidades(localidad_normalized);
