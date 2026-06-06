import io
import math
import statistics
import threading
from contextlib import redirect_stdout, redirect_stderr


_SAFE_BUILTINS = {
    'print': print, 'range': range, 'len': len, 'sum': sum,
    'min': min, 'max': max, 'abs': abs, 'round': round,
    'int': int, 'float': float, 'str': str, 'bool': bool,
    'list': list, 'dict': dict, 'tuple': tuple, 'set': set,
    'enumerate': enumerate, 'zip': zip, 'map': map, 'filter': filter,
    'sorted': sorted, 'reversed': reversed, 'isinstance': isinstance,
    'format': format, 'repr': repr, 'type': type,
    '__import__': None,
}

_SAFE_GLOBALS = {
    '__builtins__': _SAFE_BUILTINS,
    'math': math,
    'statistics': statistics,
}

_BLOCKED = ['import', '__import__', 'open', 'exec', 'eval', 'compile',
            'os', 'sys', 'subprocess', 'socket', '__class__', '__bases__']


def execute_python(code: str, context: dict = None, timeout: int = 15) -> dict:
    code_lower = code.lower()
    for blocked in _BLOCKED:
        if blocked in code_lower and blocked not in ('exec', 'eval'):
            if blocked in code:
                return {'success': False, 'error': f'Operação bloqueada por segurança: {blocked}'}

    safe_globals = dict(_SAFE_GLOBALS)
    if context:
        safe_globals.update(context)

    stdout_buf = io.StringIO()
    result = {'success': False, 'output': '', 'error': ''}

    def _run():
        try:
            with redirect_stdout(stdout_buf):
                exec(compile(code, '<agromind>', 'exec'), safe_globals)
            result['success'] = True
            result['output'] = stdout_buf.getvalue()
        except Exception as e:
            result['error'] = f"{type(e).__name__}: {e}"

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    thread.join(timeout=timeout)

    if thread.is_alive():
        return {'success': False, 'error': f'Timeout após {timeout}s'}

    return result
