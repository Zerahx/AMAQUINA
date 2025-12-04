"""
Fixtures e configurações compartilhadas para testes
"""

import pytest
from datetime import datetime, date
from delta_zero.core.engrenagem1_ingestao import (
    TickData, MarketSnapshot, GerenciadorDados
)
from delta_zero.core.engrenagem2_calculo import NucleoMatematico, ResultadoCalculos
from delta_zero.core.engrenagem3_validadores import (
    ValidadorVWAP, ValidadorCurvaJuros, PontoCurvaJuros
)
from delta_zero.core.engrenagem4_sinais import MatrizDecisao


@pytest.fixture
def tick_basico():
    """Tick básico para testes"""
    return TickData(
        timestamp=datetime.now(),
        bid=5800.0,
        ask=5801.0,
        last=5800.5,
        volume=100
    )


@pytest.fixture
def snapshot_mercado():
    """Snapshot de mercado para testes"""
    tick = TickData(
        timestamp=datetime.now(),
        bid=5800.0,
        ask=5802.0,
        last=5801.0,
        volume=1000
    )

    return MarketSnapshot(
        timestamp=datetime.now(),
        wdo_tick=tick,
        spot_brl=5.75,
        dias_uteis=21,
        data_vencimento=date(2025, 1, 2),
        taxa_di_percent=11.0,
        taxa_ext_percent=4.5,
        volatilidade_implicita_anual=15.0,
        volume_acumulado=50000
    )


@pytest.fixture
def snapshot_caro():
    """Snapshot com preço acima do fair value (para teste de VENDA)"""
    tick = TickData(
        timestamp=datetime.now(),
        bid=5900.0,
        ask=5902.0,
        last=5901.0,
        volume=1000
    )

    return MarketSnapshot(
        timestamp=datetime.now(),
        wdo_tick=tick,
        spot_brl=5.75,  # Fair value seria ~5835
        dias_uteis=21,
        data_vencimento=date(2025, 1, 2),
        taxa_di_percent=11.0,
        taxa_ext_percent=4.5,
        volatilidade_implicita_anual=15.0,
        volume_acumulado=50000
    )


@pytest.fixture
def snapshot_barato():
    """Snapshot com preço abaixo do fair value (para teste de COMPRA)"""
    tick = TickData(
        timestamp=datetime.now(),
        bid=5700.0,
        ask=5702.0,
        last=5701.0,
        volume=1000
    )

    return MarketSnapshot(
        timestamp=datetime.now(),
        wdo_tick=tick,
        spot_brl=5.75,  # Fair value seria ~5835
        dias_uteis=21,
        data_vencimento=date(2025, 1, 2),
        taxa_di_percent=11.0,
        taxa_ext_percent=4.5,
        volatilidade_implicita_anual=15.0,
        volume_acumulado=50000
    )


@pytest.fixture
def gerenciador_dados():
    """Gerenciador de dados inicializado"""
    return GerenciadorDados(janela_sinc_ms=500)


@pytest.fixture
def nucleo_matematico():
    """Núcleo matemático inicializado"""
    return NucleoMatematico(preco_referencia_bandas=5800.0)


@pytest.fixture
def validador_vwap():
    """Validador VWAP inicializado"""
    return ValidadorVWAP(threshold_afastamento_percent=0.3)


@pytest.fixture
def validador_curva():
    """Validador de curva de juros"""
    return ValidadorCurvaJuros(threshold_achatamento_bps=50.0)


@pytest.fixture
def matriz_decisao():
    """Matriz de decisão inicializada"""
    return MatrizDecisao(
        threshold_spread_justo=10.0,
        threshold_delta_juros_bps=15.0,
        threshold_afastamento_vwap=0.2
    )


@pytest.fixture
def ponto_curva_curto():
    """Ponto curto da curva de juros (1 ano)"""
    return PontoCurvaJuros(
        vencimento="DI1F26",
        dias_corridos=252,
        taxa_percent=11.0
    )


@pytest.fixture
def ponto_curva_longo():
    """Ponto longo da curva de juros (5 anos)"""
    return PontoCurvaJuros(
        vencimento="DI1F30",
        dias_corridos=1260,
        taxa_percent=12.5
    )
