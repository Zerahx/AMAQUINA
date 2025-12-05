"""
Testes para Engrenagem 1: Ingestão de Dados
"""

import pytest
from datetime import datetime, date, timedelta
from delta_zero.core.engrenagem1_ingestao import (
    TickData,
    MarketSnapshot,
    SincronizadorTemporal,
    CalculadoraDiasUteis,
    GerenciadorDados
)


class TestTickData:
    """Testes para TickData"""

    def test_criacao_tick(self, tick_basico):
        """Testa criação básica de tick"""
        assert tick_basico.bid == 5800.0
        assert tick_basico.ask == 5801.0
        assert tick_basico.last == 5800.5
        assert tick_basico.volume == 100

    def test_mid_price(self, tick_basico):
        """Testa cálculo do mid price"""
        expected_mid = (5800.0 + 5801.0) / 2
        assert tick_basico.mid == expected_mid

    def test_mid_price_spread_grande(self):
        """Testa mid price com spread grande"""
        tick = TickData(
            timestamp=datetime.now(),
            bid=5750.0,
            ask=5850.0,
            last=5800.0,
            volume=50
        )
        assert tick.mid == 5800.0


class TestMarketSnapshot:
    """Testes para MarketSnapshot"""

    def test_criacao_snapshot(self, snapshot_mercado):
        """Testa criação de snapshot"""
        assert snapshot_mercado.spot_brl == 5.75
        assert snapshot_mercado.dias_uteis == 21
        assert snapshot_mercado.taxa_di_percent == 11.0
        assert snapshot_mercado.taxa_ext_percent == 4.5

    def test_preco_wdo(self, snapshot_mercado):
        """Testa acesso ao preço WDO via mid"""
        expected = (5800.0 + 5802.0) / 2
        assert snapshot_mercado.preco_wdo == expected

    def test_taxa_di_decimal(self, snapshot_mercado):
        """Testa conversão da taxa DI para decimal"""
        assert snapshot_mercado.taxa_di_decimal == 0.11

    def test_taxa_ext_decimal(self, snapshot_mercado):
        """Testa conversão da taxa externa para decimal"""
        assert snapshot_mercado.taxa_ext_decimal == 0.045


class TestSincronizadorTemporal:
    """Testes para SincronizadorTemporal"""

    def test_inicializacao(self):
        """Testa inicialização do sincronizador"""
        sinc = SincronizadorTemporal(janela_ms=500, max_buffer=100)
        assert sinc.janela_ms == 500
        assert sinc.max_buffer == 100

    def test_adicionar_tick_wdo(self, tick_basico):
        """Testa adição de tick ao buffer"""
        sinc = SincronizadorTemporal()
        sinc.adicionar_tick_wdo(tick_basico)
        assert len(sinc.buffer_wdo) == 1

    def test_obter_preco_sincronizado_vazio(self):
        """Testa obtenção de preço com buffer vazio"""
        sinc = SincronizadorTemporal()
        resultado = sinc.obter_preco_sincronizado_wdo()
        assert resultado is None

    def test_obter_preco_sincronizado_com_dados(self, tick_basico):
        """Testa obtenção de preço sincronizado"""
        sinc = SincronizadorTemporal()
        sinc.adicionar_tick_wdo(tick_basico)
        resultado = sinc.obter_preco_sincronizado_wdo()
        assert resultado is not None
        assert resultado.bid == tick_basico.bid

    def test_media_multiplos_ticks(self):
        """Testa média de múltiplos ticks"""
        sinc = SincronizadorTemporal(janela_ms=1000)
        agora = datetime.now()

        for i in range(3):
            tick = TickData(
                timestamp=agora,
                bid=5800.0 + i,
                ask=5802.0 + i,
                last=5801.0 + i,
                volume=100
            )
            sinc.adicionar_tick_wdo(tick)

        resultado = sinc.obter_preco_sincronizado_wdo()
        # Média: (5800 + 5801 + 5802) / 3 = 5801
        assert resultado is not None
        assert resultado.bid == 5801.0

    def test_sincronizador_spot(self):
        """Testa sincronização do spot"""
        sinc = SincronizadorTemporal()
        agora = datetime.now()
        sinc.adicionar_tick_spot(agora, 5.75)
        sinc.adicionar_tick_spot(agora, 5.76)

        resultado = sinc.obter_preco_sincronizado_spot()
        assert resultado is not None
        assert resultado == pytest.approx(5.755)


