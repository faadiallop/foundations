Last refreshed: 2026-11-27

# Database Design Principles

Scope: relational databases (examples use PostgreSQL; SQLite notes where they differ). Scale it to the project: a single-user SQLite app needs constraints, migrations and a tested backup, not replicas and PITR.

## Data modelling
- Normalise to remove duplicated facts; denormalise only for a measured read need. Reason: one fact in one place keeps updates consistent.
- Give every table a primary key. Reason: PRIMARY KEY = UNIQUE + NOT NULL and gives a unique index (PostgreSQL constraints docs).
- Choose precise column types (dates as date/timestamp, money as numeric, not text). Reason: the type is the first constraint.
- Do not let the API or UI shape dictate the schema, or vice versa. Reason: they evolve at different speeds (AIP-121 makes the same point from the API side).

## Integrity: let the database enforce rules
- Declare NOT NULL on every column that must have a value. Reason: cheaper and clearer than an equivalent CHECK (PostgreSQL).
- Use CHECK constraints for value rules (ranges, enums, cross-column rules on one row). Reason: rejects bad data at write time; note a CHECK passes when it evaluates to NULL.
- Keep CHECK expressions immutable and single-row; use triggers or application logic for cross-row/table rules. Reason: PostgreSQL assumes CHECKs never reference other rows.
- Use UNIQUE for natural keys; add NULLS NOT DISTINCT if at most one NULL is allowed. Reason: by default NULLs count as distinct (PostgreSQL).
- Use FOREIGN KEYs and choose ON DELETE deliberately (NO ACTION / RESTRICT / CASCADE / SET NULL / SET DEFAULT). Reason: makes orphan rows impossible and documents ownership.
- Use EXCLUDE constraints for "no overlaps" rules (e.g. bookings). Reason: enforces rules UNIQUE cannot express (PostgreSQL).
- In SQLite, run `PRAGMA foreign_keys = ON;` on every connection. Reason: foreign keys are off by default for backwards compatibility (SQLite docs).

## Indexing
- Index foreign-key (referencing) columns. Reason: they are not indexed automatically, and deletes/updates on the parent must scan the child (PostgreSQL, SQLite).
- Create indexes for real query patterns only, and drop ones that are seldom or never used. Reason: every index adds write overhead and can block HOT updates (PostgreSQL indexes intro).
- Order multicolumn index columns to match the most common filters (leading column first). Reason: a B-tree on (a, b) helps `a` and `a,b`, not `b` alone.
- Use partial, expression and covering (INCLUDE) indexes where they match a query. Reason: smaller indexes and index-only scans.
- Build indexes on busy tables with CREATE INDEX CONCURRENTLY, and drop/rebuild any invalid index left by a failure. Reason: a plain build blocks writes until done (PostgreSQL).
- Run ANALYZE before judging a plan and test with realistic data volumes. Reason: without statistics, examining index use is "a lost cause"; tiny test data misleads the planner (PostgreSQL "Examining Index Usage").
- Use EXPLAIN ANALYZE to compare timings; use enable_* settings only to test, not in production. Reason: shows whether the planner or your index is wrong.

## Queries and security
- Use parameterised queries (bound parameters) for all data values. Reason: primary SQL-injection defence (OWASP).
- Map dynamic identifiers (table, column, sort direction) to a fixed allow-list. Reason: identifiers cannot be bound as parameters (OWASP).
- Do not rely on manual escaping or on stored procedures alone. Reason: escaping is strongly discouraged; dynamic SQL inside a procedure is still injectable (OWASP).
- Give each application its own least-privilege account, never a DBA account; use views to limit columns/rows. Reason: limits damage if injection succeeds (OWASP).
- Keep SQL in a distinct data-access layer. Reason: database usage is easy to find and change (Fowler, Evolutionary Database Design).

