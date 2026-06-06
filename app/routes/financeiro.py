from flask import Blueprint, request, jsonify
from ..database import get_db
from datetime import date

bp = Blueprint('financeiro', __name__)

CATEGORIAS_RECEITA = ['venda_animal', 'outros_receita']
CATEGORIAS_DESPESA = [
    'compra_animal', 'racao', 'medicamento', 'mineral', 'sal',
    'mao_de_obra', 'energia', 'agua', 'manutencao', 'transporte',
    'veterinario', 'outros_despesa'
]


@bp.route('/', methods=['GET'])
def listar():
    db = get_db()
    tipo = request.args.get('tipo')
    mes = request.args.get('mes')
    lote_id = request.args.get('lote_id')
    limit = int(request.args.get('limit', 100))

    query = """
        SELECT f.*, a.brinco as animal_brinco, l.nome as lote_nome
        FROM financeiro f
        LEFT JOIN animais a ON f.animal_id=a.id
        LEFT JOIN lotes l ON f.lote_id=l.id
        WHERE 1=1
    """
    params = []
    if tipo:
        query += " AND f.tipo=?"
        params.append(tipo)
    if mes:
        query += " AND strftime('%Y-%m', f.data)=?"
        params.append(mes)
    if lote_id:
        query += " AND f.lote_id=?"
        params.append(lote_id)
    query += " ORDER BY f.data DESC, f.id DESC LIMIT ?"
    params.append(limit)
    rows = db.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route('/', methods=['POST'])
def registrar():
    d = request.json
    if not all(k in d for k in ['tipo', 'categoria', 'descricao', 'valor']):
        return jsonify({'erro': 'tipo, categoria, descricao e valor são obrigatórios'}), 400
    db = get_db()
    db.execute("""
        INSERT INTO financeiro (tipo, categoria, descricao, valor, data, animal_id, lote_id, observacao)
        VALUES (?,?,?,?,?,?,?,?)
    """, (
        d['tipo'], d['categoria'], d['descricao'],
        float(d['valor']),
        d.get('data', str(date.today())),
        d.get('animal_id'), d.get('lote_id'), d.get('observacao')
    ))
    db.commit()
    return jsonify({'ok': True}), 201


@bp.route('/resumo', methods=['GET'])
def resumo():
    db = get_db()
    mes = request.args.get('mes', str(date.today())[:7])

    por_categoria = db.execute("""
        SELECT tipo, categoria, SUM(valor) as total, COUNT(*) as qtd
        FROM financeiro
        WHERE strftime('%Y-%m', data)=?
        GROUP BY tipo, categoria
        ORDER BY tipo, total DESC
    """, (mes,)).fetchall()

    totais = db.execute("""
        SELECT
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas
        FROM financeiro WHERE strftime('%Y-%m', data)=?
    """, (mes,)).fetchone()

    historico_mensal = db.execute("""
        SELECT strftime('%Y-%m', data) as mes,
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas
        FROM financeiro
        GROUP BY mes ORDER BY mes DESC LIMIT 12
    """).fetchall()

    return jsonify({
        'mes': mes,
        'receitas': totais['receitas'] or 0,
        'despesas': totais['despesas'] or 0,
        'lucro': (totais['receitas'] or 0) - (totais['despesas'] or 0),
        'por_categoria': [dict(r) for r in por_categoria],
        'historico_mensal': [dict(r) for r in historico_mensal],
    })


@bp.route('/lucro-por-lote', methods=['GET'])
def lucro_por_lote():
    db = get_db()
    rows = db.execute("""
        SELECT l.id, l.nome, l.status,
            SUM(CASE WHEN f.tipo='receita' THEN f.valor ELSE 0 END) as receitas,
            SUM(CASE WHEN f.tipo='despesa' THEN f.valor ELSE 0 END) as despesas,
            COUNT(DISTINCT CASE WHEN a.status='ativo' THEN a.id END) as animais_ativos,
            COUNT(DISTINCT CASE WHEN a.status='vendido' THEN a.id END) as animais_vendidos
        FROM lotes l
        LEFT JOIN financeiro f ON f.lote_id=l.id
        LEFT JOIN animais a ON a.lote_id=l.id
        GROUP BY l.id ORDER BY l.id DESC
    """).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d['lucro'] = d['receitas'] - d['despesas']
        result.append(d)
    return jsonify(result)


@bp.route('/categorias', methods=['GET'])
def categorias():
    return jsonify({
        'receita': CATEGORIAS_RECEITA,
        'despesa': CATEGORIAS_DESPESA
    })
