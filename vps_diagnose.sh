#!/bin/bash
# Script de Diagnóstico e Correção Completa
# Salva resultados em arquivo local

REPORT="/tmp/vps_report.txt"
VPS="julio@187.77.35.74"

echo "🔍 DIAGNÓSTICO E CORREÇÃO - $(date)" > $REPORT

echo "=== ETAPA 1: DISCO ===" >> $REPORT
ssh -p 22 $VPS 'df -h /' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 2: DOCKER DISK USAGE ===" >> $REPORT
ssh -p 22 $VPS 'docker system df' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 3: MAIORES DIRETÓRIOS ===" >> $REPORT
ssh -p 22 $VPS 'du -sh /var/lib/docker/* 2>/dev/null | sort -rh | head -10' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 4: IMAGENS DOCKER ===" >> $REPORT
ssh -p 22 $VPS 'docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 5: VOLUMES ===" >> $REPORT
ssh -p 22 $VPS 'docker volume ls' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 6: CONTAINERS (TODOS) ===" >> $REPORT
ssh -p 22 $VPS 'docker ps -a --format "table {{.Names}}\t{{.Status}}"' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 7: LOGS GRANDES ===" >> $REPORT
ssh -p 22 $VPS 'find /var/lib/docker/containers -name "*.log" -size +10M 2>/dev/null | head -10' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 8: BACKUPS ===" >> $REPORT
ssh -p 22 $VPS 'du -sh /home/julio/backup_* 2>/dev/null | sort -rh' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 9: HOME USAGE ===" >> $REPORT
ssh -p 22 $VPS 'du -sh /home/julio/* 2>/dev/null | sort -rh | head -10' >> $REPORT 2>&1

echo "" >> $REPORT
echo "=== ETAPA 10: DANGLING IMAGES ===" >> $REPORT
ssh -p 22 $VPS 'docker images -f "dangling=true" --format "{{.Repository}}:{{.Tag}} {{.Size}}"' >> $REPORT 2>&1

echo "📄 Relatório salvo em: $REPORT"
cat $REPORT