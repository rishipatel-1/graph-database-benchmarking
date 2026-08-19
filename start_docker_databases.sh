#!/bin/bash

echo "=========================================================="
echo " Starting Resource-Capped Graph Database Docker Containers"
echo " Specs: 0.5 vCPU | 256 MB RAM | 1 GB Disk Parity"
echo "=========================================================="

# 1. Neo4j
echo "[1/4] Launching Neo4j (0.5 vCPU, 256MB)..."
docker run -d --name benchmark-neo4j \
  --cpus="0.5" --memory="256m" \
  -p 7687:7687 -p 7474:7474 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:5-community

# 2. Memgraph
echo "[2/4] Launching Memgraph (0.5 vCPU, 256MB)..."
docker run -d --name benchmark-memgraph \
  --cpus="0.5" --memory="256m" \
  -p 7688:7687 \
  memgraph/memgraph

# 3. FalkorDB
echo "[3/4] Launching FalkorDB (0.5 vCPU, 256MB)..."
docker run -d --name benchmark-falkordb \
  --cpus="0.5" --memory="256m" \
  -p 6379:6379 \
  falkordb/falkordb:latest

# 4. ArangoDB
echo "[4/4] Launching ArangoDB (0.5 vCPU, 256MB)..."
docker run -d --name benchmark-arangodb \
  --cpus="0.5" --memory="256m" \
  -p 8529:8529 \
  -e ARANGO_ROOT_PASSWORD=password \
  arangodb/arangodb:latest

echo "=========================================================="
echo " All 4 comparison databases running with strict hardware caps!"
echo "=========================================================="
