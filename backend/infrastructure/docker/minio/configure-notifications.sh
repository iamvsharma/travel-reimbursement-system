#!/bin/sh

set -eu

MINIO_ALIAS="local"
MINIO_ENDPOINT="http://minio:9000"

MINIO_USER="${MINIO_ROOT_USER}"
MINIO_PASSWORD="${MINIO_ROOT_PASSWORD}"

BUCKET="travel-receipts"

KAFKA_ARN="arn:minio:sqs::primary:kafka"

echo "=============================================="
echo " MinIO Notification Initialization"
echo "=============================================="

echo "Waiting for MinIO..."

until mc alias set \
    "${MINIO_ALIAS}" \
    "${MINIO_ENDPOINT}" \
    "${MINIO_USER}" \
    "${MINIO_PASSWORD}" \
    >/dev/null 2>&1
do
    echo "MinIO is not ready. Waiting..."
    sleep 2
done

echo "MinIO is ready."

# ============================================================
# Ensure bucket exists
# ============================================================

echo ""
echo "Checking bucket: ${BUCKET}"

if mc ls "${MINIO_ALIAS}/${BUCKET}" >/dev/null 2>&1
then
    echo "Bucket exists: ${BUCKET}"
else
    echo "Creating bucket: ${BUCKET}"

    mc mb \
        "${MINIO_ALIAS}/${BUCKET}"
fi

# ============================================================
# Configure ObjectCreated notification
# ============================================================

echo ""
echo "Checking bucket notification configuration..."

EXISTING_EVENTS="$(
    mc event ls \
        "${MINIO_ALIAS}/${BUCKET}" \
        2>/dev/null || true
)"

if echo "${EXISTING_EVENTS}" | grep -q "${KAFKA_ARN}"
then
    echo "Kafka notification already configured."

else
    echo "Adding Kafka ObjectCreated notification..."

    mc event add \
        "${MINIO_ALIAS}/${BUCKET}" \
        "${KAFKA_ARN}" \
        --event "s3:ObjectCreated:*"

    echo "Kafka notification configured."
fi

# ============================================================
# Show configuration
# ============================================================

echo ""
echo "=============================================="
echo " Current MinIO Bucket Events"
echo "=============================================="

mc event ls \
    "${MINIO_ALIAS}/${BUCKET}" \
    || true

echo ""
echo "MinIO notification initialization completed."