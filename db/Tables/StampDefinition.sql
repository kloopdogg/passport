CREATE TABLE dbo.StampDefinition (
    id UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
    category_id UNIQUEIDENTIFIER NOT NULL,
    title NVARCHAR(200) NOT NULL,
    description NVARCHAR(MAX) NOT NULL,
    award_criteria NVARCHAR(MAX) NOT NULL,
    image_blob_path NVARCHAR(500) NOT NULL,
    color_hex_override NVARCHAR(7) NULL,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_StampDefinition PRIMARY KEY (id),
    CONSTRAINT FK_StampDefinition_category FOREIGN KEY (category_id) REFERENCES dbo.StampCategory (id)
);
