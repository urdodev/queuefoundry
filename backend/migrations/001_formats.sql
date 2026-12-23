BEGIN;
ALTER TABLE jobs
    DROP CONSTRAINT jobs_input_format,
    DROP CONSTRAINT jobs_output_format,
    DROP CONSTRAINT IF EXISTS jobs_docx,
    ADD CONSTRAINT jobs_input_format CHECK (input_format IN ('JPEG','PNG','WEBP','AVIF','BMP','TIFF','GIF','PDF')),
    ADD CONSTRAINT jobs_output_format CHECK (output_format IN ('JPEG','PNG','WEBP','AVIF','BMP','TIFF','GIF','DOCX')),
    ADD CONSTRAINT jobs_docx CHECK ((input_format = 'PDF') = (output_format = 'DOCX'));
COMMIT;
