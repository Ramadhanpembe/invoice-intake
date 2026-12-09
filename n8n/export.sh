#!/bin/bash 
cd "$(dirname "$0")"
docker compose exec -T n8n n8n export:workflow --id=rDi0DbDAWsgTYgJV --pretty --output=/home/node/workflows/invoice-intake.json