class TestCalculadoraDiasUteis:
    """Testes para CalculadoraDiasUteis"""

    def test_dia_util_segunda(self):
        """Testa que segunda é dia útil"""
        # 2024-12-02 é uma segunda-feira
        data = date(2024, 12, 2)
        assert CalculadoraDiasUteis.eh_dia_util(data) is True

    def test_dia_nao_util_sabado(self):
        """Testa que sábado não é dia útil"""
        # 2024-12-07 é um sábado
        data = date(2024, 12, 7)
        assert CalculadoraDiasUteis.eh_dia_util(data) is False

    def test_dia_nao_util_feriado(self):
        """Testa que feriado não é dia útil"""
        natal = date(2024, 12, 25)
        assert CalculadoraDiasUteis.eh_dia_util(natal) is False

    def test_calcular_dias_uteis(self):
        """Testa cálculo de dias úteis entre datas"""
        inicio = date(2024, 12, 2)  # Segunda
        fim = date(2024, 12, 6)     # Sexta
        dias = CalculadoraDiasUteis.calcular_dias_uteis(inicio, fim)
        assert dias == 4  # Seg, Ter, Qua, Qui (sexta exclusive)

    def test_proximo_dia_util(self):
        """Testa obtenção do próximo dia útil"""
        sexta = date(2024, 12, 6)
        proximo = CalculadoraDiasUteis.proximo_dia_util(sexta)
        # Próximo dia útil após sexta é segunda
        assert proximo == date(2024, 12, 9)

    def test_primeiro_dia_util_mes(self):
        """Testa primeiro dia útil do mês"""
        # Janeiro 2025: dia 1 é quarta (dia útil)
        primeiro = CalculadoraDiasUteis.primeiro_dia_util_mes(2025, 1)
        assert primeiro == date(2025, 1, 2)  # 1º é feriado (Ano Novo)

    def test_calcular_vencimento_wdo(self):
        """Testa cálculo do vencimento do WDO"""
        referencia = date(2024, 12, 15)
        vencimento = CalculadoraDiasUteis.calcular_vencimento_wdo(referencia)
        # Vencimento é primeiro dia útil de janeiro 2025
        assert vencimento.month == 1
        assert vencimento.year == 2025


class TestGerenciadorDados:
    """Testes para GerenciadorDados"""

    def test_inicializacao(self, gerenciador_dados):
        """Testa inicialização do gerenciador"""
        assert gerenciador_dados._taxa_di_atual == 11.0
        assert gerenciador_dados._taxa_ext_atual == 4.5

    def test_atualizar_taxa_di(self, gerenciador_dados):
        """Testa atualização da taxa DI"""
        gerenciador_dados.atualizar_taxa_di(12.5)
        assert gerenciador_dados._taxa_di_atual == 12.5

    def test_atualizar_taxa_externa(self, gerenciador_dados):
        """Testa atualização da taxa externa"""
        gerenciador_dados.atualizar_taxa_externa(5.0)
        assert gerenciador_dados._taxa_ext_atual == 5.0

    def test_processar_tick_wdo(self, gerenciador_dados, tick_basico):
        """Testa processamento de tick WDO"""
        gerenciador_dados.processar_tick_wdo(tick_basico)
        assert len(gerenciador_dados.sincronizador.buffer_wdo) == 1

    def test_obter_snapshot_sem_dados(self, gerenciador_dados):
        """Testa obtenção de snapshot sem dados"""
        resultado = gerenciador_dados.obter_snapshot_mercado()
        assert resultado is None

    def test_obter_snapshot_com_dados(self, gerenciador_dados, tick_basico):
        """Testa obtenção de snapshot com dados"""
        gerenciador_dados.processar_tick_wdo(tick_basico)
        resultado = gerenciador_dados.obter_snapshot_mercado(spot_brl=5.75)
        assert resultado is not None
        assert resultado.spot_brl == 5.75
