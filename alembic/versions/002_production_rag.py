"""Migration 002: production RAG tsvector + incident search indexes

Revision ID: 002
Revises: 001
"""

from typing import Sequence, Union

from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Convert search_vector to proper tsvector and add GIN index
    op.execute("ALTER TABLE document_chunks DROP COLUMN IF EXISTS search_vector")
    op.execute(
        "ALTER TABLE document_chunks ADD COLUMN search_vector tsvector"
    )
    op.execute(
        "UPDATE document_chunks SET search_vector = to_tsvector('english', content)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_chunks_search_vector "
        "ON document_chunks USING GIN (search_vector)"
    )

    # Incident search for similar incidents
    op.execute(
        "ALTER TABLE incidents ADD COLUMN IF NOT EXISTS search_vector tsvector"
    )
    op.execute(
        """
        UPDATE incidents SET search_vector = to_tsvector('english',
            coalesce(title, '') || ' ' || coalesce(description, '') || ' ' ||
            coalesce(alert_payload::text, ''))
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_incidents_search_vector "
        "ON incidents USING GIN (search_vector)"
    )

    # Trigger to keep document chunk tsvector updated
    op.execute("""
        CREATE OR REPLACE FUNCTION document_chunks_search_vector_trigger() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector := to_tsvector('english', coalesce(NEW.content, ''));
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS tsvector_update ON document_chunks;
        CREATE TRIGGER tsvector_update
        BEFORE INSERT OR UPDATE OF content ON document_chunks
        FOR EACH ROW EXECUTE FUNCTION document_chunks_search_vector_trigger();
    """)

    op.execute("""
        CREATE OR REPLACE FUNCTION incidents_search_vector_trigger() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector := to_tsvector('english',
                coalesce(NEW.title, '') || ' ' || coalesce(NEW.description, '') || ' ' ||
                coalesce(NEW.alert_payload::text, ''));
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS incidents_tsvector_update ON incidents;
        CREATE TRIGGER incidents_tsvector_update
        BEFORE INSERT OR UPDATE ON incidents
        FOR EACH ROW EXECUTE FUNCTION incidents_search_vector_trigger();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS tsvector_update ON document_chunks")
    op.execute("DROP FUNCTION IF EXISTS document_chunks_search_vector_trigger")
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_search_vector")
    op.execute("ALTER TABLE document_chunks DROP COLUMN IF EXISTS search_vector")

    op.execute("DROP TRIGGER IF EXISTS incidents_tsvector_update ON incidents")
    op.execute("DROP FUNCTION IF EXISTS incidents_search_vector_trigger")
    op.execute("DROP INDEX IF EXISTS ix_incidents_search_vector")
    op.execute("ALTER TABLE incidents DROP COLUMN IF EXISTS search_vector")
