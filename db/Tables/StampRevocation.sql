CREATE TABLE dbo.StampRevocation (
    id UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
    award_id UNIQUEIDENTIFIER NOT NULL,
    revoked_by UNIQUEIDENTIFIER NOT NULL,
    reason NVARCHAR(MAX) NOT NULL,
    revoked_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_StampRevocation PRIMARY KEY (id),
    CONSTRAINT FK_StampRevocation_award FOREIGN KEY (award_id) REFERENCES dbo.StampAward (id),
    CONSTRAINT FK_StampRevocation_revoked_by FOREIGN KEY (revoked_by) REFERENCES dbo.[User] (id)
);
