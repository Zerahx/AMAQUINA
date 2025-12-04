"""
ENGRENAGEM 2: NÚCLEO MATEMÁTICO
Sistema de cálculo de Fair Value, Juros Sintético e Bandas de Frequência

Três variáveis "invisíveis" que detectam distorções de mercado:
1. Fair Value (Preço Justo) - Paridade Coberta de Juros
2. Juros Sintético (Taxa Implícita) - Detector de Mentiras do Mercado
3. Bandas de Frequência (Volatilidade Estatística) - Limites Elásticos
"""

from dataclasses import dataclass
from typing import Optional, Tuple, Dict
import logging
import numpy as np
from delta_zero.core.engrenagem1_ingestao import MarketSnapshot

# Logger para esta engrenagem
logger = logging.getLogger("DeltaZero.Engrenagem2")

# Constantes
DIAS_UTEIS_ANO: int = 252
VOLATILIDADE_DEFAULT: float = 15.0  # 15% anual para WDO


@dataclass
class ResultadoCalculos:
    """Resultado consolidado de todos os cálculos do núcleo matemático"""

    # 1. Fair Value
    fair_value: float  # Preço justo do WDO
    delta_justo: float  # Diferença (Preço Tela - Fair Value)
    spread_justo_pts: float  # Spread em pontos

    # 2. Juros Sintético
    juros_sintetico_percent: float  # Taxa implícita (% ao ano)
    delta_juros_percent: float  # Diferença (Sintético - DI)
    delta_juros_bps: float  # Diferença em basis points (bps)

    # 3. Bandas de Frequência
    volatilidade_diaria: float  # Vol diária (% ao dia)
    banda_superior_1sigma: float  # +1σ
    banda_inferior_1sigma: float  # -1σ
    banda_superior_2sigma: float  # +2σ (Exaustão)
    banda_inferior_2sigma: float  # -2σ (Exaustão)
    banda_superior_3sigma: float  # +3σ (Cisne Negro)
    banda_inferior_3sigma: float  # -3σ (Cisne Negro)

    # Análise de posição
    sigma_atual: float  # Quantos sigmas o preço está do centro
    probabilidade_excesso: float  # Probabilidade estatística do preço atual

    # Referências
    preco_referencia: float  # Preço de referência para bandas (abertura/ajuste)
    preco_atual: float  # Preço atual de mercado
    spot_atual: float  # Spot atual


class CalculadoraFairValue:
    """
    Cálculo do Fair Value usando Paridade Coberta de Juros
    (Covered Interest Rate Parity)

    Fórmula:
    Fair_WDO = Spot_BRL × [(1 + r_dom) / (1 + r_ext)]^(DU/252)

    Onde:
    - r_dom = Taxa doméstica (DI1)
    - r_ext = Taxa externa (Fed Funds / Cupom Cambial)
    - DU = Dias úteis até vencimento
    - 252 = Dias úteis no ano (padrão Brasil)
    """

    @staticmethod
    def calcular(snapshot: MarketSnapshot) -> Tuple[float, float, float]:
        """
        Calcula Fair Value e métricas derivadas

        Args:
            snapshot: Snapshot de mercado

        Returns:
            (fair_value, delta_justo, spread_pts)
        """
        try:
            # Validar dados de entrada
            if snapshot.spot_brl <= 0:
                logger.warning(f"Spot BRL inválido: {snapshot.spot_brl}")
                return 0.0, 0.0, 0.0

            if snapshot.dias_uteis <= 0:
                logger.warning(f"Dias úteis inválido: {snapshot.dias_uteis}")
                return 0.0, 0.0, 0.0

            # Converter taxas para decimal
            r_dom = snapshot.taxa_di_decimal
            r_ext = snapshot.taxa_ext_decimal

            # Proteção contra taxa externa que cause divisão por zero
            if 1 + r_ext == 0:
                logger.error("Taxa externa resultaria em divisão por zero")
                return 0.0, 0.0, 0.0

            # Fator temporal
            fator_tempo = snapshot.dias_uteis / DIAS_UTEIS_ANO

            # Fair Value usando paridade coberta
            # Fair = Spot × [(1 + r_dom) / (1 + r_ext)]^(t)
            fator_juros = ((1 + r_dom) / (1 + r_ext)) ** fator_tempo
            fair_value = snapshot.spot_brl * fator_juros

            # Métricas derivadas
            preco_mercado = snapshot.preco_wdo
            delta_justo = preco_mercado - fair_value
            spread_pts = delta_justo

            logger.debug(f"Fair Value: {fair_value:.2f} | Delta: {delta_justo:.2f}")

            return fair_value, delta_justo, spread_pts

        except Exception as e:
            logger.error(f"Erro no cálculo de Fair Value: {e}")
            return 0.0, 0.0, 0.0

    @staticmethod
    def calcular_carry(snapshot: MarketSnapshot) -> float:
        """
        Calcula o carry (custo de carregamento) em pontos

        É a diferença entre futuro e spot puramente pelo diferencial de juros
        """
        try:
            fair_value, _, _ = CalculadoraFairValue.calcular(snapshot)
            carry = fair_value - snapshot.spot_brl
            return carry
        except Exception as e:
            logger.error(f"Erro no cálculo de carry: {e}")
            return 0.0


