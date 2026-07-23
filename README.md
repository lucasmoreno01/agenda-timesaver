# Agenda Médica

Aplicação web simples para autenticação e consulta de agendamentos médicos, criada para o desafio técnico TimeSaver.

## Tecnologias

- Python 3.12
- Flask
- SQLite
- HTML, CSS e JavaScript
- Tabulator para a tabela da agenda
- Docker e Docker Compose
- Pytest

## Como executar com Docker

```bash
cp .env.example .env
docker compose up --build
```

Acesse:

```text
http://localhost:5000
```

## Usuário de teste

- Usuário: `teste`
- E-mail: `teste@timersaver.com.br`
- Senha: `123456`

Esses dados podem ser alterados por variáveis de ambiente no `.env`.

## Como executar localmente

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

O banco SQLite é criado automaticamente na primeira execução, com usuário e agendamentos de exemplo.

## Exemplos de uso

1. Entre com o usuário `teste` e senha `123456`.
2. Consulte a lista inicial de agendamentos.
3. Busque por nome, CPF ou médico, por exemplo `Ana`, `123.456` ou `Helena`.
4. Pesquise um termo inexistente para ver a mensagem de nenhum registro encontrado.

## Testes

```bash
pytest
```

Os testes cobrem login válido e inválido, busca sem resultados e resposta da API com campos obrigatórios ausentes.

## Tratamento de falhas

A aplicação trata:

- credenciais inválidas;
- busca sem agendamentos;
- resposta vazia da API;
- resposta inválida da API;
- indisponibilidade da API;
- erro de conexão com banco;
- campos obrigatórios ausentes na resposta.

Para simular falhas da API, ajuste `MOCK_API_MODE`:

- `ok`
- `empty`
- `invalid`
- `unavailable`
- `missing_fields`

Exemplo:

```bash
MOCK_API_MODE=missing_fields python run.py
```

## Decisões técnicas

A API de agendamentos foi simulada dentro do próprio Flask por um endpoint HTTP separado (`/mock-api/appointments`). A tela principal consome `/api/appointments`, que por sua vez consulta esse endpoint via requisição HTTP, validando o formato da resposta antes de entregar os dados ao front-end.


