"""Regressões específicas do destino e filtros do Maranhão."""
import datetime as dt
from pathlib import Path
import pytest
import yaml
from plantao_ma import coletar, renderizar, simulacao


def test_cadastro_ma_e_filtro_inmet(monkeypatch):
    places = coletar.locais()
    assert len(places) == 217
    assert all(str(p['ibge']).startswith('21') for p in places)
    requested = []
    class Response:
        def json(self):
            return {'hoje':[{'id':1,'municipios':'Vitória - ES (3205309)'},
                            {'id':2,'municipios':'São Luís - MA (2111300)'}], 'futuro':[]}
        content=b'<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><status>Test</status></alert>'
    def get(url,params=None):
        requested.append(url)
        return Response()
    monkeypatch.setattr(coletar,'obter',get)
    coletar.avisos_inmet(dt.datetime.now(dt.timezone.utc))
    assert any(u.endswith('/2') for u in requested)
    assert not any(u.endswith('/1') for u in requested)


def test_legenda_alerta_ma_sem_hashtags(tmp_path,monkeypatch):
    monkeypatch.setattr(renderizar,'OUT',tmp_path)
    script=renderizar.roteiro(simulacao.consulta_simulada())
    assert '@previsaoma' in script['legenda']
    assert '#' not in script['legenda']
    assert script['simulacao'] is True


def test_identidade_e_historia_isoladas():
    config=yaml.safe_load(Path('config/estado.yaml').read_text())
    assert config['handle']=='previsaoma'
    assert config['uf']=='MA'
    assert not any(config['hashtags'].values())
    assert config['duracao_max_s']==120


@pytest.fixture
def canal(monkeypatch):
    """Configuração real do Maranhão (a bateria do motor usa a de referência)."""
    from src.previsao import estado
    monkeypatch.setenv('PREVISAO_CONFIG_DIR',str(Path('config').resolve()))
    estado.limpar_cache();yield estado;estado.limpar_cache()


def test_regioes_e_nome_novo_de_ribeiraozinho():
    config=yaml.safe_load(Path('config/estado.yaml').read_text())
    onde={i:r['rotulo'] for r in config['regioes'] for i in r['ids']}
    assert len(onde)==217
    assert (onde['pinheiro'],onde['trizidela_do_vale'],onde['timon'],onde['balsas'])==('Baixada','Mearim','Itapecuru e Cocais','Sul')
    # Governador Edison Lobão virou Ribeirãozinho do Maranhão (IBGE).
    p=next(p for p in yaml.safe_load(Path('config/locais.yaml').read_text())['locations'] if p['id']=='ribeiraozinho_do_maranhao')
    assert p['ibge']==2104552 and 'Governador Edison Lobão' in p['aliases']


def test_rodizio_passa_por_todos_os_municipios(canal):
    from src.previsao import rodizio
    estado=canal;config=estado.carregar()
    regioes={r[0]:r for r in estado.regioes(todas=True)}
    reg={'municipios':{}}
    for n in range(60):
        d=dt.date(2027,1,1)+dt.timedelta(days=n)
        for turno in ('manha','noite'):
            quadro=[regioes[r] for r in estado.quadro_do_turno(turno,d)]
            for mid in rodizio.escolher(quadro,d,turno,reg).values():
                reg['municipios'][mid]={'ultima':d.isoformat()}
    assert len(reg['municipios'])==217


def _bloco(data,**cidades):
    return {'date':data,'locations':[dict(id=k,name=n,**v) for k,(n,v) in cidades.items()]}


def test_peculiaridade_so_entra_com_dado_que_sustenta(canal):
    from src.previsao.editorial.peculiaridades import escolher
    seco=_bloco('2027-02-10',sao_luis=('São Luís',dict(rain_mm=0,max_c=31)))
    assert escolher(seco) is None
    chuva=_bloco('2027-02-10',pedreiras=('Pedreiras',dict(rain_mm=30,max_c=30)))
    achadas={escolher(dict(chuva,date=f'2027-02-{d:02d}'))['id'] for d in range(1,20)}
    assert achadas=={'rio_mearim','inverno'}
    agosto=_bloco('2027-08-10',balsas=('Balsas',dict(rain_mm=0,max_c=37)))
    assert escolher(agosto)['id'] in {'sul_seca','estiagem'}
    sem_dado=_bloco('2027-08-10',balsas=('Balsas',dict(rain_mm=None,max_c=37)))
    assert escolher(sem_dado)['id']=='estiagem'


def test_ferry_exige_vento(canal):
    from src.previsao.editorial.peculiaridades import _cidade,carregar
    regra=next(r for r in carregar() if r['id']=='ferry_cujupe')
    def slz(v): return [dict(id='sao_luis',name='São Luís',rain_mm=0,wind_max_kmh=v)]
    assert _cidade(regra,slz(35)) and not _cidade(regra,slz(18))


def test_regioes_das_frases_existem_no_quadro(canal):
    from src.previsao.editorial.peculiaridades import carregar
    rotulos={r[0] for r in canal.regioes(todas=True)}
    assert all(set(f['regioes'])<=rotulos for f in carregar())


def test_frase_regional_tambem_no_formato_contraste(canal):
    from src.previsao.editorial.peculiaridades import incluir,linha_legenda
    snap={'forecast':{'today':_bloco('2027-02-10',pedreiras=('Pedreiras',dict(rain_mm=30,max_c=30)))}}
    b=[dict(tipo='nenhum',fala='a'),dict(tipo='resumo',fala='b',dados={}),dict(tipo='cta',fala='c')]
    novo=incluir(b,snap,'chove_onde')
    assert [x['tipo'] for x in novo]==['nenhum','nenhum','resumo','cta']
    assert novo[1]['legenda'] in linha_legenda(snap,'chove_onde')
    assert incluir(novo,snap,'chove_onde')==novo      # não repete
    assert incluir(b,snap,'fim_de_semana')==b


def test_seca_tem_e_fechado_so_na_voz(canal):
    from src.previsao.editorial.peculiaridades import batida_regional
    b=[batida_regional(_bloco(f'2027-08-{d:02d}',balsas=('Balsas',dict(rain_mm=0,max_c=37))),False) for d in range(1,9)]
    alvo=[x for x in b if x['dados']['regional']=='sul_seca']
    assert alvo and all('sêca' in x['fala'] and 'da seca' in x['legenda'] for x in alvo)


def test_quadro_alterna_as_regioes_de_um_dia_para_o_outro(canal):
    estado=canal;todas={r[0] for r in estado.regioes(todas=True)}
    assert len(todas)==13
    for n in range(10):
        d=dt.date(2026,12,30)+dt.timedelta(days=n);amanha=d+dt.timedelta(days=1)
        manha,noite=(set(estado.quadro_do_turno(t,d)) for t in ('manha','noite'))
        assert manha|noite==todas                                   # o dia tem todas
        assert manha|set(estado.quadro_do_turno('manha',amanha))==todas   # só a manhã, em 2 dias
        assert noite|set(estado.quadro_do_turno('noite',amanha))==todas   # só a noite, em 2 dias
        assert manha&set(estado.quadro_do_turno('manha',amanha))=={'Grande São Luís'}


def test_cenario_do_maranhao_em_todos_os_ceus(canal):
    import sys, xml.dom.minidom as xml
    sys.path.insert(0,'hyperframes')
    import compor
    assert canal.cenario()=='maranhao'
    for ceu in compor.CEUS:
        xml.parseString(compor.paisagem(ceu,'qd').strip())