class CalculadoraJurosSintetico:
    """
    Monitor de Juros Sintético - O "Detector de Mentiras do Mercado"

    Inverte a equação do Fair Value para descobrir qual taxa
    o mercado está REALMENTE precificando agora.

    Se o DI de tela diz 11% mas o sintético está em 12.5%,
    há uma distorção massiva (oportunidade de arbitragem).

    Fórmula:
    Juros_Sintético = [(WDO / Spot) - 1] × (252 / DU) × 100
    """

    @staticmethod
    def calcular(snapshot: MarketSnapshot) -> Tuple[float, float, float]:
        """
        Calcula Juros Sintético e métricas derivadas

        Args:
            snapshot: Snapshot de mercado

        Returns:
            (juros_sintetico_%, delta_juros_%, delta_bps)
        """
        try:
            # Proteção contra divisão por zero
            if snapshot.spot_brl <= 0 or snapshot.dias_uteis <= 0:
                logger.warning(
                    f"Dados inválidos para cálculo de juros: "
                    f"spot={snapshot.spot_brl}, dias={snapshot.dias_uteis}"
                )
                return 0.0, 0.0, 0.0

            # Razão futuro/spot
            razao = snapshot.preco_wdo / snapshot.spot_brl

            # Anualizar (considerando dias úteis)
            fator_anualizacao = DIAS_UTEIS_ANO / snapshot.dias_uteis

            # Taxa sintética (% ao ano)
            juros_sintetico_decimal = (razao - 1) * fator_anualizacao
            juros_sintetico_percent = juros_sintetico_decimal * 100

            # Comparar com DI de mercado
            delta_juros_percent = juros_sintetico_percent - snapshot.taxa_di_percent
            delta_juros_bps = delta_juros_percent * 100  # Basis points

            logger.debug(
                f"Juros Sintético: {juros_sintetico_percent:.2f}% | "
                f"Delta: {delta_juros_bps:.1f} bps"
            )

            return juros_sintetico_percent, delta_juros_percent, delta_juros_bps

        except Exception as e:
            logger.error(f"Erro no cálculo de Juros Sintético: {e}")
            return 0.0, 0.0, 0.0

    @staticmethod
    def detectar_arbitragem(snapshot: MarketSnapshot, threshold_bps: float = 15.0) -> bool:
        """
        Detecta oportunidade de arbitragem de caixa

        Args:
            snapshot: Snapshot de mercado
            threshold_bps: Limiar em basis points para alerta

        Returns:
            True se há oportunidade de arbitragem
        """
        _, _, delta_bps = CalculadoraJurosSintetico.calcular(snapshot)
        return abs(delta_bps) >= threshold_bps


