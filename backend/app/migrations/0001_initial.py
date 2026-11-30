"""Schema version 3: the five tables exactly as the SQLModel backend created them.

The database operation runs the original DDL (``schema_v3.sql``) and stamps
``PRAGMA user_version``; the state operations describe the same tables to
Django. Databases created by the old backend are adopted without running this
migration (see ``app.db.prepare_database``).
"""

import django.db.models.deletion
from django.db import migrations, models

import app.models
from app.db import APP_TABLES, SCHEMA_VERSION, schema_statements


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql=[
                        *schema_statements(),
                        f"PRAGMA user_version = {SCHEMA_VERSION}",
                    ],
                    reverse_sql=[
                        *(f"DROP TABLE {table}" for table in reversed(APP_TABLES)),
                        "PRAGMA user_version = 0",
                    ],
                ),
            ],
            state_operations=[
                migrations.CreateModel(
                    name="Cohort",
                    fields=[
                        (
                            "id",
                            models.CharField(
                                default=app.models.new_id,
                                primary_key=True,
                                serialize=False,
                            ),
                        ),
                        ("name", models.CharField(max_length=120)),
                        ("join_code", models.CharField(max_length=16, unique=True)),
                        (
                            "region",
                            models.CharField(default=None, max_length=2, null=True),
                        ),
                        (
                            "created_at",
                            models.DateTimeField(default=app.models.utc_now),
                        ),
                    ],
                    options={
                        "db_table": "cohort",
                    },
                ),
                migrations.CreateModel(
                    name="Student",
                    fields=[
                        (
                            "id",
                            models.CharField(
                                default=app.models.new_id,
                                primary_key=True,
                                serialize=False,
                            ),
                        ),
                        ("alias", models.CharField(max_length=40)),
                        ("age_band", models.IntegerField()),
                        ("ui_lang", models.CharField(max_length=8)),
                        (
                            "created_at",
                            models.DateTimeField(default=app.models.utc_now),
                        ),
                        (
                            "cohort",
                            models.ForeignKey(
                                db_column="cohort_id",
                                on_delete=django.db.models.deletion.DB_CASCADE,
                                related_name="students",
                                to="app.cohort",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "student",
                    },
                ),
                migrations.CreateModel(
                    name="TestSession",
                    fields=[
                        (
                            "id",
                            models.CharField(
                                default=app.models.new_id,
                                primary_key=True,
                                serialize=False,
                            ),
                        ),
                        ("status", models.CharField(default="in_progress")),
                        ("start_band", models.IntegerField()),
                        ("ui_lang", models.CharField(max_length=8)),
                        ("content_version", models.CharField()),
                        ("engine_version", models.CharField()),
                        ("current_item_id", models.CharField(default=None, null=True)),
                        (
                            "option_order_json",
                            models.CharField(default=None, null=True),
                        ),
                        ("question_count", models.IntegerField(default=0)),
                        (
                            "started_at",
                            models.DateTimeField(default=app.models.utc_now),
                        ),
                        ("finished_at", models.DateTimeField(default=None, null=True)),
                        ("result_json", models.CharField(default=None, null=True)),
                        (
                            "student",
                            models.ForeignKey(
                                db_column="student_id",
                                on_delete=django.db.models.deletion.DB_CASCADE,
                                related_name="sessions",
                                to="app.student",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "testsession",
                    },
                ),
                migrations.CreateModel(
                    name="SkillState",
                    fields=[
                        ("id", models.AutoField(primary_key=True, serialize=False)),
                        ("skill_id", models.CharField()),
                        ("status", models.CharField()),
                        ("confidence", models.FloatField()),
                        ("n_items", models.IntegerField(default=0)),
                        ("n_correct", models.IntegerField(default=0)),
                        ("source", models.CharField()),
                        (
                            "session",
                            models.ForeignKey(
                                db_column="session_id",
                                on_delete=django.db.models.deletion.DB_CASCADE,
                                related_name="skill_states",
                                to="app.testsession",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "skillstate",
                    },
                ),
                migrations.CreateModel(
                    name="Answer",
                    fields=[
                        ("id", models.AutoField(primary_key=True, serialize=False)),
                        ("seq", models.IntegerField()),
                        ("item_id", models.CharField()),
                        ("item_seed", models.IntegerField(default=None, null=True)),
                        ("skill_id", models.CharField()),
                        ("chosen_option_id", models.CharField(default=None, null=True)),
                        ("numeric_answer", models.CharField(default=None, null=True)),
                        ("is_correct", models.BooleanField()),
                        ("misconception_id", models.CharField(default=None, null=True)),
                        ("response_ms", models.IntegerField(default=None, null=True)),
                        (
                            "answered_at",
                            models.DateTimeField(default=app.models.utc_now),
                        ),
                        (
                            "session",
                            models.ForeignKey(
                                db_column="session_id",
                                on_delete=django.db.models.deletion.DB_CASCADE,
                                related_name="answers",
                                to="app.testsession",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "answer",
                    },
                ),
                migrations.AddConstraint(
                    model_name="student",
                    constraint=models.CheckConstraint(
                        condition=models.Q(("age_band__gte", 1), ("age_band__lte", 5)),
                        name="ck_student_age_band",
                    ),
                ),
                migrations.AddConstraint(
                    model_name="testsession",
                    constraint=models.CheckConstraint(
                        condition=models.Q(
                            ("status__in", ("in_progress", "finished", "abandoned"))
                        ),
                        name="ck_session_status",
                    ),
                ),
                migrations.AddConstraint(
                    model_name="skillstate",
                    constraint=models.UniqueConstraint(
                        fields=("session", "skill_id"), name="uq_skillstate_skill"
                    ),
                ),
                migrations.AddConstraint(
                    model_name="skillstate",
                    constraint=models.CheckConstraint(
                        condition=models.Q(
                            (
                                "status__in",
                                (
                                    "unknown",
                                    "mastered",
                                    "gap",
                                    "inferred_mastered",
                                    "blocked",
                                ),
                            )
                        ),
                        name="ck_skillstate_status",
                    ),
                ),
                migrations.AddConstraint(
                    model_name="skillstate",
                    constraint=models.CheckConstraint(
                        condition=models.Q(("source__in", ("tested", "inferred"))),
                        name="ck_skillstate_source",
                    ),
                ),
                migrations.AddConstraint(
                    model_name="answer",
                    constraint=models.UniqueConstraint(
                        fields=("session", "seq"), name="uq_answer_seq"
                    ),
                ),
            ],
        ),
    ]
