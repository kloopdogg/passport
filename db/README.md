# db — Passport Database Project

SQL Server Database Project (`.sqlproj`) targeting Azure SQL Database. Defines the full schema as `.sql` source files, compiles to a `.dacpac`, and deploys via publish profiles.

## Structure

```
db/
├── Passport.sqlproj          # MSBuild project — DSP: SqlAzureV12DatabaseSchemaProvider
├── Tables/
│   ├── User.sql              # Users with role, Entra OID, self-referencing manager FK
│   ├── StampCategory.sql     # Stamp groupings with color
│   ├── StampDefinition.sql   # Stamp catalog entries with blob path and active flag
│   ├── StampAward.sql        # Awards linking architect + stamp + awarding manager
│   └── StampRevocation.sql   # Revocation audit records (award rows are never deleted)
├── local.publish.xml         # Targets localhost Passport DB, SQL auth, SA credentials
├── dev.publish.xml           # Targets Azure SQL passport-dev, ActiveDirectoryMsi
└── prod.publish.xml          # Targets Azure SQL passport-prod, ActiveDirectoryMsi
```

Build output lands in `bin/Debug/Passport.dacpac`.

## Dependencies

- [SQL Server Database Projects extension](https://marketplace.visualstudio.com/items?itemName=ms-mssql.sql-database-projects-vscode) for VS Code, or Visual Studio with SSDT
- `sqlpackage` CLI for command-line deployment
- Local: SQL Server accessible at `localhost` (Docker container `sqlserver`, port `1433`)

## Commands

**Build dacpac** (VS Code): right-click `Passport.sqlproj` → Build

**Deploy locally** (VS Code): Use database projects extension. Right-click on the project name → Publish. Select the publish profile `local.publish.xml` and choose the local connection.

**Deploy via sqlpackage CLI:**
```bash
sqlpackage /Action:Publish \
  /SourceFile:bin/Debug/Passport.dacpac \
  /Profile:local.publish.xml \
  /v:SA_PASSWORD=<password>
```

**Verify deployed schema:**
```sql
SELECT t.name FROM sys.tables t ORDER BY t.name;
SELECT fk.name, tp.name AS parent, tr.name AS ref FROM sys.foreign_keys fk
JOIN sys.tables tp ON tp.object_id = fk.parent_object_id
JOIN sys.tables tr ON tr.object_id = fk.referenced_object_id;
```

## Schema overview

| Table | PK | Notable constraints |
|---|---|---|
| User | `UNIQUEIDENTIFIER` | `entra_oid` UNIQUE; `role` CHECK (`admin`/`manager`/`architect`); `manager_id` self-FK |
| StampCategory | `UNIQUEIDENTIFIER` | — |
| StampDefinition | `UNIQUEIDENTIFIER` | FK → StampCategory; `color_hex_override` nullable |
| StampAward | `UNIQUEIDENTIFIER` | FK → User × 2 (`architect_id`, `awarded_by`); FK → StampDefinition |
| StampRevocation | `UNIQUEIDENTIFIER` | FK → StampAward; FK → User (`revoked_by`); `reason` NOT NULL |

All PKs are `UNIQUEIDENTIFIER DEFAULT NEWID()`. All timestamps are `DATETIME2 DEFAULT SYSUTCDATETIME()`.

A revoked award is one with a corresponding `StampRevocation` row — the `StampAward` row is never deleted.

## Integrations

- **Backend** (`../backend/`): SQLAlchemy ORM models in `backend/app/models.py` mirror this schema. Schema changes belong here, not in Alembic migrations.
- **CI/CD** (`../pipelines/`): Release pipeline publishes the dacpac to `passport-dev` (auto) and `passport-prod` (manual gate) using the respective publish profiles.
- **Blob Storage**: `StampDefinition.image_blob_path` stores the blob path; the backend resolves it against the configured storage container.
