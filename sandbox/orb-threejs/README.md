# Orb Three.js Sandbox

Sandbox independente para testar uma versao da Orb em Three.js sem mexer no frontend principal.

## Como rodar

1. Entre na pasta:

```bash
cd /Users/juliocezar/Dev/personal/PsicoSecretary$/sandbox/orb-threejs
```

2. Suba um servidor estatico simples:

```bash
python3 -m http.server 4173
```

3. Abra no navegador:

```text
http://localhost:4173
```

## Observacoes

- Esta pasta e totalmente isolada do app principal.
- O `main.js` importa `three` via CDN, sem instalar dependencias no projeto.
- A Orb esta em camadas: manchas Rorschach internas + tecido sobreposto + casco de vidro.
- Esta versao prioriza a leitura frontal da Orb oficial (sem camera orbitando como planeta).
- Textura usada: `assets/rorschach_fabric_v2.png` (copiada do frontend principal para fidelidade visual).
- Estados testados: `idle`, `listening`, `thinking`, `speaking`, `success`, `error`.
