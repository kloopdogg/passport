# Coding Guidelines

## SQL

- No rivers of aligned variables, columns, values, etc.
- Specify column names on the left with = instead of "AS <col-alt-name>"
    ```sql
    SELECT MyVal = CASE WHEN Val = 1 THEN 'Yes' ELSE 'No' END
    FROM MyTable
    ```
- Use indented and comma-leading SELECT clause statements, and do not indent JOIN and WHERE/AND/OR clauses.
    ```sql
    SELECT ID
        , [Name]
        , [Description]
        , ActivatedDateKey = CONVERT(INT, CONVERT(CHAR(8), t2.ActivatedAt, 112))
    FROM TableOne t1
    JOIN TableTwo t2 ON t2.jid = t1.jid
        AND t2.IsActive = 1
    WHERE t2.ActivatedAt IS NOT NULL
    AND t2.IsArchived = 0
    ```