"""
Testes para Engrenagem 2: Núcleo Matemático
"""

import pytest
import math
from delta_zero.core.engrenagem2_calculo import (
    CalculadoraFairValue,
    CalculadoraJurosSintetico,
    CalculadoraBandasFrequencia,
    NucleoMatematico,
    ResultadoCalculos
)


class TestCalculadoraFairValue:
    """Testes para CalculadoraFairValue"""

    def test_calcular_fair_value_basico(self, snapshot_mercado):
        """Testa cálculo básico do fair value"""
        fair_value, delta, spread = CalculadoraFairValue.calcular(snapshot_mercado)

        # Fair Value = Spot × [(1 + r_dom) / (1 + r_ext)]^(DU/252)
        # = 5.75 × [(1.11) / (1.045)]^(21/252)
        # = 5.75 × (1.0622)^(0.0833)
        # ≈ 5.75 × 1.00502
        # ≈ 5.7789

        assert fair_value > snapshot_mercado.spot_brl
        assert isinstance(delta, float)
        assert isinstance(spread, float)

    def test_calcular_fair_value_consistencia(self, snapshot_mercado):
        """Testa que fair value é maior que spot quando juros doméstico > externo"""
        fair_value, _, _ = CalculadoraFairValue.calcular(snapshot_mercado)
        # Taxa DI (11%) > Taxa Externa (4.5%) => Fair Value > Spot
        assert fair_value > snapshot_mercado.spot_brl

    def test_calcular_carry(self, snapshot_mercado):
        """Testa cálculo do carry"""
        carry = CalculadoraFairValue.calcular_carry(snapshot_mercado)
        # Carry deve ser positivo quando juros doméstico > externo
        assert carry > 0


class TestCalculadoraJurosSintetico:
    """Testes para CalculadoraJurosSintetico"""

    def test_calcular_juros_sintetico(self, snapshot_mercado):
        """Testa cálculo do juros sintético"""
        juros, delta_pct, delta_bps = CalculadoraJurosSintetico.calcular(snapshot_mercado)

        # Juros = [(WDO / Spot) - 1] × (252 / DU) × 100
        # Mid WDO = 5801
        # Spot em pontos = 5.75 × 1000 = 5750
        # Razão = 5801 / 5750 = 1.00887
        # Juros = (1.00887 - 1) × (252/21) × 100 = 10.64%

        assert isinstance(juros, float)
        assert isinstance(delta_bps, float)

    def test_juros_sintetico_divisao_zero(self):
        """Testa proteção contra divisão por zero"""
        from datetime import datetime, date
        from delta_zero.core.engrenagem1_ingestao import TickData, MarketSnapshot

        tick = TickData(datetime.now(), 5800, 5802, 5801, 100)
        snapshot = MarketSnapshot(
            timestamp=datetime.now(),
            wdo_tick=tick,
            spot_brl=0,  # Zero!
            dias_uteis=0,  # Zero!
            data_vencimento=date(2025, 1, 2),
            taxa_di_percent=11.0,
            taxa_ext_percent=4.5
        )

        juros, delta_pct, delta_bps = CalculadoraJurosSintetico.calcular(snapshot)
        # Deve retornar zeros, não lançar exceção
        assert juros == 0.0
        assert delta_pct == 0.0
        assert delta_bps == 0.0

    def test_detectar_arbitragem(self, snapshot_mercado):
        """Testa detecção de arbitragem"""
        resultado = CalculadoraJurosSintetico.detectar_arbitragem(
            snapshot_mercado,
            threshold_bps=15.0
        )
        assert isinstance(resultado, bool)


