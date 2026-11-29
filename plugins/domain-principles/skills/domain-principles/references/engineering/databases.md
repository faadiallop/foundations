Last refreshed: 2026-11-29

Seats: PostgreSQL; SQLite; Fowler

# Database design principles

Scope: relational databases (PostgreSQL, with SQLite where it differs). Scale it to the project: a single-user SQLite app needs constraints, migrations and a tested backup, not replicas and point-in-time recovery. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about a platform comes from that platform's own documents. Securing queries (parameters, least privilege): see `security.md`.

## Data modelling and integrity
- Give every table a primary key. Reason: relational theory requires it; PostgreSQL does not enforce it but says it is usually best to follow it, and SQLite makes it mandatory only for WITHOUT ROWID tables. (PostgreSQL, SQLite)
- Declare NOT NULL on every column that must have a value; in PostgreSQL most columns should be. In SQLite also declare it on primary key columns, since most of them allow NULL. Reason: the explicit constraint is cheaper than a CHECK, and SQLite's primary key does not imply it. (PostgreSQL, SQLite)
- Use CHECK for value rules on one row, and remember a CHECK passes when it evaluates to NULL; add `IS NOT NULL` where needed. Reason: NULL is not a violation. (PostgreSQL, SQLite)
- Keep CHECK expressions on the row's own columns and immutable: PostgreSQL supports no reference to other rows or tables (use UNIQUE, EXCLUDE or FOREIGN KEY, or a trigger), and SQLite forbids subqueries. If a function a CHECK uses changes, drop the constraint, change the function and add it again. Reason: a CHECK that depends on other data cannot be kept true. (PostgreSQL, SQLite)
- Use a UNIQUE constraint for a natural key; nulls count as distinct unless you write `NULLS NOT DISTINCT` (PostgreSQL); uniqueness over some rows only needs a partial unique index. Reason: the default treatment of NULL surprises. (platform: PostgreSQL)
- Use EXCLUDE for "no overlap" rules. Reason: UNIQUE cannot express them. (platform: PostgreSQL)
- Use FOREIGN KEYs and choose ON DELETE by what the rows are: CASCADE for parts that cannot exist alone; RESTRICT or NO ACTION for independent objects; SET NULL or SET DEFAULT for optional links. Reason: orphan rows become impossible and ownership is stated. (PostgreSQL, SQLite)
- Declare the referencing column NOT NULL if a missing parent must not escape the check. Reason: a row with a NULL key skips the foreign key test. (PostgreSQL, SQLite)
- Point a foreign key at a primary key or a UNIQUE constraint in the table definition, with matching column count. Reason: SQLite reports a mismatch only when data is written, and a parent key held by a separate index can be left inconsistent by ALTER or DROP TABLE. (platform: SQLite)
- In SQLite set `PRAGMA foreign_keys = ON;` on every connection, outside a transaction, and do not rely on the default. Reason: it is off by default and has no effect inside a multi-statement transaction. (platform: SQLite)
- In SQLite do not rely on a declared column type to reject bad data; use STRICT tables for enforced types. Reason: types are affinity hints only. (platform: SQLite)
- Choose precise column types and do not let one API or screen dictate the schema. (one witness: PostgreSQL)

## Indexing
- Index the referencing columns of every foreign key. Reason: they are not indexed automatically, and a delete or update on the parent scans the child. (PostgreSQL, SQLite)
- Index the columns that drive WHERE, JOIN, UPDATE and DELETE conditions, and drop indexes seldom or never used. Reason: every index must be kept in step on each write and can prevent heap-only updates. (one witness: PostgreSQL)
- Order a multicolumn index by equality columns first, then ORDER BY columns; the left-most column orders the rows. Do not keep two indexes where one is a prefix of the other. Reason: the longer one still serves the shorter one's lookups. (one witness: SQLite)
- Add output columns to the end of an index to cover a query, expecting about a doubling of speed, no more. Reason: one search instead of two. (one witness: SQLite)
- On a busy PostgreSQL table build indexes with CREATE INDEX CONCURRENTLY. Reason: a plain build blocks writes until it ends. (platform: PostgreSQL)
- Run ANALYZE before judging a plan and test with real data volumes, not a handful of rows. Reason: PostgreSQL calls examining index use without ANALYZE "a lost cause"; SQLite chooses arbitrarily without it. (PostgreSQL, SQLite)
- Time a query with and without the index (EXPLAIN ANALYZE); use the `enable_*` settings only to test. Reason: they show whether the estimates or the index are wrong. (one witness: PostgreSQL)

