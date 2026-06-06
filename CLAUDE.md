# AgroMind — Contexto para Claude Code

## O que é este projeto
ERP para confinamento bovino com chat IA integrado (Ollama local). O usuário interage exclusivamente pelo chat — o sistema processa linguagem natural e executa operações de gestão.

## Stack
- **Backend**: Flask 3, SQLite (sem ORM — SQL direto via `sqlite3`)
- **IA**: Ollama local (modelo configurável via `.env`)
- **Frontend**: HTML/CSS/JS vanilla — sem framework, mobile-first

## Estrutura
```
app/
  __init__.py        # create_app factory
  database.py        # get_db(), init_db(), get_farm_context()
  routes/
    main.py          # serve index.html
    animais.py       # CRUD animais + lotes + pesagens
    estoque.py       # CRUD insumos + movimentações
    financeiro.py    # lançamentos + resumo + lucro por lote
    relatorios.py    # relatórios agregados
    chat.py          # /chat/stream (SSE), /chat/execute
  services/
    ollama_service.py  # stream_chat(), build_system_prompt()
    executor.py        # execute_python() — sandbox com timeout
  static/
    css/main.css     # todo o CSS — dark theme, mobile-first
    js/app.js        # todo o JS — chat, SSE, markdown, HTML render
  templates/
    index.html       # single page app
```

## Como rodar
```bash
source venv/bin/activate
python run.py
```

## Banco de dados
SQLite em `agromind.db`. Tabelas: `animais`, `lotes`, `pesagens`, `insumos`, `movimentacoes_estoque`, `financeiro`.

## Executor Python
`app/services/executor.py` — executa código no sandbox com builtins restritos + `math` + `statistics`. Timeout via thread. Bloqueados: `import`, `open`, `os`, `sys`, `subprocess`.

## Chat com ferramentas
- Blocos `\`\`\`python\n#!exec\n...\`\`\`` são executados automaticamente após o stream
- Blocos `\`\`\`html` são renderizados como iframe inline no frontend
- Botão "Executar" aparece em qualquer bloco Python

## Convenções
- Sem ORM — SQL puro com `sqlite3`
- Sem comentários óbvios no código
- Português no código de usuário (mensagens, labels), inglês nos nomes de variáveis/funções
- CSS: variáveis CSS para tema, classe `.hidden` para ocultar elementos
