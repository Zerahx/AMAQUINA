"""
Testes para Engrenagem 4: Matriz de Decisão
"""

import pytest
from delta_zero.core.engrenagem4_sinais import (
    TipoSinal,
    NivelConfianca,
    CondicaoSinal,
    Sinal,
    ProtocoloVenda,
    ProtocoloCompra,
    ProtocoloEspera,
    MatrizDecisao
)
from delta_zero.core.engrenagem2_calculo import NucleoMatematico, ResultadoCalculos
from delta_zero.core.engrenagem3_validadores import ValidadorVWAP, ResultadoVWAP


class TestTipoSinal:
    """Testes para TipoSinal"""

    def test_tipos_existem(self):
        """Testa que todos os tipos existem"""
        assert TipoSinal.COMPRA.value == "COMPRA"
        assert TipoSinal.VENDA.value == "VENDA"
        assert TipoSinal.ESPERA.value == "ESPERA"


class TestNivelConfianca:
    """Testes para NivelConfianca"""

    def test_niveis_existem(self):
        """Testa que todos os níveis existem"""
        assert NivelConfianca.MUITO_ALTO.value == "MUITO_ALTO"
        assert NivelConfianca.ALTO.value == "ALTO"
        assert NivelConfianca.MEDIO.value == "MEDIO"
        assert NivelConfianca.BAIXO.value == "BAIXO"
        assert NivelConfianca.NULO.value == "NULO"


class TestCondicaoSinal:
    """Testes para CondicaoSinal"""

    def test_criar_condicao(self):
        """Testa criação de condição"""
        condicao = CondicaoSinal(
            nome="Teste",
            ativa=True,
            descricao="Descrição teste",
            valor_atual=100.0,
            valor_referencia=90.0
        )

        assert condicao.nome == "Teste"
        assert condicao.ativa is True
        assert condicao.valor_atual == 100.0


class TestSinal:
    """Testes para Sinal"""

    def test_score_calculado(self):
        """Testa cálculo do score"""
        sinal = Sinal(
            tipo=TipoSinal.COMPRA,
            confianca=NivelConfianca.ALTO,
            num_condicoes_ativas=3,
            total_condicoes=4,
            condicoes=[],
            preco_entrada_sugerido=5800.0,
            preco_alvo_tp=5850.0,
            preco_stop_loss=5750.0,
            motivo_principal="Teste",
            alertas=[]
        )

        assert sinal.score == pytest.approx(0.75)

    def test_deve_operar_true(self):
        """Testa que deve operar com 3+ condições"""
        sinal = Sinal(
            tipo=TipoSinal.COMPRA,
            confianca=NivelConfianca.ALTO,
            num_condicoes_ativas=3,
            total_condicoes=4,
            condicoes=[],
            preco_entrada_sugerido=5800.0,
            preco_alvo_tp=5850.0,
            preco_stop_loss=5750.0,
            motivo_principal="Teste",
            alertas=[]
        )

        assert sinal.deve_operar is True

    def test_deve_operar_false(self):
        """Testa que não deve operar com < 3 condições"""
        sinal = Sinal(
            tipo=TipoSinal.ESPERA,
            confianca=NivelConfianca.MEDIO,
            num_condicoes_ativas=2,
            total_condicoes=4,
            condicoes=[],
            preco_entrada_sugerido=5800.0,
            preco_alvo_tp=5800.0,
            preco_stop_loss=5800.0,
            motivo_principal="Teste",
            alertas=[]
        )

        assert sinal.deve_operar is False


class TestProtocoloVenda:
    """Testes para ProtocoloVenda"""

    def test_inicializacao(self):
        """Testa inicialização do protocolo"""
        protocolo = ProtocoloVenda(
            threshold_spread_justo=10.0,
            threshold_delta_juros_bps=15.0,
            threshold_afastamento_vwap=0.2
        )

        assert protocolo.threshold_spread == 10.0
        assert protocolo.threshold_juros == 15.0

    def test_avaliar_condicoes(self, snapshot_caro, nucleo_matematico, validador_vwap):
        """Testa avaliação de condições de venda"""
        from datetime import datetime

        # Simular dados VWAP
        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5850.0, 100)

        calculos = nucleo_matematico.processar(snapshot_caro)
        vwap_result = validador_vwap.analisar(5901.0)

        protocolo = ProtocoloVenda()
        condicoes = protocolo.avaliar(calculos, vwap_result)

        assert len(condicoes) == 4
        assert all(isinstance(c, CondicaoSinal) for c in condicoes)

    def test_calcular_niveis(self, snapshot_caro, nucleo_matematico, validador_vwap):
        """Testa cálculo de níveis de entrada/alvo/stop"""
        from datetime import datetime

        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5850.0, 100)

        calculos = nucleo_matematico.processar(snapshot_caro)
        vwap_result = validador_vwap.analisar(5901.0)

        protocolo = ProtocoloVenda()
        entrada, alvo, stop = protocolo.calcular_niveis(calculos, vwap_result)

        # Entrada = preço atual
        assert entrada == calculos.preco_atual
        # Alvo < Entrada (venda visa queda)
        assert alvo < entrada
        # Stop > Entrada (stop loss acima)
        assert stop > entrada


