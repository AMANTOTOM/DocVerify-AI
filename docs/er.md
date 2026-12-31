# Data model (ER diagram)

```mermaid
erDiagram
    USERS ||--o{ APPLICATIONS : "owns (owner = email)"
    APPLICATIONS ||--o{ DOCUMENTS : "contains (application_id)"
    USERS {
        string email
        string password_hash
        string role "applicant, reviewer or admin"
    }
    APPLICATIONS {
        string owner
        string status "Submitted, In review, Approved, Rejected"
        datetime created_at
    }
    DOCUMENTS {
        string application_id
        string owner
        string document_type
        string stored_name
        string status "Submitted, Approved, Rejected"
        string ocr_status "done or failed"
        string ocr_text
        float ocr_confidence
        string ai_status "pending, done, skipped or failed"
        object ai_result "type, fields, verification"
        string review_comment
    }
```

Users, applications and documents are stored in MongoDB. The uploaded files are stored in a Docker volume. The knowledge chunks and their embeddings are stored in Qdrant.