class CalculadoraBandasFrequencia:
    """
    Bandas de Frequência usando Modelo Black-Scholes / Garman-Kohlhagen

    Calcula a amplitude máxima estatística do preço baseado em
    volatilidade implícita das opções ATM.

    Bandas:
    - ±1σ: Zona normal de operação (~68% probabilidade)
    - ±2σ: Zona de exaustão (~95% probabilidade) - SINAIS FORTES
    - ±3σ: Cisne Negro (~99.7% probabilidade) - EVENTOS RAROS

    Fórmula:
    σ_dia = σ_anual / √252
    Banda = Preço_Ref ± (Preço_Ref × σ_dia × N)
    onde N = número de sigmas (1, 2, 3)
    """

    # Constantes de sigma
    SIGMA_RUIDO: float = 1.0
    SIGMA_EXAUSTAO: float = 2.0
    SIGMA_CISNE_NEGRO: float = 3.0

    def __init__(self, preco_referencia: float):
        """
        Args:
            preco_referencia: Preço de referência (abertura ou ajuste anterior)
        """
        if preco_referencia <= 0:
            logger.warning(f"Preço de referência inválido: {preco_referencia}")
            preco_referencia = 1.0  # Valor mínimo para evitar divisão por zero

        self.preco_referencia = preco_referencia

    def calcular(
        self,
        volatilidade_anual: float,
        preco_atual: Optional[float] = None
    ) -> Dict:
        """
        Calcula bandas de frequência

        Args:
            volatilidade_anual: Volatilidade implícita anual (%)
            preco_atual: Preço atual para análise de posição

        Returns:
            Dict com bandas e análise
        """
        try:
            # Validar volatilidade
            if volatilidade_anual <= 0:
                logger.warning(f"Volatilidade inválida: {volatilidade_anual}")
                volatilidade_anual = VOLATILIDADE_DEFAULT

            # Converter volatilidade anual para diária
            vol_decimal = volatilidade_anual / 100.0
            vol_diaria_decimal = vol_decimal / np.sqrt(DIAS_UTEIS_ANO)
            vol_diaria_percent = vol_diaria_decimal * 100.0

            # Calcular desvios em pontos
            desvio_1sigma = self.preco_referencia * vol_diaria_decimal
            desvio_2sigma = desvio_1sigma * self.SIGMA_EXAUSTAO
            desvio_3sigma = desvio_1sigma * self.SIGMA_CISNE_NEGRO

            # Bandas
            bandas = {
                'volatilidade_diaria': vol_diaria_percent,
                'desvio_1sigma_pts': desvio_1sigma,
                'banda_superior_1sigma': self.preco_referencia + desvio_1sigma,
                'banda_inferior_1sigma': self.preco_referencia - desvio_1sigma,
                'banda_superior_2sigma': self.preco_referencia + desvio_2sigma,
                'banda_inferior_2sigma': self.preco_referencia - desvio_2sigma,
                'banda_superior_3sigma': self.preco_referencia + desvio_3sigma,
                'banda_inferior_3sigma': self.preco_referencia - desvio_3sigma,
            }

            # Análise de posição (se preço atual fornecido)
            if preco_atual is not None:
                delta = preco_atual - self.preco_referencia
                sigma_atual = delta / desvio_1sigma if desvio_1sigma > 0 else 0

                # Probabilidade de excesso (aproximação normal)
                prob_excesso = 2 * (1 - self._normal_cdf(abs(sigma_atual)))

                bandas['sigma_atual'] = sigma_atual
                bandas['probabilidade_excesso'] = prob_excesso
                bandas['esta_em_exaustao'] = abs(sigma_atual) >= self.SIGMA_EXAUSTAO
                bandas['esta_em_cisne_negro'] = abs(sigma_atual) >= self.SIGMA_CISNE_NEGRO
            else:
                bandas['sigma_atual'] = 0.0
                bandas['probabilidade_excesso'] = 1.0
                bandas['esta_em_exaustao'] = False
                bandas['esta_em_cisne_negro'] = False

            return bandas

        except Exception as e:
            logger.error(f"Erro no cálculo de bandas: {e}")
            # Retornar valores default
            return {
                'volatilidade_diaria': 0.0,
                'desvio_1sigma_pts': 0.0,
                'banda_superior_1sigma': self.preco_referencia,
                'banda_inferior_1sigma': self.preco_referencia,
                'banda_superior_2sigma': self.preco_referencia,
                'banda_inferior_2sigma': self.preco_referencia,
                'banda_superior_3sigma': self.preco_referencia,
                'banda_inferior_3sigma': self.preco_referencia,
                'sigma_atual': 0.0,
                'probabilidade_excesso': 1.0,
                'esta_em_exaustao': False,
                'esta_em_cisne_negro': False
            }

    @staticmethod
    def _normal_cdf(x: float) -> float:
        """Função de distribuição acumulada normal padrão (aproximação)"""
        try:
            return (1.0 + np.math.erf(x / np.sqrt(2.0))) / 2.0
        except Exception:
            return 0.5