class TestProtocoloCompra:
    """Testes para ProtocoloCompra"""

    def test_inicializacao(self):
        """Testa inicialização do protocolo"""
        protocolo = ProtocoloCompra(
            threshold_spread_justo=10.0,
            threshold_delta_juros_bps=15.0,
            threshold_afastamento_vwap=0.2
        )

        assert protocolo.threshold_spread == 10.0

    def test_avaliar_condicoes(self, snapshot_barato, nucleo_matematico, validador_vwap):
        """Testa avaliação de condições de compra"""
        from datetime import datetime

        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5750.0, 100)

        calculos = nucleo_matematico.processar(snapshot_barato)
        vwap_result = validador_vwap.analisar(5701.0)

        protocolo = ProtocoloCompra()
        condicoes = protocolo.avaliar(calculos, vwap_result)

        assert len(condicoes) == 4

    def test_calcular_niveis(self, snapshot_barato, nucleo_matematico, validador_vwap):
        """Testa cálculo de níveis para compra"""
        from datetime import datetime

        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5750.0, 100)

        calculos = nucleo_matematico.processar(snapshot_barato)
        vwap_result = validador_vwap.analisar(5701.0)

        protocolo = ProtocoloCompra()
        entrada, alvo, stop = protocolo.calcular_niveis(calculos, vwap_result)

        # Entrada = preço atual
        assert entrada == calculos.preco_atual
        # Alvo > Entrada (compra visa alta)
        assert alvo > entrada
        # Stop < Entrada (stop loss abaixo)
        assert stop < entrada


class TestProtocoloEspera:
    """Testes para ProtocoloEspera"""

    def test_inicializacao(self):
        """Testa inicialização do protocolo"""
        protocolo = ProtocoloEspera(
            threshold_vol_minima=5.0,
            threshold_delta_juros_max_bps=10.0
        )

        assert protocolo.threshold_vol == 5.0

    def test_deve_esperar_zona_ruido(self, snapshot_mercado, nucleo_matematico):
        """Testa detecção de zona de ruído (< 1σ)"""
        calculos = nucleo_matematico.processar(snapshot_mercado)

        protocolo = ProtocoloEspera()
        deve_esperar, motivos = protocolo.deve_esperar(calculos)

        # Preço próximo da referência = zona de ruído
        assert "ruído" in motivos[0].lower() or len(motivos) >= 2


class TestMatrizDecisao:
    """Testes para MatrizDecisao"""

    def test_inicializacao(self, matriz_decisao):
        """Testa inicialização da matriz"""
        assert matriz_decisao.protocolo_venda is not None
        assert matriz_decisao.protocolo_compra is not None
        assert matriz_decisao.protocolo_espera is not None

    def test_gerar_sinal_espera(self, nucleo_matematico, validador_vwap, matriz_decisao):
        """Testa geração de sinal de espera em condições neutras"""
        from datetime import datetime, date
        from delta_zero.core.engrenagem1_ingestao import TickData, MarketSnapshot

        # Criar snapshot com valores neutros (preço = fair value aproximado)
        tick = TickData(
            timestamp=datetime.now(),
            bid=5800.0,
            ask=5802.0,
            last=5801.0,
            volume=1000
        )

        # Usar spot em pontos WDO (não em R$) para evitar distorção de juros
        snapshot_neutro = MarketSnapshot(
            timestamp=datetime.now(),
            wdo_tick=tick,
            spot_brl=5777.0,  # Fair value aproximado com taxas atuais
            dias_uteis=21,
            data_vencimento=date(2025, 1, 2),
            taxa_di_percent=11.0,
            taxa_ext_percent=4.5,
            volatilidade_implicita_anual=15.0,
            volume_acumulado=50000
        )

        # VWAP igual ao preço atual
        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5801.0, 100)

        calculos = nucleo_matematico.processar(snapshot_neutro)
        vwap_result = validador_vwap.analisar(5801.0)

        sinal = matriz_decisao.gerar_sinal(calculos, vwap_result)

        # Verificar que sinal foi gerado corretamente
        assert sinal is not None
        assert isinstance(sinal.tipo, TipoSinal)
        # Em condições neutras com sigma baixo, deve ser ESPERA ou sinal fraco
        assert sinal.num_condicoes_ativas <= 2 or sinal.tipo == TipoSinal.ESPERA

    def test_gerar_sinal_estrutura(self, snapshot_caro, nucleo_matematico, validador_vwap, matriz_decisao):
        """Testa que sinal tem estrutura correta"""
        from datetime import datetime

        for i in range(10):
            validador_vwap.adicionar_tick(datetime.now(), 5850.0, 100)

        calculos = nucleo_matematico.processar(snapshot_caro)
        vwap_result = validador_vwap.analisar(5901.0)

        sinal = matriz_decisao.gerar_sinal(calculos, vwap_result)

        assert isinstance(sinal, Sinal)
        assert isinstance(sinal.tipo, TipoSinal)
        assert isinstance(sinal.confianca, NivelConfianca)
        assert sinal.preco_entrada_sugerido > 0

    def test_mapear_confianca(self, matriz_decisao):
        """Testa mapeamento de condições para confiança"""
        assert matriz_decisao._mapear_confianca(4, 4) == NivelConfianca.MUITO_ALTO
        assert matriz_decisao._mapear_confianca(3, 4) == NivelConfianca.ALTO
        assert matriz_decisao._mapear_confianca(2, 4) == NivelConfianca.MEDIO
        assert matriz_decisao._mapear_confianca(1, 4) == NivelConfianca.BAIXO
        assert matriz_decisao._mapear_confianca(0, 4) == NivelConfianca.NULO
