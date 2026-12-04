BEGIN;

ALTER TABLE workflow_requests
ADD COLUMN request_fingerprint CHAR(64);

ALTER TABLE workflow_requests
ADD CONSTRAINT ck_workflow_requests_fingerprint
CHECK (
    request_fingerprint IS NULL
    OR request_fingerprint ~ '^[0-9a-f]{64}$'
);

COMMIT;