## Queries and access
- Pass data values to a statement as bound parameters, and in PostgreSQL's dynamic SQL use `EXECUTE ... USING` for values and `quote_ident` for identifiers. Reason: PostgreSQL finds binding often preferable to inserting values into the command text; SQLite offers bound parameters for prepared statements. (PostgreSQL, SQLite)
- Where an application takes SQL from untrusted sources, set SQLite's defensive flag and lower its limits (length, SQL length and the others its security page lists). Reason: SQLite's own advice against corrupting inputs and denial of service. (platform: SQLite)
- Give each application its own role with only the privileges it needs, granted by `GRANT`. Reason: a new object is usable only by its owner until privileges are granted. (one witness: PostgreSQL)

## Migrations and schema change
- Make every change a migration script, kept in version control with the application, applied in order and tracked; no ad hoc edits. Reason: each change keeps its context, the database cannot drift from the code, and every change can be audited. (one witness: Fowler)
- Give each developer a private database and integrate database changes often, at least daily. Reason: developers do not interrupt each other, and small frequent integrations hurt less than large rare ones. (one witness: Fowler)
- Run migrations against sample data shaped like the real data, from the first iteration, and let the people who know the data look at it. Reason: it flushes out conversion problems early. (one witness: Fowler)
- Keep each change as small as possible. Reason: it is easier to get right, to debug and to reverse. (one witness: Fowler)
- Keep database access in one clear layer. Reason: it shows where and how the database is used when you assess a change. (one witness: Fowler)
- Do a breaking change as expand, migrate, contract, and finish the contract step. Reason: old and new run side by side, and skipping the last step leaves you worse off than you began. (one witness: Fowler)
- On a large PostgreSQL table add FOREIGN KEY, CHECK and NOT NULL constraints as NOT VALID, then VALIDATE CONSTRAINT; the add does not scan, and validation takes only a SHARE UPDATE EXCLUSIVE lock. Reason: concurrent writes keep running. (platform: PostgreSQL)
- Adding a column with a non-volatile default is quick; a volatile default, stored generated column or identity column rewrites the table. Reason: know which change locks and rewrites before running it. (platform: PostgreSQL)

## Backups and recovery
- Know PostgreSQL's three backup methods: SQL dump, file-system backup and continuous archiving. Reason: each has its own strengths and weaknesses. (platform: PostgreSQL)
- Choose the backup method for the recovery you need: pg_dump cannot take part in continuous archiving, and a base backup with its WAL gives point-in-time recovery. (platform: PostgreSQL)
- Set up and test WAL archiving before the first base backup. Reason: recovery needs an unbroken run of archived WAL back to the backup's start. (platform: PostgreSQL)
- Make the archive command return zero only on success, and refuse to overwrite an existing file. Reason: PostgreSQL retries a failure, and a lost segment cannot be recovered; `cp -i` returns zero when the file exists. (platform: PostgreSQL)
- Monitor `pg_stat_archiver` and the size of `pg_wal/`. Reason: a failing archive fills the disk and the server shuts down with a PANIC. A shell error above 125 is not reported in `pg_stat_archiver`. (platform: PostgreSQL)
- Keep the archive unreadable to others, back up `postgresql.conf` and `pg_hba.conf` separately, and keep `.history` files. Reason: the archive holds all your data, and WAL does not cover the configuration. (platform: PostgreSQL)
- With incremental backups keep every backup in the chain and restore with pg_combinebackup. Reason: PostgreSQL does not track what is still needed. (platform: PostgreSQL)
- Restore regularly and inspect the result. Reason: only a restored copy shows the backup works. (platform: PostgreSQL)

