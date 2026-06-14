CREATE TABLE dbo.[User] (
    id UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
    entra_oid NVARCHAR(255) NOT NULL,
    email NVARCHAR(255) NOT NULL,
    display_name NVARCHAR(255) NOT NULL,
    role NVARCHAR(20) NOT NULL,
    manager_id UNIQUEIDENTIFIER NULL,
    work_location NVARCHAR(10) NULL,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_User PRIMARY KEY (id),
    CONSTRAINT UQ_User_entra_oid UNIQUE (entra_oid),
    CONSTRAINT CHK_User_role CHECK (role IN ('admin', 'manager', 'architect')),
    CONSTRAINT FK_User_manager FOREIGN KEY (manager_id) REFERENCES dbo.[User] (id)
);
