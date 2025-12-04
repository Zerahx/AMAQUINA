"""
Testes para Engrenagem 3: Validadores de Contexto
"""

import pytest
from datetime import datetime
from delta_zero.core.engrenagem3_validadores import (
    ValidadorVWAP,
    ValidadorCurvaJuros,
    AnalisadorContexto,
    TickVWAP,
    ResultadoVWAP,
    PontoCurvaJuros,
    ResultadoCurvaJuros
)


class TestValidadorVWAP:
    """Testes para ValidadorVWAP"""

    def test_inicializacao(self, validador_vwap):
        """Testa inicialização do validador"""
        assert validador_vwap.threshold_afastamento_percent == 0.3
        assert len(validador_vwap.ticks) == 0

    def test_adicionar_tick(self, validador_vwap):
        """Testa adição de tick"""
        validador_vwap.adicionar_tick(datetime.now(), 5800.0, 100)
        assert len(validador_vwap.ticks) == 1
        assert validador_vwap._volume_total == 100

    def test_calcular_vwap_vazio(self, validador_vwap):
        """Testa VWAP com buffer vazio"""
        vwap = validador_vwap.calcular_vwap()
        assert vwap == 0.0

    def test_calcular_vwap_simples(self, validador_vwap):
        """Testa cálculo de VWAP simples"""
        agora = datetime.now()
        validador_vwap.adicionar_tick(agora, 5800.0, 100)
        validador_vwap.adicionar_tick(agora, 5810.0, 100)

        vwap = validador_vwap.calcular_vwap()
        # VWAP = (5800*100 + 5810*100) / 200 = 5805
        assert vwap == pytest.approx(5805.0)

    def test_calcular_vwap_ponderado(self, validador_vwap):
        """Testa VWAP ponderado por volume"""
        agora = datetime.now()
        validador_vwap.adicionar_tick(agora, 5800.0, 100)
        validador_vwap.adicionar_tick(agora, 5900.0, 300)

        vwap = validador_vwap.calcular_vwap()
        # VWAP = (5800*100 + 5900*300) / 400 = (580000 + 1770000) / 400 = 5875
        assert vwap == pytest.approx(5875.0)

    def test_analisar_sem_dados(self, validador_vwap):
        """Testa análise sem dados"""
        resultado = validador_vwap.analisar(5800.0)
        assert resultado.vwap == 0.0
        assert resultado.afastamento_excessivo is False

    def test_analisar_preco_acima_vwap(self, validador_vwap):
        """Testa análise com preço acima da VWAP"""
        agora = datetime.now()
        validador_vwap.adicionar_tick(agora, 5800.0, 1000)

        resultado = validador_vwap.analisar(5810.0)
        assert resultado.preco_acima_vwap is True
        assert resultado.distancia_pts > 0

    def test_analisar_preco_abaixo_vwap(self, validador_vwap):
        """Testa análise com preço abaixo da VWAP"""
        agora = datetime.now()
        validador_vwap.adicionar_tick(agora, 5800.0, 1000)

        resultado = validador_vwap.analisar(5790.0)
        assert resultado.preco_acima_vwap is False
        assert resultado.distancia_pts < 0

    def test_afastamento_excessivo(self, validador_vwap):
        """Testa detecção de afastamento excessivo"""
        agora = datetime.now()
        validador_vwap.adicionar_tick(agora, 5800.0, 1000)

        # 0.5% de afastamento (> 0.3% threshold)
        preco_distante = 5800.0 * 1.005
        resultado = validador_vwap.analisar(preco_distante)

        assert resultado.afastamento_excessivo is True

    def test_resetar(self, validador_vwap):
        """Testa reset do validador"""
        validador_vwap.adicionar_tick(datetime.now(), 5800.0, 100)
        validador_vwap.resetar()

        assert len(validador_vwap.ticks) == 0
        assert validador_vwap._volume_total == 0

    def test_calcular_vtc_dados_insuficientes(self, validador_vwap):
        """Testa VTC com dados insuficientes"""
        for i in range(5):
            validador_vwap.adicionar_tick(datetime.now(), 5800.0 + i, 100)

        vtc = validador_vwap.calcular_vtc()
        assert vtc is None  # Precisa de 10+ ticks

    def test_calcular_vtc_com_dados(self, validador_vwap):
        """Testa cálculo do VTC"""
        agora = datetime.now()
        for i in range(15):
            validador_vwap.adicionar_tick(agora, 5800.0 + i, 100)

        vtc = validador_vwap.calcular_vtc()
        assert vtc is not None
        assert isinstance(vtc, float)


