#!/bin/bash

echo "🔄 Parando serviços..."

# Mata processos do backend e frontend
lsof -ti:8000,5173,8080,9099,9199,4000,4400,4500,5001 2>/dev/null | xargs kill -9 2>/dev/null
sleep 1

echo "🧹 Limpando caches e logs..."
rm -f *.log
rm -rf frontend/node_modules/.vite
rm -rf .firebase/hosting.*.cache

echo "✅ Portas liberadas e caches limpos. Iniciando serviços..."
pnpm dev:emulator