## Migrations and schema change
- Keep schema, database code and reference data in version control with the application. Reason: Fowler, Evolutionary Database Design.
- Make every change a numbered migration script applied in order and tracked in a changelog table; no ad hoc edits, including in production. Reason: repeatable across all environments (Fowler).
- Give each developer a disposable database and run migrations plus tests in CI. Reason: catches broken migrations before production (Fowler).
- Make changes small, and do breaking changes as expand / migrate / contract (parallel change). Reason: old and new code run side by side; each step ships alone (Fowler, ParallelChange).
- Actually finish the contract step and remove the old structure. Reason: otherwise two versions are maintained indefinitely (Fowler).
- On large tables, add FK/CHECK/NOT NULL constraints as NOT VALID, then VALIDATE CONSTRAINT separately. Reason: the add is instant and validation takes only a SHARE UPDATE EXCLUSIVE lock (PostgreSQL ALTER TABLE).
- Test migrations against realistic data, not an empty schema. Reason: data problems surface only with real-shaped data (Fowler).

## Backups and recovery
- Set an RPO (acceptable data loss) and RTO (acceptable downtime) first, and choose backups to meet them. Reason: smaller targets cost more (Google Cloud DR guide, AWS REL09).
- Know the three PostgreSQL methods: SQL dump (pg_dump), file-system backup, continuous archiving (base backup + WAL). Reason: only continuous archiving gives point-in-time recovery; pg_dump cannot.
- For PITR, set up and test WAL archiving before the first base backup, and monitor it. Reason: a gap in WAL breaks recovery; a stalled archive can fill pg_wal and stop the server (PostgreSQL).
- Make the archive command return zero only on success and refuse to overwrite files. Reason: PostgreSQL retries on failure and must never lose a segment.
- Back up configuration files (postgresql.conf, pg_hba.conf) separately. Reason: WAL does not cover them (PostgreSQL).
- If using incremental backups (PostgreSQL 17+), keep every backup in the chain and restore with pg_combinebackup. Reason: PostgreSQL does not track the dependencies for you.
- Restore backups regularly to a separate environment, query the data, and time it against RTO. Reason: "Assuming that a backup exists" and not checking restored data are named anti-patterns (AWS REL09-BP04).
- Automate the restore test on a schedule and alert on failure. Reason: tested restores are the only proof a backup works (AWS, Google Cloud).
- Keep more than one recovery path and record who may restore. Reason: Google Cloud DR planning guide.

## Changed since last refresh
First version of this file (no previous refresh).
Notable: PostgreSQL 19 was released 2026-11-19 (18 is 18.7; 15 reaches end of life 2027-11-11); OWASP's SQL injection cheat sheet now lists three primary defences and treats stored procedures as a caveat, not a defence; the AWS Reliability Pillar page is now marked "historical reference", with guidance moving to the main Well-Architected Framework.

## Sources
- https://www.postgresql.org/docs/current/ddl-constraints.html (fetched 2026-11-27)
- https://www.postgresql.org/docs/current/indexes-intro.html (fetched 2026-11-27)
- https://www.postgresql.org/docs/current/indexes.html (fetched 2026-11-27; chapter index only, detail on multicolumn/partial/INCLUDE indexes is from general knowledge of the manual)
- https://www.postgresql.org/docs/current/indexes-examine.html (fetched 2026-11-27)
- https://www.postgresql.org/docs/current/sql-altertable.html (fetched 2026-11-27)
- https://www.postgresql.org/docs/current/backup.html (fetched 2026-11-27)
- https://www.postgresql.org/docs/current/continuous-archiving.html (fetched 2026-11-27)
- https://www.postgresql.org/support/versioning/ (fetched 2026-11-27)
- https://www.sqlite.org/foreignkeys.html (fetched 2026-11-27)
- https://martinfowler.com/articles/evodb.html (fetched 2026-11-27)
- https://martinfowler.com/bliki/ParallelChange.html (fetched 2026-11-27)
- https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html (fetched 2026-11-27)
- https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_backing_up_data_periodic_recovery_testing_data.html (fetched 2026-11-27)
- https://docs.cloud.google.com/architecture/dr-scenarios-planning-guide (fetched 2026-11-27)
- https://google.aip.dev/121 (fetched 2026-11-27)
- Normalisation and column-type bullets are general practice, not from a fetched source.
