# Persistência de Dados em Desenvolvimento

## Problema Resolvido

Os dados do Firebase Emulator agora são persistidos entre reinicializações do servidor de desenvolvimento.

## Como Funciona

### Diretório de Dados

- **`.firebase-data/`**: Armazena todos os dados do Firestore Emulator
- Este diretório é versionado no Git para que toda a equipe tenha os mesmos dados de teste

### Script de Restart Melhorado

O `restart.sh` agora:

1. Envia `SIGINT` (Ctrl+C) ao Firebase Emulator para permitir export gracioso
2. Aguarda 3 segundos para o export completar
3. Mata processos restantes nas portas
4. Garante que `.firebase-data/` existe
5. Reinicia todos os serviços

### Uso

```bash
./restart.sh
```

### Backup Manual

Para criar um backup dos dados atuais:

```bash
cp -r .firebase-data .firebase-data-backup-$(date +%Y%m%d-%H%M%S)
```

### Restaurar Backup

```bash
rm -rf .firebase-data
cp -r .firebase-data-backup-YYYYMMDD-HHMMSS .firebase-data
./restart.sh
```

## Importante

- **Sempre use `./restart.sh`** em vez de `Ctrl+C` direto no terminal
- Isso garante que os dados sejam exportados antes de parar o emulator
- Se você matar o processo com `kill -9`, os dados desde o último export serão perdidos
