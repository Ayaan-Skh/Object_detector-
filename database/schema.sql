BEGIN TRANSACTION;
CREATE TABLE detections (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name       TEXT    NOT NULL,
                    detected_at     TEXT    NOT NULL,
                    object_names    TEXT    NOT NULL,
                    object_counts   TEXT    NOT NULL,
                    total_objects   INTEGER NOT NULL,
                    unknown_objects INTEGER NOT NULL
                );
INSERT INTO "detections" VALUES(1,'smoke_test_image.jpg','2026-11-27 15:05:34','Person, Car, Bottle, Unknown','{"Person": 10, "Car": 5, "Bottle": 8, "Unknown": 2}',25,2);
INSERT INTO "detections" VALUES(2,'wp4866169-avengers-pc-wallpapers.jpg','2026-11-27 18:46:52','person, Unknown','{"person": 7, "Unknown": 1}',8,1);
INSERT INTO "detections" VALUES(3,'wp4866169-avengers-pc-wallpapers.jpg','2026-11-27 18:49:28','person, Unknown','{"person": 7, "Unknown": 1}',8,1);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('detections',3);
COMMIT;
