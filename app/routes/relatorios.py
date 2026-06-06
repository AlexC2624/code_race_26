from flask import Blueprint, jsonify, request
from ..database import get_db
from datetime import date

bp = Blueprint('relatorios', __name__)


@bp.route('/dashboard', methods=['GET'])
def dashboard():
    from ..database import get_farm_context
    return jsonify(get_farm_context())


@bp.route('/animais', methods=['GET'])
def relatorio_animais():
    db = get_db()
    rows = db.execute("""
        SELECT
            a.brinco, a.raca, a.sexo, a.peso_entrada, a.peso_atual,
            a.data_entrada, a.data_saida, a.status,
            l.nome as lote_nome,
            (a.peso_atual - a.peso_entrada) as ganho_peso,
            julianday(COALESCE(a.data_saida, date('now'))) - julianday(a.data_entrada) as dias_confinamento
        FROM animais a
        LEFT JOIN lotes l ON a.lote_id=l.id
        ORDER BY a.id DESC
    """).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        dias = d.get('dias_confinamento') or 1
        d['gmd'] = round(d['ganho_peso'] / dias, 3) if dias > 0 else 0
        result.append(d)
    return jsonify(result)


@bp.route('/financeiro', methods=['GET'])
def relatorio_financeiro():
    db = get_db()
    mes_inicio = request.args.get('de', '2020-01')
    mes_fim = request.args.get('ate', str(date.today())[:7])

    mensal = db.execute("""
        SELECT strftime('%Y-%m', data) as mes,
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas
        FROM financeiro
        WHERE strftime('%Y-%m', data) BETWEEN ? AND ?
        GROUP BY mes ORDER BY mes
    """, (mes_inicio, mes_fim)).fetchall()

    por_categoria = db.execute("""
        SELECT tipo, categoria,
            SUM(valor) as total,
            COUNT(*) as qtd
        FROM financeiro
        WHERE strftime('%Y-%m', data) BETWEEN ? AND ?
        GROUP BY tipo, categoria ORDER BY tipo, total DESC
    """, (mes_inicio, mes_fim)).fetchall()

    totais = db.execute("""
        SELECT
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas
        FROM financeiro
        WHERE strftime('%Y-%m', data) BETWEEN ? AND ?
    """, (mes_inicio, mes_fim)).fetchone()

    return jsonify({
        'periodo': {'de': mes_inicio, 'ate': mes_fim},
        'totais': dict(totais),
        'lucro': (totais['receitas'] or 0) - (totais['despesas'] or 0),
        'mensal': [dict(r) for r in mensal],
        'por_categoria': [dict(r) for r in por_categoria],
    })


@bp.route('/lucro-animal', methods=['GET'])
def lucro_por_animal():
    db = get_db()
    rows = db.execute("""
        SELECT
            a.id, a.brinco, a.raca, a.status,
            a.peso_entrada, a.peso_atual,
            a.preco_compra,
            SUM(CASE WHEN f.tipo='receita' THEN f.valor ELSE 0 END) as receitas,
            SUM(CASE WHEN f.tipo='despesa' THEN f.valor ELSE 0 END) as despesas
        FROM animais a
        LEFT JOIN financeiro f ON f.animal_id=a.id
        GROUP BY a.id
        ORDER BY a.id DESC
    """).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d['lucro_direto'] = d['receitas'] - d['despesas']
        result.append(d)
    return jsonify(result)


@bp.route('/estoque', methods=['GET'])
def relatorio_estoque():
    db = get_db()
    rows = db.execute("""
        SELECT i.*,
            (i.quantidade_atual * i.preco_unitario) as valor_total,
            CASE WHEN i.quantidade_minima > 0 AND i.quantidade_atual <= i.quantidade_minima
                THEN 'crítico' ELSE 'ok' END as situacao
        FROM insumos i ORDER BY i.categoria, i.nome
    """).fetchall()
    total_estoque = db.execute(
        "SELECT SUM(quantidade_atual * preco_unitario) as total FROM insumos"
    ).fetchone()
    return jsonify({
        'insumos': [dict(r) for r in rows],
        'valor_total_estoque': total_estoque['total'] or 0,
    })
