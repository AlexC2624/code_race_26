from flask import Blueprint, request, jsonify
from ..database import get_db
from datetime import date

bp = Blueprint('animais', __name__)


@bp.route('/', methods=['GET'])
def listar():
    db = get_db()
    status = request.args.get('status', 'ativo')
    lote_id = request.args.get('lote_id')
    query = "SELECT a.*, l.nome as lote_nome FROM animais a LEFT JOIN lotes l ON a.lote_id=l.id WHERE 1=1"
    params = []
    if status != 'todos':
        query += " AND a.status=?"
        params.append(status)
    if lote_id:
        query += " AND a.lote_id=?"
        params.append(lote_id)
    query += " ORDER BY a.id DESC"
    rows = db.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route('/', methods=['POST'])
def cadastrar():
    d = request.json
    if not d.get('brinco') or not d.get('peso_entrada'):
        return jsonify({'erro': 'brinco e peso_entrada são obrigatórios'}), 400
    db = get_db()
    try:
        db.execute("""
            INSERT INTO animais (brinco, nome, raca, sexo, peso_entrada, peso_atual,
                data_entrada, lote_id, status, preco_compra, observacoes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            d['brinco'], d.get('nome'), d.get('raca', 'Nelore'),
            d.get('sexo', 'M'), d['peso_entrada'],
            d.get('peso_atual', d['peso_entrada']),
            d.get('data_entrada', str(date.today())),
            d.get('lote_id'), 'ativo',
            d.get('preco_compra'), d.get('observacoes')
        ))
        db.commit()
        if d.get('preco_compra'):
            db.execute("""
                INSERT INTO financeiro (tipo, categoria, descricao, valor, data, lote_id)
                VALUES ('despesa','compra_animal',?,?,?,?)
            """, (
                f"Compra animal brinco {d['brinco']}",
                float(d['preco_compra']),
                d.get('data_entrada', str(date.today())),
                d.get('lote_id')
            ))
            db.commit()
    except Exception as e:
        return jsonify({'erro': str(e)}), 400
    return jsonify({'ok': True, 'brinco': d['brinco']}), 201


@bp.route('/<int:animal_id>', methods=['GET'])
def detalhar(animal_id):
    db = get_db()
    animal = db.execute(
        "SELECT a.*, l.nome as lote_nome FROM animais a LEFT JOIN lotes l ON a.lote_id=l.id WHERE a.id=?",
        (animal_id,)
    ).fetchone()
    if not animal:
        return jsonify({'erro': 'não encontrado'}), 404
    pesagens = db.execute(
        "SELECT * FROM pesagens WHERE animal_id=? ORDER BY data DESC",
        (animal_id,)
    ).fetchall()
    return jsonify({'animal': dict(animal), 'pesagens': [dict(p) for p in pesagens]})


@bp.route('/<int:animal_id>', methods=['PUT'])
def atualizar(animal_id):
    d = request.json
    db = get_db()
    campos = []
    valores = []
    for campo in ['nome', 'raca', 'sexo', 'peso_atual', 'lote_id', 'status', 'data_saida', 'observacoes']:
        if campo in d:
            campos.append(f"{campo}=?")
            valores.append(d[campo])
    if not campos:
        return jsonify({'erro': 'nenhum campo para atualizar'}), 400
    valores.append(animal_id)
    db.execute(f"UPDATE animais SET {', '.join(campos)} WHERE id=?", valores)
    db.commit()
    return jsonify({'ok': True})


@bp.route('/<int:animal_id>/pesagem', methods=['POST'])
def registrar_pesagem(animal_id):
    d = request.json
    if not d.get('peso'):
        return jsonify({'erro': 'peso obrigatório'}), 400
    db = get_db()
    db.execute(
        "INSERT INTO pesagens (animal_id, peso, data, observacao) VALUES (?,?,?,?)",
        (animal_id, d['peso'], d.get('data', str(date.today())), d.get('observacao'))
    )
    db.execute("UPDATE animais SET peso_atual=? WHERE id=?", (d['peso'], animal_id))
    db.commit()
    return jsonify({'ok': True})


@bp.route('/<int:animal_id>/venda', methods=['POST'])
def registrar_venda(animal_id):
    d = request.json
    if not d.get('valor'):
        return jsonify({'erro': 'valor obrigatório'}), 400
    db = get_db()
    animal = db.execute("SELECT * FROM animais WHERE id=?", (animal_id,)).fetchone()
    if not animal:
        return jsonify({'erro': 'animal não encontrado'}), 404
    hoje = str(date.today())
    db.execute("UPDATE animais SET status='vendido', data_saida=? WHERE id=?",
               (d.get('data', hoje), animal_id))
    db.execute("""
        INSERT INTO financeiro (tipo, categoria, descricao, valor, data, animal_id, lote_id)
        VALUES ('receita','venda_animal',?,?,?,?,?)
    """, (
        f"Venda animal brinco {animal['brinco']}",
        float(d['valor']),
        d.get('data', hoje),
        animal_id,
        animal['lote_id']
    ))
    db.commit()
    return jsonify({'ok': True})


@bp.route('/lotes', methods=['GET'])
def listar_lotes():
    db = get_db()
    rows = db.execute("""
        SELECT l.*, COUNT(a.id) as total_animais, AVG(a.peso_atual) as peso_medio
        FROM lotes l LEFT JOIN animais a ON a.lote_id=l.id AND a.status='ativo'
        GROUP BY l.id ORDER BY l.id DESC
    """).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route('/lotes', methods=['POST'])
def criar_lote():
    d = request.json
    if not d.get('nome'):
        return jsonify({'erro': 'nome obrigatório'}), 400
    db = get_db()
    db.execute(
        "INSERT INTO lotes (nome, data_abertura, objetivo_peso, observacoes) VALUES (?,?,?,?)",
        (d['nome'], d.get('data_abertura', str(date.today())),
         d.get('objetivo_peso'), d.get('observacoes'))
    )
    db.commit()
    return jsonify({'ok': True}), 201
