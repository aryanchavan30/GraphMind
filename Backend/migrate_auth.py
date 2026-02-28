"""
Full migration script — adds all missing tables and columns.
Run: python migrate_auth.py
"""
import asyncio
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import text
from app.db.database import engine


async def _col_exists(conn, table: str, column: str) -> bool:
    r = await conn.execute(text(
        f"SELECT 1 FROM information_schema.columns "
        f"WHERE table_name = '{table}' AND column_name = '{column}'"
    ))
    return r.fetchone() is not None


async def _table_exists(conn, table: str) -> bool:
    r = await conn.execute(text(
        f"SELECT 1 FROM information_schema.tables "
        f"WHERE table_name = '{table}'"
    ))
    return r.fetchone() is not None


async def migrate():
    async with engine.begin() as conn:

        # ── 1. users table ──────────────────────────────────────────
        if not await _table_exists(conn, "users"):
            await conn.execute(text("""
                CREATE TABLE users (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(320) UNIQUE NOT NULL,
                    hashed_password VARCHAR(128) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE INDEX ix_users_email ON users(email);
            """))
            print("[CREATED] users")
        else:
            print("[EXISTS]  users")

        # ── 2. refresh_tokens table ─────────────────────────────────
        if not await _table_exists(conn, "refresh_tokens"):
            await conn.execute(text("""
                CREATE TABLE refresh_tokens (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    token_hash VARCHAR(128) UNIQUE NOT NULL,
                    expires_at TIMESTAMPTZ NOT NULL,
                    revoked BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens(user_id);
            """))
            print("[CREATED] refresh_tokens")
        else:
            print("[EXISTS]  refresh_tokens")

        # ── 3. workflow_executions table ────────────────────────────
        if not await _table_exists(conn, "workflow_executions"):
            await conn.execute(text("""
                CREATE TABLE workflow_executions (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
                    status VARCHAR(50) NOT NULL DEFAULT 'pending',
                    input_data JSONB,
                    output_data JSONB,
                    error_message TEXT,
                    started_at TIMESTAMPTZ,
                    completed_at TIMESTAMPTZ
                );
            """))
            print("[CREATED] workflow_executions")
        else:
            print("[EXISTS]  workflow_executions")

        # ── 4. workflow_versions table ──────────────────────────────
        if not await _table_exists(conn, "workflow_versions"):
            await conn.execute(text("""
                CREATE TABLE workflow_versions (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
                    version INTEGER NOT NULL,
                    graph_data JSONB NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
            """))
            print("[CREATED] workflow_versions")
        else:
            print("[EXISTS]  workflow_versions")

        # ── 5. workflows.current_version column ────────────────────
        if not await _col_exists(conn, "workflows", "current_version"):
            await conn.execute(text(
                "ALTER TABLE workflows ADD COLUMN current_version INTEGER NOT NULL DEFAULT 1;"
            ))
            print("[ADDED]   workflows.current_version")
        else:
            print("[EXISTS]  workflows.current_version")

        # ── 6. workflows.user_id column ────────────────────────────
        if not await _col_exists(conn, "workflows", "user_id"):
            await conn.execute(text(
                "ALTER TABLE workflows ADD COLUMN user_id UUID;"
            ))
            # Create placeholder admin to own orphan workflows
            await conn.execute(text("""
                INSERT INTO users (id, name, email, hashed_password, created_at)
                VALUES (
                    'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'::uuid,
                    'Admin', 'admin@graphmind.local',
                    '$2b$12$placeholder_not_for_login', now()
                ) ON CONFLICT (email) DO NOTHING;
            """))
            await conn.execute(text("""
                UPDATE workflows SET user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'::uuid
                WHERE user_id IS NULL;
            """))
            await conn.execute(text(
                "ALTER TABLE workflows ALTER COLUMN user_id SET NOT NULL;"
            ))
            await conn.execute(text("""
                ALTER TABLE workflows ADD CONSTRAINT fk_workflows_user_id
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """))
            await conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_workflows_user_id ON workflows(user_id);"
            ))
            print("[ADDED]   workflows.user_id + backfilled")
        else:
            print("[EXISTS]  workflows.user_id")

        # ── 7. user_settings table ──────────────────────────────────
        if not await _table_exists(conn, "user_settings"):
            await conn.execute(text("""
                CREATE TABLE user_settings (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
                    settings_data JSONB NOT NULL DEFAULT '{}'::jsonb,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE INDEX ix_user_settings_user_id ON user_settings(user_id);
            """))
            print("[CREATED] user_settings")
        else:
            print("[EXISTS]  user_settings")

        # ── 8. workflow_executions.thread_id column ─────────────────
        if not await _col_exists(conn, "workflow_executions", "thread_id"):
            await conn.execute(text(
                "ALTER TABLE workflow_executions ADD COLUMN thread_id VARCHAR(255);"
            ))
            print("[ADDED]   workflow_executions.thread_id")
        else:
            print("[EXISTS]  workflow_executions.thread_id")

        # ── 9. conversation_memory table ─────────────────────────────
        if not await _table_exists(conn, "conversation_memory"):
            await conn.execute(text("""
                CREATE TABLE conversation_memory (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    memory_key VARCHAR(255) NOT NULL,
                    messages JSONB NOT NULL DEFAULT '[]'::jsonb,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE UNIQUE INDEX ix_conversation_memory_user_key
                    ON conversation_memory(user_id, memory_key);
            """))
            print("[CREATED] conversation_memory")
        else:
            print("[EXISTS]  conversation_memory")

    print("\nAll migrations applied. Restart the server.")


if __name__ == "__main__":
    asyncio.run(migrate())
