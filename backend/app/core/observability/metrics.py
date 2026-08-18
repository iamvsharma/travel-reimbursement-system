from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge


# ============================================================================
# HTTP METRICS
# ============================================================================

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests.",
    [
        "method",
        "path",
        "status_code",
    ],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds.",
    [
        "method",
        "path",
    ],
)

HTTP_REQUEST_ERRORS_TOTAL = Counter(
    "http_request_errors_total",
    "Total number of unhandled HTTP request errors.",
    [
        "method",
        "path",
    ],
)


# ============================================================================
# EMPLOYEE METRICS
# ============================================================================

EMPLOYEE_CREATE_TOTAL = Counter(
    "employee_create_total",
    "Total number of employee creation attempts.",
)

EMPLOYEE_GET_TOTAL = Counter(
    "employee_get_total",
    "Total number of employee get operations.",
)

EMPLOYEE_UPDATE_TOTAL = Counter(
    "employee_update_total",
    "Total number of employee update operations.",
)

EMPLOYEE_DELETE_TOTAL = Counter(
    "employee_delete_total",
    "Total number of employee delete operations.",
)


# ============================================================================
# REDIS CACHE METRICS
# ============================================================================

EMPLOYEE_CACHE_HITS_TOTAL = Counter(
    "employee_cache_hits_total",
    "Total number of employee cache hits.",
)

EMPLOYEE_CACHE_MISSES_TOTAL = Counter(
    "employee_cache_misses_total",
    "Total number of employee cache misses.",
)

EMPLOYEE_CACHE_ERRORS_TOTAL = Counter(
    "employee_cache_errors_total",
    "Total number of employee cache errors.",
)

EMPLOYEE_CACHE_SETS_TOTAL = Counter(
    "employee_cache_sets_total",
    "Total number of employee cache writes.",
)

EMPLOYEE_CACHE_INVALIDATIONS_TOTAL = Counter(
    "employee_cache_invalidations_total",
    "Total number of employee cache invalidations.",
)


# ============================================================================
# DATABASE METRICS
# ============================================================================

DB_OPERATION_ERRORS_TOTAL = Counter(
    "db_operation_errors_total",
    "Total number of database operation errors.",
)


# ============================================================================
# APPLICATION METRICS
# ============================================================================

APPLICATION_INFO = Gauge(
    "application_info",
    "Application metadata.",
    [
        "service",
        "environment",
        "version",
    ],
)

# ============================================================================
# REIMBURSEMENT WORKFLOW METRICS
# ============================================================================

REIMBURSEMENT_WORKFLOWS_TOTAL = Counter(
    "reimbursement_workflows_total",
    "Total number of reimbursement workflow executions.",
    [
        "status",
    ],
)


REIMBURSEMENT_WORKFLOW_DURATION_SECONDS = Histogram(
    "reimbursement_workflow_duration_seconds",
    "Reimbursement workflow execution duration.",
)


REIMBURSEMENT_NODE_EXECUTIONS_TOTAL = Counter(
    "reimbursement_node_executions_total",
    "Total number of reimbursement workflow node executions.",
    [
        "node",
        "status",
    ],
)


REIMBURSEMENT_NODE_DURATION_SECONDS = Histogram(
    "reimbursement_node_duration_seconds",
    "Reimbursement workflow node execution duration.",
    [
        "node",
    ],
)


REIMBURSEMENT_NODE_ERRORS_TOTAL = Counter(
    "reimbursement_node_errors_total",
    "Total number of reimbursement workflow node errors.",
    [
        "node",
        "error_type",
    ],
)


REIMBURSEMENT_NODE_RETRIES_TOTAL = Counter(
    "reimbursement_node_retries_total",
    "Total number of reimbursement workflow node retries.",
    [
        "node",
    ],
)