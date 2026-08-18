#!/bin/bash

set -e

BOOTSTRAP_SERVER="kafka:9092"

echo "=============================================="
echo " Kafka Topic Initialization"
echo "=============================================="

echo "Waiting for Kafka..."

until /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server "${BOOTSTRAP_SERVER}" \
    --list >/dev/null 2>&1
do
    echo "Kafka is not ready. Waiting..."
    sleep 2
done

echo "Kafka is ready."

create_topic() {
    local topic="$1"
    local partitions="$2"

    echo ""
    echo "Checking topic: ${topic}"

    if /opt/kafka/bin/kafka-topics.sh \
        --bootstrap-server "${BOOTSTRAP_SERVER}" \
        --list | grep -Fxq "${topic}"
    then
        echo "Topic already exists: ${topic}"
        return
    fi

    echo "Creating topic: ${topic}"

    /opt/kafka/bin/kafka-topics.sh \
        --bootstrap-server "${BOOTSTRAP_SERVER}" \
        --create \
        --if-not-exists \
        --topic "${topic}" \
        --partitions "${partitions}" \
        --replication-factor 1

    echo "Created topic: ${topic}"
}

# ============================================================
# Receipt topics
# ============================================================

create_topic "receipt.events" 3
create_topic "receipt.dlq" 3

# ============================================================
# Print final state
# ============================================================

echo ""
echo "=============================================="
echo " Kafka Topics"
echo "=============================================="

/opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server "${BOOTSTRAP_SERVER}" \
    --list

echo ""
echo "Kafka topic initialization completed."