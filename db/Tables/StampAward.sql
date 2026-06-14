CREATE TABLE dbo.StampAward (
    id UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
    architect_id UNIQUEIDENTIFIER NOT NULL,
    stamp_id UNIQUEIDENTIFIER NOT NULL,
    awarded_by UNIQUEIDENTIFIER NOT NULL,
    verifier NVARCHAR(255) NOT NULL,
    notes NVARCHAR(MAX) NULL,
    awarded_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_StampAward PRIMARY KEY (id),
    CONSTRAINT FK_StampAward_architect FOREIGN KEY (architect_id) REFERENCES dbo.[User] (id),
    CONSTRAINT FK_StampAward_stamp FOREIGN KEY (stamp_id) REFERENCES dbo.StampDefinition (id),
    CONSTRAINT FK_StampAward_awarded_by FOREIGN KEY (awarded_by) REFERENCES dbo.[User] (id)
);
