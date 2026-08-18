"""
Receipt event worker.

Consumes MinIO ObjectCreated events from Kafka
and updates receipt upload state in PostgreSQL.
"""