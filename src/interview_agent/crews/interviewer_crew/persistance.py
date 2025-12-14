import json
import psycopg2
from typing import Any, Dict, Optional, Union
from pydantic import BaseModel

from crewai.flow.persistence.base import FlowPersistence  # import your ABC


class PostgresFlowPersistence(FlowPersistence):
    """Postgres-backed implementation of FlowPersistence."""

    def __init__(
        self,
        dbname: str = "crewai_persistance",
        user: str = "postgres",
        password: str = "postgres",
        host: str = "localhost",
        port: int = 5432,
    ):
        self.conn_params = dict(
            dbname=dbname, user=user, password=password, host=host, port=port
        )
        

    def _connect(self):
        """Establish and return a new Postgres connection."""
        return psycopg2.connect(**self.conn_params)

    def init_db(self) -> None:
        """Initialize the flow state table in Postgres."""
        conn = self._connect()
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS flow_states (
                id SERIAL PRIMARY KEY,
                flow_uuid TEXT NOT NULL,
                method_name TEXT NOT NULL,
                state_data JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.commit()
        cur.close()
        conn.close()

    def save_state(
        self,
        flow_uuid: str,
        method_name: str,
        state_data: Union[Dict[str, Any], BaseModel],
    ) -> None:
        """Save state for a flow."""
        if isinstance(state_data, BaseModel):
            state_json = state_data.json()
        else:
            state_json = json.dumps(state_data)

        conn = self._connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO flow_states (flow_uuid, method_name, state_data)
            VALUES (%s, %s, %s);
            """,
            (flow_uuid, method_name, state_json),
        )
        conn.commit()
        cur.close()
        conn.close()

    def load_state(self, flow_uuid: str) -> Optional[Dict[str, Any]]:
        """Load the latest state for a given flow_uuid."""
        conn = self._connect()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT state_data
            FROM flow_states
            WHERE flow_uuid = %s
            ORDER BY created_at DESC
            LIMIT 1;
            """,
            (flow_uuid,),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()

        if row:
            return row[0]  # JSONB → dict
        return None
