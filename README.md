# AgroMind — Sistema de Gestão para Confinamento Bovino

Sistema ERP completo para pequeno/médio produtor de gado de corte em confinamento, com assistente IA integrado via Ollama.

## Funcionalidades

- **Gestão de animais** — cadastro, pesagens, venda, controle por lote
- **Controle de estoque** — insumos, movimentações, alertas de nível mínimo
- **Controle financeiro** — receitas, despesas por categoria, lucro real
- **Relatórios** — GMD, lucro por lote, análise financeira
- **Chat IA** — interação via linguagem natural com Ollama local
  - Execução de Python para cálculos precisos
  - Renderização de dashboards em HTML
  - Streaming ao vivo das respostas

## Requisitos

- Python 3.11+
- [Ollama](https://ollama.ai/) instalado e rodando localmente

## Instalação

```bash
git clone https://github.com/AlexC2624/code_race_26.git
cd code_race_26

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# edite .env com suas configurações

ollama pull llama3.2

python run.py
```

Acesse em: http://localhost:5000

## Configuração (.env)

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | dev-key | Chave Flask (mude em produção) |
| `DATABASE_PATH` | agromind.db | Caminho do banco SQLite |
| `OLLAMA_URL` | http://localhost:11434 | URL do Ollama |
| `OLLAMA_MODEL` | llama3.2 | Modelo a usar |
| `PYTHON_EXEC_TIMEOUT` | 15 | Timeout do executor Python (segundos) |

## API REST

### Animais
- `GET /api/animais/` — listar (query: `status`, `lote_id`)
- `POST /api/animais/` — cadastrar
- `GET /api/animais/<id>` — detalhar com histórico de pesagens
- `PUT /api/animais/<id>` — atualizar
- `POST /api/animais/<id>/pesagem` — registrar pesagem
- `POST /api/animais/<id>/venda` — registrar venda
- `GET /api/animais/lotes` — listar lotes
- `POST /api/animais/lotes` — criar lote

### Estoque
- `GET /api/estoque/` — listar insumos
- `POST /api/estoque/` — cadastrar insumo
- `POST /api/estoque/<id>/movimentacao` — entrada/saída/ajuste
- `GET /api/estoque/alertas` — insumos abaixo do mínimo

### Financeiro
- `GET /api/financeiro/` — listar lançamentos
- `POST /api/financeiro/` — registrar lançamento
- `GET /api/financeiro/resumo` — resumo por mês
- `GET /api/financeiro/lucro-por-lote` — lucro por lote

### Relatórios
- `GET /api/relatorios/dashboard` — indicadores gerais
- `GET /api/relatorios/animais` — relatório com GMD
- `GET /api/relatorios/financeiro` — análise financeira por período
- `GET /api/relatorios/estoque` — situação do estoque

### Chat
- `POST /chat/stream` — stream SSE com Ollama
- `POST /chat/execute` — executar bloco Python
- `POST /chat/clear` — limpar histórico
- `GET /chat/context` — contexto atual da fazenda

## Uso do Chat

O assistente entende linguagem natural:

> "Cadastre o boi brinco 001, raça Nelore, 380kg, lote A"
> "Qual o lucro real do mês passado?"
> "Crie um gráfico HTML com a evolução do peso médio"
> "Calcule o GMD médio dos animais do lote B"

### Ferramentas do Chat

**Python (cálculos automáticos):**
```python
#!exec
custo_total = 15000
receita = 28000
lucro = receita - custo_total
margem = (lucro / receita) * 100
print(f"Lucro: R$ {lucro:,.2f} | Margem: {margem:.1f}%")
```

**HTML (dashboards visuais):**
```html
<div style="background:#1e293b;padding:20px;border-radius:12px">
  <h2 style="color:#22d3ee">Dashboard</h2>
  ...
</div>
```
