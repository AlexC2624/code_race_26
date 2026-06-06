import json
import re
from flask import Blueprint, request, jsonify, Response, stream_with_context, session, current_app
from ..database import get_farm_context
from ..services.ollama_service import stream_chat, build_system_prompt, list_models
from ..services.executor import execute_python

bp = Blueprint('chat', __name__)

_PYTHON_BLOCK = re.compile(r'```python\s*\n#!exec\n(.*?)```', re.DOTALL)


def _extract_python_blocks(text: str) -> list[str]:
    return _PYTHON_BLOCK.findall(text)


@bp.route('/stream', methods=['POST'])
def chat_stream():
    data = request.json or {}
    msg = data.get('message', '').strip()
    if not msg:
        return jsonify({'erro': 'mensagem vazia'}), 400

    history = list(session.get('history', []))
    history.append({'role': 'user', 'content': msg})

    farm = get_farm_context()
    system_prompt = build_system_prompt(farm)

    def generate():
        full_text = ''
        try:
            for chunk in stream_chat(history, system_prompt):
                full_text += chunk
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
            return

        exec_blocks = _extract_python_blocks(full_text)
        exec_results = []

        if exec_blocks:
            timeout = current_app.config['PYTHON_EXEC_TIMEOUT']
            for code in exec_blocks:
                result = execute_python(code.strip(), timeout=timeout)
                exec_results.append(result)

        yield f"data: {json.dumps({'done': True, 'exec_results': exec_results})}\n\n"

        session['history'] = (history + [{'role': 'assistant', 'content': full_text}])[-30:]

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}
    )


@bp.route('/execute', methods=['POST'])
def execute_code():
    data = request.json or {}
    code = data.get('code', '').strip()
    if not code:
        return jsonify({'erro': 'código vazio'}), 400
    timeout = current_app.config['PYTHON_EXEC_TIMEOUT']
    result = execute_python(code, timeout=timeout)
    return jsonify(result)


@bp.route('/clear', methods=['POST'])
def clear_history():
    session.pop('history', None)
    return jsonify({'ok': True})


@bp.route('/context', methods=['GET'])
def get_context():
    farm = get_farm_context()
    return jsonify(farm)


@bp.route('/models', methods=['GET'])
def get_models():
    return jsonify({'models': list_models()})
