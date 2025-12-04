"""
CONSTANTES DO SISTEMA - PROTOCOLO DELTA-ZERO
Valores constantes centralizados para evitar números mágicos
"""

from enum import Enum
from typing import Final


class DiasUteis:
    """Constantes relacionadas a dias úteis"""
    ANO: Final[int] = 252  # Dias úteis no ano (padrão Brasil)
    MES: Final[int] = 21   # Média de dias úteis por mês
    SEMANA: Final[int] = 5 # Dias úteis por semana


class Volatilidade:
    """Constantes de volatilidade"""
    DEFAULT_ANUAL: Final[float] = 15.0  # 15% ao ano para WDO
    MINIMA_OPERACIONAL: Final[float] = 5.0  # Mínimo para gerar sinais
    MAXIMA_RAZOAVEL: Final[float] = 50.0  # Máximo antes de considerar anormal


class TaxasJuros:
    """Constantes de taxas de juros default"""
    DI_DEFAULT: Final[float] = 11.0   # Taxa DI default (% ao ano)
    FED_DEFAULT: Final[float] = 4.5   # Fed Funds default (% ao ano)
    CUPOM_CAMBIAL_DEFAULT: Final[float] = 4.5  # Cupom cambial default


class Bandas:
    """Constantes para bandas estatísticas"""
    SIGMA_RUIDO: Final[float] = 1.0      # Limite da zona de ruído
    SIGMA_EXAUSTAO: Final[float] = 2.0   # Limite de exaustão estatística
    SIGMA_CISNE_NEGRO: Final[float] = 3.0  # Limite de evento raro


class Thresholds:
    """Thresholds operacionais do sistema"""

    # Distorções de preço
    SPREAD_JUSTO_PTS: Final[float] = 10.0  # Mínimo em pontos para distorção

    # Distorções de juros
    DELTA_JUROS_ARBITRAGEM_BPS: Final[float] = 15.0  # BPS para arbitragem
    DELTA_JUROS_EFICIENTE_BPS: Final[float] = 10.0   # BPS para mercado eficiente

    # VWAP
    AFASTAMENTO_VWAP_PERCENT: Final[float] = 0.2  # % de afastamento para sinal
    AFASTAMENTO_VWAP_ALERTA_PERCENT: Final[float] = 0.3  # % para alerta

    # Curva de juros
    ACHATAMENTO_CURVA_BPS: Final[float] = 50.0  # BPS para curva achatada
    VARIACAO_DI_BPS: Final[float] = 5.0  # Limiar de variação


class Sincronizacao:
    """Constantes de sincronização temporal"""
    JANELA_MS: Final[int] = 500  # Janela de sincronização em ms
    MAX_BUFFER_TICKS: Final[int] = 100  # Tamanho máximo do buffer
    UPDATE_INTERVAL_MS: Final[int] = 100  # Intervalo de atualização


class Confirmacoes:
    """Constantes para confirmações de sinal"""
    MIN_CONDICOES_COMPRA: Final[int] = 3  # Mínimo de condições para compra
    MIN_CONDICOES_VENDA: Final[int] = 3   # Mínimo de condições para venda
    MIN_CONDICOES_ESPERA: Final[int] = 2  # Mínimo para modo espera
    TOTAL_CONDICOES: Final[int] = 4       # Total de condições avaliadas


class LimitesPreco:
    """Limites de sanidade para preços"""
    WDO_MIN: Final[float] = 4000.0   # R$4,00 por dólar em pontos
    WDO_MAX: Final[float] = 10000.0  # R$10,00 por dólar em pontos
    SPOT_MIN: Final[float] = 3.0     # R$3,00 por dólar
    SPOT_MAX: Final[float] = 15.0    # R$15,00 por dólar


class FeriadosBrasil:
    """Feriados nacionais fixos (mês, dia)"""
    FIXOS: Final[tuple] = (
        (1, 1),    # Ano Novo
        (4, 21),   # Tiradentes
        (5, 1),    # Dia do Trabalho
        (9, 7),    # Independência
        (10, 12),  # Nossa Senhora Aparecida
        (11, 2),   # Finados
        (11, 15),  # Proclamação da República
        (11, 20),  # Consciência Negra
        (12, 25),  # Natal
    )


class Timeouts:
    """Timeouts do sistema em segundos"""
    CONEXAO: Final[int] = 30
    DADOS: Final[int] = 5
    OPERACAO: Final[int] = 60


class Dashboard:
    """Constantes do dashboard"""
    REFRESH_SEGUNDOS: Final[int] = 1
    LARGURA_TERMINAL: Final[int] = 120


class Probabilidades:
    """Probabilidades estatísticas"""
    SIGMA_1: Final[float] = 0.6827  # ~68.27% dentro de ±1σ
    SIGMA_2: Final[float] = 0.9545  # ~95.45% dentro de ±2σ
    SIGMA_3: Final[float] = 0.9973  # ~99.73% dentro de ±3σ