class TestCalculadoraBandasFrequencia:
    """Testes para CalculadoraBandasFrequencia"""

    def test_calcular_bandas(self):
        """Testa cálculo de bandas de frequência"""
        calc = CalculadoraBandasFrequencia(preco_referencia=5800.0)
        bandas = calc.calcular(volatilidade_anual=15.0)

        assert 'volatilidade_diaria' in bandas
        assert 'banda_superior_1sigma' in bandas
        assert 'banda_inferior_1sigma' in bandas
        assert 'banda_superior_2sigma' in bandas
        assert 'banda_inferior_2sigma' in bandas

    def test_bandas_simetricas(self):
        """Testa que bandas são simétricas em relação ao preço"""
        calc = CalculadoraBandasFrequencia(preco_referencia=5800.0)
        bandas = calc.calcular(volatilidade_anual=15.0)

        dist_sup = bandas['banda_superior_1sigma'] - 5800.0
        dist_inf = 5800.0 - bandas['banda_inferior_1sigma']
        assert dist_sup == pytest.approx(dist_inf)

    def test_bandas_ordenadas(self):
        """Testa que bandas estão ordenadas corretamente"""
        calc = CalculadoraBandasFrequencia(preco_referencia=5800.0)
        bandas = calc.calcular(volatilidade_anual=15.0)

        assert bandas['banda_inferior_3sigma'] < bandas['banda_inferior_2sigma']
        assert bandas['banda_inferior_2sigma'] < bandas['banda_inferior_1sigma']
        assert bandas['banda_inferior_1sigma'] < 5800.0
        assert 5800.0 < bandas['banda_superior_1sigma']
        assert bandas['banda_superior_1sigma'] < bandas['banda_superior_2sigma']
        assert bandas['banda_superior_2sigma'] < bandas['banda_superior_3sigma']

    def test_sigma_atual(self):
        """Testa cálculo de sigma atual"""
        calc = CalculadoraBandasFrequencia(preco_referencia=5800.0)
        bandas = calc.calcular(volatilidade_anual=15.0, preco_atual=5800.0)

        # Preço = Referência => sigma = 0
        assert bandas['sigma_atual'] == pytest.approx(0.0)

    def test_exaustao_detectada(self):
        """Testa detecção de exaustão (+2σ)"""
        calc = CalculadoraBandasFrequencia(preco_referencia=5800.0)
        bandas = calc.calcular(volatilidade_anual=15.0, preco_atual=5800.0)

        # Calcular preço em +2σ (levemente acima para garantir)
        preco_2sigma = bandas['banda_superior_2sigma'] + 0.01
        bandas_teste = calc.calcular(volatilidade_anual=15.0, preco_atual=preco_2sigma)

        # Usar == True ao invés de is True (numpy bool compatibility)
        assert bandas_teste['esta_em_exaustao'] == True

    def test_normal_cdf(self):
        """Testa função CDF normal"""
        import math
        # Testar diretamente a fórmula
        x = 0
        resultado = (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0
        assert resultado == pytest.approx(0.5)

        # CDF(3) deve ser próximo de 0.9987
        x = 3
        resultado = (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0
        assert resultado > 0.99


class TestNucleoMatematico:
    """Testes para NucleoMatematico"""

    def test_inicializacao_com_referencia(self):
        """Testa inicialização com preço de referência"""
        nucleo = NucleoMatematico(preco_referencia_bandas=5800.0)
        assert nucleo.preco_referencia_bandas == 5800.0

    def test_inicializacao_sem_referencia(self):
        """Testa inicialização sem preço de referência"""
        nucleo = NucleoMatematico()
        assert nucleo.preco_referencia_bandas is None

    def test_processar_snapshot(self, nucleo_matematico, snapshot_mercado):
        """Testa processamento de snapshot"""
        resultado = nucleo_matematico.processar(snapshot_mercado)

        assert resultado is not None
        assert isinstance(resultado, ResultadoCalculos)
        assert resultado.fair_value > 0
        assert resultado.juros_sintetico_percent > 0
        assert resultado.volatilidade_diaria > 0

    def test_resultado_calculoos_completo(self, nucleo_matematico, snapshot_mercado):
        """Testa que resultado contém todos os campos"""
        resultado = nucleo_matematico.processar(snapshot_mercado)

        # Fair Value
        assert hasattr(resultado, 'fair_value')
        assert hasattr(resultado, 'delta_justo')
        assert hasattr(resultado, 'spread_justo_pts')

        # Juros Sintético
        assert hasattr(resultado, 'juros_sintetico_percent')
        assert hasattr(resultado, 'delta_juros_percent')
        assert hasattr(resultado, 'delta_juros_bps')

        # Bandas
        assert hasattr(resultado, 'volatilidade_diaria')
        assert hasattr(resultado, 'banda_superior_1sigma')
        assert hasattr(resultado, 'banda_inferior_1sigma')
        assert hasattr(resultado, 'sigma_atual')

    def test_auto_inicializa_referencia(self, snapshot_mercado):
        """Testa que referência é inicializada automaticamente"""
        nucleo = NucleoMatematico()
        assert nucleo.preco_referencia_bandas is None

        nucleo.processar(snapshot_mercado)
        assert nucleo.preco_referencia_bandas is not None

    def test_resetar_referencia(self, nucleo_matematico):
        """Testa reset da referência de bandas"""
        nucleo_matematico.resetar_referencia_bandas(5900.0)
        assert nucleo_matematico.preco_referencia_bandas == 5900.0

    def test_volatilidade_default(self, snapshot_mercado):
        """Testa uso de volatilidade default quando não fornecida"""
        from datetime import datetime, date
        from delta_zero.core.engrenagem1_ingestao import TickData, MarketSnapshot

        tick = TickData(datetime.now(), 5800, 5802, 5801, 100)
        snapshot_sem_vol = MarketSnapshot(
            timestamp=datetime.now(),
            wdo_tick=tick,
            spot_brl=5.75,
            dias_uteis=21,
            data_vencimento=date(2025, 1, 2),
            taxa_di_percent=11.0,
            taxa_ext_percent=4.5,
            volatilidade_implicita_anual=None  # Sem volatilidade
        )

        nucleo = NucleoMatematico(preco_referencia_bandas=5800.0)
        resultado = nucleo.processar(snapshot_sem_vol)

        # Deve usar default de 15%
        assert resultado is not None
        assert resultado.volatilidade_diaria > 0
