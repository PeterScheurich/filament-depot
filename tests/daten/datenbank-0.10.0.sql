-- Structure of the database of version 0.10.0, the first public beta
-- (2026-12-17). Built by starting a fresh installation of that version.
-- tests/test_migrationen.py raises it to the newest structure. Never
-- change this file; add one per release.

CREATE TABLE api_token (
	id INTEGER NOT NULL, 
	label VARCHAR(100) NOT NULL, 
	token_hash VARCHAR(200) NOT NULL, 
	schreibend BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	last_used_at DATETIME, 
	revoked_at DATETIME, 
	PRIMARY KEY (id)
);
CREATE TABLE app_settings (
	id INTEGER NOT NULL, 
	nfc_aktiv BOOLEAN NOT NULL, 
	etikettendruck_aktiv BOOLEAN NOT NULL, 
	katalog_aktiv BOOLEAN NOT NULL, 
	login_aktiv BOOLEAN NOT NULL, 
	qr_tag_ohne_anmeldung BOOLEAN NOT NULL, 
	mail_posteingang_aktiv BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE color_scheme (
	id INTEGER NOT NULL, 
	name VARCHAR(60) NOT NULL, 
	bg_hex VARCHAR(7) NOT NULL, 
	text_hex VARCHAR(7) NOT NULL, 
	accent_hex VARCHAR(7) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
CREATE TABLE filament_detail (
	product_id INTEGER NOT NULL, 
	material_id INTEGER NOT NULL, 
	diameter_mm DOUBLE NOT NULL, 
	net_weight_g INTEGER NOT NULL, 
	spool_type_id INTEGER, 
	extruder_temp_min_c DOUBLE, 
	extruder_temp_max_c DOUBLE, 
	bed_temp_min_c DOUBLE, 
	bed_temp_max_c DOUBLE, 
	print_speed_min_mms DOUBLE, 
	print_speed_max_mms DOUBLE, 
	druckparameter_quelle JSON NOT NULL, 
	PRIMARY KEY (product_id), 
	FOREIGN KEY(product_id) REFERENCES product (id), 
	FOREIGN KEY(material_id) REFERENCES material (id), 
	FOREIGN KEY(spool_type_id) REFERENCES spool_type (id)
);
CREATE TABLE inventory_check (
	id INTEGER NOT NULL, 
	location_id INTEGER NOT NULL, 
	storage_id INTEGER, 
	started_at DATETIME NOT NULL, 
	finished_at DATETIME, 
	expected_count INTEGER, 
	found_count INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(location_id) REFERENCES location (id), 
	FOREIGN KEY(storage_id) REFERENCES storage (id)
);
CREATE TABLE inventory_find (
	id INTEGER NOT NULL, 
	check_id INTEGER NOT NULL, 
	item_id INTEGER NOT NULL, 
	found_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(check_id) REFERENCES inventory_check (id), 
	FOREIGN KEY(item_id) REFERENCES item (id)
);
CREATE TABLE item (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	location_id INTEGER NOT NULL, 
	storage_id INTEGER, 
	status VARCHAR(8) NOT NULL, 
	supply_type VARCHAR(6) NOT NULL, 
	label_status VARCHAR(7) NOT NULL, 
	remaining_amount DOUBLE, 
	remaining_unit VARCHAR(10), 
	received_at DATETIME NOT NULL, 
	in_use_since DATETIME, 
	consumed_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES product (id), 
	FOREIGN KEY(location_id) REFERENCES location (id), 
	FOREIGN KEY(storage_id) REFERENCES storage (id)
);
CREATE TABLE item_event (
	id INTEGER NOT NULL, 
	item_id INTEGER NOT NULL, 
	at DATETIME NOT NULL, 
	kind VARCHAR(30) NOT NULL, 
	old_value VARCHAR(200), 
	new_value VARCHAR(200), 
	PRIMARY KEY (id), 
	FOREIGN KEY(item_id) REFERENCES item (id)
);
CREATE TABLE location (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	storage_enabled BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
CREATE TABLE mail_fund (
	id INTEGER NOT NULL, 
	regel_id INTEGER NOT NULL, 
	absender VARCHAR(300) NOT NULL, 
	betreff VARCHAR(300) NOT NULL, 
	datum DATETIME, 
	rohdaten BLOB NOT NULL, 
	connectors JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(regel_id) REFERENCES mail_regel (id)
);
CREATE TABLE mail_regel (
	id INTEGER NOT NULL, 
	mailbox_id INTEGER NOT NULL, 
	bezeichnung VARCHAR(100) NOT NULL, 
	absender_enthaelt VARCHAR(200), 
	betreff_enthaelt VARCHAR(200), 
	text_enthaelt VARCHAR(200), 
	connector VARCHAR(50) NOT NULL, 
	aktiv BOOLEAN NOT NULL, 
	zeitraum_tage INTEGER NOT NULL, 
	connectors JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(mailbox_id) REFERENCES mailbox (id)
);
CREATE TABLE mailbox (
	id INTEGER NOT NULL, 
	bezeichnung VARCHAR(100) NOT NULL, 
	imap_host VARCHAR(200) NOT NULL, 
	imap_port INTEGER NOT NULL, 
	benutzername VARCHAR(200) NOT NULL, 
	kennwort VARCHAR(200) NOT NULL, 
	ordner VARCHAR(100) NOT NULL, 
	zeitraum_tage INTEGER NOT NULL, 
	aktiv BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE manufacturer (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
CREATE TABLE material (
	id INTEGER NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	base_material_id INTEGER, 
	description TEXT, 
	source_url VARCHAR(500), 
	color_hex VARCHAR(7), 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(base_material_id) REFERENCES material (id)
);
CREATE TABLE modul_status (
	"key" VARCHAR NOT NULL, 
	aktiv BOOLEAN NOT NULL, 
	PRIMARY KEY ("key")
);
CREATE TABLE product (
	id INTEGER NOT NULL, 
	product_group_id INTEGER NOT NULL, 
	manufacturer_id INTEGER NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	color_name VARCHAR(100) NOT NULL, 
	color_hex VARCHAR(7), 
	image_url VARCHAR(500), 
	catalog_ref VARCHAR(100), 
	description TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_group_id) REFERENCES product_group (id), 
	FOREIGN KEY(manufacturer_id) REFERENCES manufacturer (id)
);
CREATE TABLE product_group (
	id INTEGER NOT NULL, 
	"key" VARCHAR(50) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE ("key")
);
CREATE TABLE product_link (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	label VARCHAR(100) NOT NULL, 
	url VARCHAR(500) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES product (id)
);
CREATE TABLE spool_type (
	id INTEGER NOT NULL, 
	label VARCHAR(100) NOT NULL, 
	empty_weight_g DOUBLE NOT NULL, 
	outer_diameter_mm DOUBLE, 
	height_mm DOUBLE, 
	hole_diameter_mm DOUBLE, 
	empty_weight_source VARCHAR(20), 
	PRIMARY KEY (id), 
	UNIQUE (label)
);
CREATE TABLE staging_entry (
	id INTEGER NOT NULL, 
	connector VARCHAR(50) NOT NULL, 
	source_ref VARCHAR(300) NOT NULL, 
	raw_label VARCHAR(300) NOT NULL, 
	payload JSON NOT NULL, 
	status VARCHAR(9) NOT NULL, 
	assigned_product_id INTEGER, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (connector, source_ref), 
	FOREIGN KEY(assigned_product_id) REFERENCES product (id)
);
CREATE TABLE stock_setting (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	location_id INTEGER NOT NULL, 
	minimum_stock INTEGER NOT NULL, 
	reorder_quantity INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (product_id, location_id), 
	FOREIGN KEY(product_id) REFERENCES product (id), 
	FOREIGN KEY(location_id) REFERENCES location (id)
);
CREATE TABLE storage (
	id INTEGER NOT NULL, 
	location_id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(location_id) REFERENCES location (id)
);
CREATE TABLE storage_material_default (
	id INTEGER NOT NULL, 
	location_id INTEGER NOT NULL, 
	material_id INTEGER NOT NULL, 
	storage_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (location_id, material_id), 
	FOREIGN KEY(location_id) REFERENCES location (id), 
	FOREIGN KEY(material_id) REFERENCES material (id), 
	FOREIGN KEY(storage_id) REFERENCES storage (id)
);
CREATE TABLE tag (
	id VARCHAR(64) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE tag_assignment (
	id INTEGER NOT NULL, 
	tag_id VARCHAR(64) NOT NULL, 
	item_id INTEGER NOT NULL, 
	assigned_at DATETIME NOT NULL, 
	unassigned_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tag_id) REFERENCES tag (id), 
	FOREIGN KEY(item_id) REFERENCES item (id)
);
CREATE TABLE user (
	id INTEGER NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	rolle VARCHAR(9) NOT NULL, 
	muss_passwort_aendern BOOLEAN NOT NULL, 
	aktiv BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);
CREATE TABLE user_session (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	token VARCHAR(64) NOT NULL, 
	created_at DATETIME NOT NULL, 
	last_used_at DATETIME NOT NULL, 
	user_agent VARCHAR(300), 
	revoked_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);
CREATE INDEX ix_item_event_item_id ON item_event (item_id);
CREATE UNIQUE INDEX ix_user_session_token ON user_session (token);
PRAGMA user_version = 1;
