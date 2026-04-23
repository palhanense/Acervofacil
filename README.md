# Acervo facil

Aplicacao web para extracao e consolidacao de numeros CNJ a partir de arquivos de acervo enviados em lote.

## Contexto
Este projeto foi desenvolvido dentro da **Coreplan Tecnologia** para apoiar o trabalho operacional das procuradorias.

Na rotina atual, muitos acervos chegam em arquivos montados manualmente (como `.docx`, `.xls` e `.xlsx`). Esses arquivos precisam ser tratados para que os processos sejam cadastrados corretamente no sistema interno.

## Objetivo
Receber arquivos de acervo produzidos manualmente pelas procuradorias e processar esses dados para viabilizar a implementacao correta do cadastro de processos no sistema.

## O que a aplicacao faz
- Recebe upload multiplo de arquivos `.docx`, `.xls` e `.xlsx`
- Extrai numeros de processo no padrao CNJ
- Processa cada arquivo em rotina independente (falha em um arquivo nao interrompe os demais)
- Exibe relatorio por documento com total de processos encontrados
- Mostra indicadores gerais (processados, unicos, falhas, ignorados e duplicados)
- Permite baixar arquivo `.txt` consolidado
- Permite escolher se o `.txt` final deve incluir ou nao duplicados

## Stack
- Backend: FastAPI (Python)
- Frontend: HTML + CSS + JavaScript
- Leitura de arquivos: `python-docx`, `pandas`, `openpyxl`, `xlrd`

## Execucao local
1. Instalar dependencias:
```bash
pip install -r requirements.txt
```

2. Subir a aplicacao:
```bash
python -m uvicorn web_app:app --host 127.0.0.1 --port 8000
```

3. Acessar:
- http://127.0.0.1:8000

## Execucao com Docker
```bash
docker compose up -d --build
```

Acessar:
- http://localhost:8000

Para parar:
```bash
docker compose down
```

## Estrutura principal
- `web_app.py`: API e regras de processamento
- `frontend/`: interface web
- `requirements.txt`: dependencias Python
- `Dockerfile` e `docker-compose.yml`: containerizacao
