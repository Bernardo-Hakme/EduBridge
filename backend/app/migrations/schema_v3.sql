-- EduBridge schema version 3, exactly as SQLModel created it before the
-- Django migration (PRAGMA user_version = 3). Applied by migration 0001.

CREATE TABLE cohort (
	id VARCHAR NOT NULL,
	name VARCHAR(120) NOT NULL,
	join_code VARCHAR(16) NOT NULL,
	region VARCHAR(2),
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_cohort_join_code ON cohort (join_code);

CREATE TABLE student (
	id VARCHAR NOT NULL,
	cohort_id VARCHAR NOT NULL,
	alias VARCHAR(40) NOT NULL,
	age_band INTEGER NOT NULL,
	ui_lang VARCHAR(8) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT ck_student_age_band CHECK (age_band BETWEEN 1 AND 5),
	FOREIGN KEY(cohort_id) REFERENCES cohort (id) ON DELETE CASCADE
);

CREATE INDEX ix_student_cohort_id ON student (cohort_id);

CREATE TABLE testsession (
	id VARCHAR NOT NULL,
	student_id VARCHAR NOT NULL,
	status VARCHAR NOT NULL,
	start_band INTEGER NOT NULL,
	ui_lang VARCHAR(8) NOT NULL,
	content_version VARCHAR NOT NULL,
	engine_version VARCHAR NOT NULL,
	current_item_id VARCHAR,
	option_order_json VARCHAR,
	question_count INTEGER NOT NULL,
	started_at DATETIME NOT NULL,
	finished_at DATETIME,
	result_json VARCHAR,
	PRIMARY KEY (id),
	CONSTRAINT ck_session_status CHECK (status IN ('in_progress', 'finished', 'abandoned')),
	FOREIGN KEY(student_id) REFERENCES student (id) ON DELETE CASCADE
);

CREATE INDEX ix_testsession_student_id ON testsession (student_id);

CREATE TABLE answer (
	id INTEGER NOT NULL,
	session_id VARCHAR NOT NULL,
	seq INTEGER NOT NULL,
	item_id VARCHAR NOT NULL,
	item_seed INTEGER,
	skill_id VARCHAR NOT NULL,
	chosen_option_id VARCHAR,
	numeric_answer VARCHAR,
	is_correct BOOLEAN NOT NULL,
	misconception_id VARCHAR,
	response_ms INTEGER,
	answered_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_answer_seq UNIQUE (session_id, seq),
	FOREIGN KEY(session_id) REFERENCES testsession (id) ON DELETE CASCADE
);

CREATE INDEX ix_answer_session_id ON answer (session_id);

CREATE TABLE skillstate (
	id INTEGER NOT NULL,
	session_id VARCHAR NOT NULL,
	skill_id VARCHAR NOT NULL,
	status VARCHAR NOT NULL,
	confidence FLOAT NOT NULL,
	n_items INTEGER NOT NULL,
	n_correct INTEGER NOT NULL,
	source VARCHAR NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_skillstate_skill UNIQUE (session_id, skill_id),
	CONSTRAINT ck_skillstate_status CHECK (status IN ('unknown', 'mastered', 'gap', 'inferred_mastered', 'blocked')),
	CONSTRAINT ck_skillstate_source CHECK (source IN ('tested', 'inferred')),
	FOREIGN KEY(session_id) REFERENCES testsession (id) ON DELETE CASCADE
);

CREATE INDEX ix_skillstate_session_id ON skillstate (session_id);
