import requests
import json
from flask import current_app


def stream_chat(messages: list, system_prompt: str = None):
    url = current_app.config['OLLAMA_URL']
    model = current_app.config['OLLAMA_MODEL']

    payload = {
        'model': model,
        'messages': messages,
        'stream': True,
        'options': {
            'temperature': 0.7,
            'num_predict': 2048,
        }
    }
    if system_prompt:
        payload['system'] = system_prompt

    try:
        with requests.post(f'{url}/api/chat', json=payload, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        content = data.get('message', {}).get('content', '')
                        if content:
                            yield content
                        if data.get('done'):
                            break
                    except json.JSONDecodeError:
                        continue
    except requests.exceptions.ConnectionError:
        yield '\n\n[Erro: Ollama não está rodando. Inicie com `ollama serve`]'
    except requests.exceptions.Timeout:
        yield '\n\n[Erro: timeout na resposta do modelo]'
    except Exception as e:
        yield f'\n\n[Erro: {str(e)}]'


def list_models():
    url = current_app.config['OLLAMA_URL']
    try:
        resp = requests.get(f'{url}/api/tags', timeout=5)
        resp.raise_for_status()
        return [m['name'] for m in resp.json().get('models', [])]
    except Exception:
        return []


def build_system_prompt(farm_context: dict) -> str:
    ctx = farm_context
    animais_info = f"{ctx['animais_ativos']} animais ativos (peso médio: {ctx['peso_medio']} kg)"
    financeiro_info = (
        f"Receitas totais: R$ {ctx['receitas_total']:,.2f} | "
        f"Despesas totais: R$ {ctx['despesas_total']:,.2f} | "
        f"Lucro total: R$ {ctx['lucro_total']:,.2f}"
    )
    financeiro_mes = (
        f"Este mês — Receitas: R$ {ctx['receitas_mes']:,.2f} | "
        f"Despesas: R$ {ctx['despesas_mes']:,.2f} | "
        f"Resultado: R$ {ctx['lucro_mes']:,.2f}"
    )

    criticos = ""
    if ctx['insumos_criticos']:
        itens = [f"  - {i['nome']} ({i['quantidade_atual']} {i['unidade']} restantes)" for i in ctx['insumos_criticos']]
        criticos = "⚠️ ESTOQUE CRÍTICO:\n" + "\n".join(itens) + "\n"

    return f"""Você é o AgroMind, assistente inteligente para gestão de confinamento bovino.
Hoje é {ctx['data_hoje']}. Responda sempre em português, seja direto e use dados reais.

═══ SITUAÇÃO DA FAZENDA ═══
🐄 Animais: {animais_info}
🏷️  Lotes ativos: {ctx['lotes_ativos']}
💰 Financeiro: {financeiro_info}
📅 {financeiro_mes}
📦 Alertas de estoque: {ctx['estoque_alertas']} insumo(s) abaixo do mínimo
{criticos}
═══ FERRAMENTAS DISPONÍVEIS ═══

Você pode executar Python para cálculos precisos usando este formato EXATO:
```python
#!exec
# seu código aqui — use print() para mostrar resultados
resultado = 100 * 2.5
print(f"Resultado: R$ {{resultado:.2f}}")
```

Você pode criar dashboards e relatórios visuais em HTML:
```html
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:10px;font-family:sans-serif;background:#0f172a;color:#e2e8f0">
<!-- seu conteúdo aqui -->
</body>
</html>
```

REGRAS:
- Use Python (#!exec) para qualquer cálculo financeiro ou matemático
- Use HTML para tabelas, gráficos e dashboards visuais
- Ao cadastrar ou atualizar dados, responda com JSON entre tags <ACTION> e </ACTION>
- Seja conciso — evite repetir o que o usuário já sabe
- Se dados estiverem faltando no contexto, diga que precisa ser informado
"""