## Rulings
- PostgreSQL's CHECK may not reference other rows; SQLite's CHECK may not contain a subquery. Take the narrower rule for portable schemas: keep a CHECK to one row. Ground: two against one on what a CHECK may safely hold, and the lower cost.
- SQLite says index cost is not discussed on its page; PostgreSQL says every index adds write cost. Take PostgreSQL's cost as the working rule for both. Ground: the platform's owner on a fact about its platform, and the lower cost that still meets the bar.

## Reducing cost without losing quality
- Let the database enforce the rule (NOT NULL, CHECK, UNIQUE, FOREIGN KEY) before writing application checks. Reason: one declaration guards every writer. (PostgreSQL, SQLite)
- Use SQLite, with constraints, migrations and a restore test, until the load shows it will not do. Reason: no server to run or pay for. (one witness: SQLite)
- Skip replicas and incremental backups until the recovery you need requires them. Reason: they add upkeep. (one witness: PostgreSQL)

## Changed since last refresh
- Rebuilt on three seats; the seats' pages were fetched on 2026-11-29. Points whose source was not a seat are left out, not written from memory: SQL injection defences (see `security.md`), RPO and RTO targets (Google Cloud, AWS), normalisation and column-type advice, the PostgreSQL 19 release note, and PostgreSQL's multicolumn, partial and INCLUDE index pages, which were not fetched.
- Repaired after review of what the rebuild lost. Restored where a seat's own page, read in full as raw text on 2026-11-29, holds the point: bound parameters and `quote_ident` (PostgreSQL PL/pgSQL), the SQLite security page's untrusted-input advice, role privileges (PostgreSQL privileges), the three backup methods (PostgreSQL backup chapter), sample data for migrations (Fowler). Left out because no seat's page read holds them: normalising to remove duplicated facts, an allow-list for dynamic identifiers beyond `quote_ident`, views to limit columns, RPO and RTO targets, scheduled and alerted restore tests, and a list of recovery paths (AWS and Google Cloud, not seats).
- Challenge (PostgreSQL against Markus Winand's *Use The Index, Luke*), judged under the merit rules: Scripture, the sitting seat (the constraints guard the user as the parapet does, Deut. 22:8 with Phil. 2:4; backups are tested before trust, 1 Tim. 3:10 with 1 Thess. 5:21; Winand's pages read keep cost and proportion, Luke 14:28–30 and Matt. 23:23, but did not touch guarding or proof); Fruit, a tie (no measured outcome found for either); Reasons, a tie (the two agree on column order; one Winand page was not reachable). One judge for the sitting seat and two ties: PostgreSQL stays.
- Sections renamed: "Data modelling" and "Integrity: let the database enforce rules" are merged as "Data modelling and integrity", with their points; "Queries and security" is now "Queries and access", since its points that rested on OWASP, not a seat, are left out (first line above) and those a seat holds are kept.
- Why each seat sits: PostgreSQL, on its reasons (each constraint names its cost and its caveat). SQLite, on its reasons (it states what it does not do and why), not yet challenged. Fowler, on his reasons (each practice names the failure it prevents), not yet challenged.

## Sources
- https://www.postgresql.org/docs/current/ddl-constraints.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/indexes-intro.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/indexes-examine.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/sql-altertable.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/continuous-archiving.html (fetched 2026-11-29)
- https://www.sqlite.org/foreignkeys.html (fetched 2026-11-29)
- https://www.sqlite.org/queryplanner.html (fetched 2026-11-29)
- https://www.sqlite.org/lang_createtable.html (fetched 2026-11-29)
- https://martinfowler.com/articles/evodb.html (fetched 2026-11-29)
- https://martinfowler.com/bliki/ParallelChange.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/plpgsql-statements.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/ddl-priv.html (fetched 2026-11-29)
- https://www.postgresql.org/docs/current/backup.html (fetched 2026-11-29)
- https://www.sqlite.org/security.html (fetched 2026-11-29)
- https://www.sqlite.org/c3ref/bind_blob.html (fetched 2026-11-29)
