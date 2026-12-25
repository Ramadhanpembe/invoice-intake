#!/bin/bash 
cd "$(dirname "$0")"
docker compose exec -T n8n n8n export:workflow --id=rDi0DbDAWsgTYgJV --pretty --output=/home/node/workflows/invoice-intake.json
docker compose exec -T n8n n8n export:workflow --id=GmuC0YGOnYgYV9sI --pretty --output=/home/node/workflows/invoice-intake-errors.json
docker compose exec -T n8n n8n export:workflow --id=7mp0J67paQbfuLjB --pretty --output=/home/node/workflows/post-bill.json