class NucleoMatematico:
    """
    Processador central que executa todos os cálculos em real-time

    Roda em loop contínuo (a cada tick ou intervalo definido)
    Gera as três variáveis "invisíveis" do mercado
    """

    def __init__(self, preco_referencia_bandas: Optional[float] = None):
        """
        Args:
            preco_referencia_bandas: Preço de referência para bandas
                                    (se None, usa primeiro snapshot)
        """
        self.preco_referencia_bandas = preco_referencia_bandas
        logger.debug(f"Núcleo Matemático inicializado. Referência: {preco_referencia_bandas}")

    def processar(self, snapshot: MarketSnapshot) -> Optional[ResultadoCalculos]:
        """
        Processa snapshot e calcula todas as métricas

        Args:
            snapshot: Snapshot de mercado

        Returns:
            ResultadoCalculos ou None se dados insuficientes
        """
        try:
            # Inicializar referência se necessário
            if self.preco_referencia_bandas is None:
                self.preco_referencia_bandas = snapshot.preco_wdo
                logger.info(f"Referência de bandas inicializada: {self.preco_referencia_bandas:.2f}")

            # 1. Fair Value
            fair_value, delta_justo, spread_pts = CalculadoraFairValue.calcular(snapshot)

            # 2. Juros Sintético
            juros_sint, delta_juros_pct, delta_juros_bps = CalculadoraJurosSintetico.calcular(snapshot)

            # 3. Bandas de Frequência
            if snapshot.volatilidade_implicita_anual is None:
                vol_anual = VOLATILIDADE_DEFAULT
                logger.debug(f"Usando volatilidade default: {vol_anual}%")
            else:
                vol_anual = snapshot.volatilidade_implicita_anual

            calc_bandas = CalculadoraBandasFrequencia(self.preco_referencia_bandas)
            bandas = calc_bandas.calcular(vol_anual, snapshot.preco_wdo)

            # Consolidar resultados
            return ResultadoCalculos(
                # Fair Value
                fair_value=fair_value,
                delta_justo=delta_justo,
                spread_justo_pts=spread_pts,
                # Juros Sintético
                juros_sintetico_percent=juros_sint,
                delta_juros_percent=delta_juros_pct,
                delta_juros_bps=delta_juros_bps,
                # Bandas
                volatilidade_diaria=bandas['volatilidade_diaria'],
                banda_superior_1sigma=bandas['banda_superior_1sigma'],
                banda_inferior_1sigma=bandas['banda_inferior_1sigma'],
                banda_superior_2sigma=bandas['banda_superior_2sigma'],
                banda_inferior_2sigma=bandas['banda_inferior_2sigma'],
                banda_superior_3sigma=bandas['banda_superior_3sigma'],
                banda_inferior_3sigma=bandas['banda_inferior_3sigma'],
                sigma_atual=bandas['sigma_atual'],
                probabilidade_excesso=bandas['probabilidade_excesso'],
                # Referências
                preco_referencia=self.preco_referencia_bandas,
                preco_atual=snapshot.preco_wdo,
                spot_atual=snapshot.spot_brl
            )

        except Exception as e:
            logger.error(f"Erro ao processar snapshot: {e}")
            return None

    def resetar_referencia_bandas(self, novo_preco: float):
        """
        Reseta preço de referência das bandas
        Útil na abertura ou após eventos extremos
        """
        if novo_preco <= 0:
            logger.warning(f"Tentativa de resetar referência com preço inválido: {novo_preco}")
            return

        self.preco_referencia_bandas = novo_preco
        logger.info(f"Referência de bandas resetada para: {novo_preco:.2f}")