class TestValidadorCurvaJuros:
    """Testes para ValidadorCurvaJuros"""

    def test_inicializacao(self, validador_curva):
        """Testa inicialização do validador"""
        assert validador_curva.threshold_achatamento_bps == 50.0
        assert validador_curva.di_curto_anterior is None

    def test_analisar_curva_normal(self, validador_curva, ponto_curva_curto, ponto_curva_longo):
        """Testa análise de curva normal (inclinada para cima)"""
        resultado = validador_curva.analisar_curva(ponto_curva_curto, ponto_curva_longo)

        # Spread = 12.5% - 11.0% = 1.5% = 150 bps
        assert resultado.spread_curto_longo_bps == pytest.approx(150.0)
        assert resultado.inclinacao == "NORMAL"

    def test_analisar_curva_invertida(self, validador_curva):
        """Testa análise de curva invertida"""
        curto = PontoCurvaJuros("DI1F26", 252, 12.0)
        longo = PontoCurvaJuros("DI1F30", 1260, 11.0)

        resultado = validador_curva.analisar_curva(curto, longo)
        assert resultado.inclinacao == "INVERTIDA"

    def test_analisar_curva_achatada(self, validador_curva):
        """Testa análise de curva achatada"""
        curto = PontoCurvaJuros("DI1F26", 252, 11.0)
        longo = PontoCurvaJuros("DI1F30", 1260, 11.2)  # Apenas 20 bps de spread

        resultado = validador_curva.analisar_curva(curto, longo)
        assert resultado.inclinacao == "ACHATADA"

    def test_variacao_di(self, validador_curva, ponto_curva_curto, ponto_curva_longo):
        """Testa cálculo de variação do DI"""
        # Primeira análise
        validador_curva.analisar_curva(ponto_curva_curto, ponto_curva_longo)

        # Segunda análise com taxa diferente
        curto_novo = PontoCurvaJuros("DI1F26", 252, 11.2)  # +0.2%
        resultado = validador_curva.analisar_curva(curto_novo, ponto_curva_longo)

        assert resultado.di_curto_variacao == pytest.approx(0.2)

    def test_pressao_cambio_venda(self, validador_curva):
        """Testa detecção de pressão de venda no câmbio"""
        # Setup: primeira análise
        curto1 = PontoCurvaJuros("DI1F26", 252, 11.0)
        longo1 = PontoCurvaJuros("DI1F30", 1260, 12.5)
        validador_curva.analisar_curva(curto1, longo1)

        # DI Longo cai forte, DI Curto estável => VENDA de dólar
        curto2 = PontoCurvaJuros("DI1F26", 252, 11.0)  # Estável
        longo2 = PontoCurvaJuros("DI1F30", 1260, 12.3)  # Caiu 20 bps

        resultado = validador_curva.analisar_curva(curto2, longo2)
        assert resultado.pressao_cambio == "VENDA"

    def test_detectar_divergencia_dolar_sobe_di_cai(self, validador_curva, ponto_curva_curto, ponto_curva_longo):
        """Testa detecção de divergência: dólar sobe mas DI cai"""
        # Análise da curva com DI Longo caindo
        validador_curva.analisar_curva(ponto_curva_curto, ponto_curva_longo)
        curto_novo = PontoCurvaJuros("DI1F26", 252, 11.0)
        longo_novo = PontoCurvaJuros("DI1F30", 1260, 12.3)
        resultado = validador_curva.analisar_curva(curto_novo, longo_novo)

        # Dólar subiu 0.5%
        divergencia = validador_curva.detectar_divergencia(resultado, 0.5)
        assert divergencia is True


class TestAnalisadorContexto:
    """Testes para AnalisadorContexto"""

    def test_inicializacao(self):
        """Testa inicialização do analisador"""
        analisador = AnalisadorContexto(
            threshold_afastamento_vwap=0.3,
            threshold_achatamento_curva=50.0
        )
        assert analisador.validador_vwap is not None
        assert analisador.validador_curva is not None

    def test_processar_tick(self):
        """Testa processamento de tick"""
        analisador = AnalisadorContexto()
        analisador.processar_tick(datetime.now(), 5800.0, 100)

        vwap = analisador.obter_vwap()
        assert vwap == 5800.0

    def test_validar_compra_permitida(self):
        """Testa validação de compra permitida"""
        analisador = AnalisadorContexto()
        agora = datetime.now()
        analisador.processar_tick(agora, 5800.0, 1000)

        # Preço abaixo da VWAP = compra permitida
        permitido, motivo = analisador.validar_compra(5790.0)
        assert permitido is True

    def test_validar_compra_bloqueada(self):
        """Testa bloqueio de compra quando muito acima da VWAP"""
        analisador = AnalisadorContexto(threshold_afastamento_vwap=0.2)
        agora = datetime.now()
        analisador.processar_tick(agora, 5800.0, 1000)

        # Preço 0.5% acima da VWAP = compra bloqueada
        preco_alto = 5800.0 * 1.005
        permitido, motivo = analisador.validar_compra(preco_alto)
        assert permitido is False
        assert "VWAP" in motivo

    def test_validar_venda_permitida(self):
        """Testa validação de venda permitida"""
        analisador = AnalisadorContexto()
        agora = datetime.now()
        analisador.processar_tick(agora, 5800.0, 1000)

        # Preço acima da VWAP = venda permitida
        permitido, motivo = analisador.validar_venda(5810.0)
        assert permitido is True

    def test_validar_venda_bloqueada(self):
        """Testa bloqueio de venda quando muito abaixo da VWAP"""
        analisador = AnalisadorContexto(threshold_afastamento_vwap=0.2)
        agora = datetime.now()
        analisador.processar_tick(agora, 5800.0, 1000)

        # Preço 0.5% abaixo da VWAP = venda bloqueada
        preco_baixo = 5800.0 * 0.995
        permitido, motivo = analisador.validar_venda(preco_baixo)
        assert permitido is False

    def test_resetar_vwap(self):
        """Testa reset do VWAP"""
        analisador = AnalisadorContexto()
        analisador.processar_tick(datetime.now(), 5800.0, 100)
        analisador.resetar_vwap()

        vwap = analisador.obter_vwap()
        assert vwap == 0.0
