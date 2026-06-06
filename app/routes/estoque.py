from flask import Blueprint, request, jsonify
from ..database import get_db
from datetime import date

bp = Blueprint('estoque', __name__)


@bp.route('/', methods=['GET'])
def listar():
    db = get_db()
    categoria = request.args.get('categoria')
    query = "SELECT * FROM insumos WHERE 1=1"
    params = []
    if categoria:
        query += " AND categoria=?"
        params.append(categoria)
    query += " ORDER BY nome"
    rows = db.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route('/', methods=['POST'])
def cadastrar():
    d = request.json
    if not d.get('nome') or not d.get('categoria') or not d.get('unidade'):
        return jsonify({'erro': 'nome, categoria e unidade são obrigatórios'}), 400
    db = get_db()
    db.execute("""
        INSERT INTO insumos (nome, categoria, unidade, quantidade_atual, quantidade_minima, preco_unitario, fornecedor)
        VALUES (?,?,?,?,?,?,?)
    """, (
        d['nome'], d['categoria'], d['unidade'],
        d.get('quantidade_atual', 0), d.get('quantidade_minima', 0),
        d.get('preco_unitario', 0), d.get('fornecedor')
    ))
    db.commit()
    return jsonify({'ok': True}), 201


@bp.route('/<int:insumo_id>', methods=['PUT'])
def atualizar(insumo_id):
    d = request.json
    db = get_db()
    campos = []
    valores = []
    for campo in ['nome', 'categoria', 'unidade', 'quantidade_minima', 'preco_unitario', 'fornecedor']:
        if campo in d:
            campos.append(f"{campo}=?")
            valores.append(d[campo])
    if campos:
        valores.append(insumo_id)
        db.execute(f"UPDATE insumos SET {', '.join(campos)} WHERE id=?", valores)
        db.commit()
    return jsonify({'ok': True})


@bp.route('/<int:insumo_id>/movimentacao', methods=['POST'])
def movimentar(insumo_id):
    d = request.json
    if not d.get('tipo') or not d.get('quantidade'):
        return jsonify({'erro': 'tipo e quantidade obrigatórios'}), 400
    db = get_db()
    insumo = db.execute("SELECT * FROM insumos WHERE id=?", (insumo_id,)).fetchone()
    if not insumo:
        return jsonify({'erro': 'insumo não encontrado'}), 404

    qtd = float(d['quantidade'])
    tipo = d['tipo']
    nova_qtd = insumo['quantidade_atual']

    if tipo == 'entrada':
        nova_qtd += qtd
    elif tipo == 'saida':
        if qtd > insumo['quantidade_atual']:
            return jsonify({'erro': 'quantidade insuficiente em estoque'}), 400
        nova_qtd -= qtd
    else:
        nova_qtd = qtd

    db.execute(
        "INSERT INTO movimentacoes_estoque (insumo_id, tipo, quantidade, custo_unitario, data, lote_id, observacao) VALUES (?,?,?,?,?,?,?)",
        (insumo_id, tipo, qtd, d.get('custo_unitario'), d.get('data', str(date.today())),
         d.get('lote_id'), d.get('observacao'))
    )
    db.execute("UPDATE insumos SET quantidade_atual=? WHERE id=?", (nova_qtd, insumo_id))

    if tipo == 'entrada' and d.get('custo_unitario'):
        db.execute("""
            INSERT INTO financeiro (tipo, categoria, descricao, valor, data, lote_id)
            VALUES ('despesa',?,?,?,?,?)
        """, (
            insumo['categoria'],
            f"Compra {insumo['nome']} ({qtd} {insumo['unidade']})",
            qtd * float(d['custo_unitario']),
            d.get('data', str(date.today())),
            d.get('lote_id')
        ))

    db.commit()
    return jsonify({'ok': True, 'quantidade_atual': nova_qtd})


@bp.route('/movimentacoes', methods=['GET'])
def historico():
    db = get_db()
    insumo_id = request.args.get('insumo_id')
    limit = request.args.get('limit', 50)
    query = """
        SELECT m.*, i.nome as insumo_nome, i.unidade
        FROM movimentacoes_estoque m JOIN insumos i ON m.insumo_id=i.id
        WHERE 1=1
    """
    params = []
    if insumo_id:
        query += " AND m.insumo_id=?"
        params.append(insumo_id)
    query += " ORDER BY m.id DESC LIMIT ?"
    params.append(limit)
    rows = db.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route('/alertas', methods=['GET'])
def alertas():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM insumos WHERE quantidade_atual <= quantidade_minima AND quantidade_minima > 0 ORDER BY nome"
    ).fetchall()
    return jsonify([dict(r) for r in rows])
