"""
ENGRENAGEM 3: ANALISADOR DE CONTEXTO
Filtros de qualidade que validam a "saúde" do mercado

Dois validadores críticos antes de autorizar sinais:
1. Validador de Fluxo (VWAP) - Detecta elasticidade do preço
2. Validador Macro (Curva de Juros) - Detecta pressão estrutural
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from datetime import datetime
import numpy as np


@dataclass
class TickVWAP:
    """Tick para cálculo de VWAP"""
    timestamp: datetime
    preco: float
    volume: int


@dataclass
class ResultadoVWAP:
    """Resultado da análise VWAP"""
    vwap: float  # VWAP atual
    distancia_pts: float  # Distância em pontos do preço atual
    distancia_percent: float  # Distância percentual
    preco_acima_vwap: bool  # Preço está acima?
    afastamento_excessivo: bool  # Afastamento é excessivo?
    volume_acumulado: int  # Volume total acumulado
    num_trades: int  # Número de trades processados


@dataclass
class PontoCurvaJuros:
    """Ponto da curva de juros"""
    vencimento: str  # Ex: "DI1F25", "DI1F26"
    dias_corridos: int  # Dias até vencimento
    taxa_percent: float  # Taxa em % ao ano


@dataclass
class ResultadoCurvaJuros:
    """Resultado da análise de curva de juros"""
    spread_curto_longo_bps: float  # Spread em basis points
    inclinacao: str  # "NORMAL", "INVERTIDA", "ACHATADA"
    di_curto_variacao: float  # Variação % do DI curto
    di_longo_variacao: float  # Variação % do DI longo
    pressao_cambio: str  # "COMPRA", "VENDA", "NEUTRA"
    divergencia_detectada: bool  # Há divergência com movimento do dólar?


class ValidadorVWAP:
    """
    Validador de Fluxo - VWAP (Volume Weighted Average Price)

    REGRA DE OURO:
    - Sistema PROÍBE compras muito acima da VWAP (exceto momentum)
    - Foco é operar o RETORNO à VWAP (mean reversion)
    - VWAP é a "gravidade" do mercado no dia

    Cálculo:
    VWAP = Σ(Preço × Volume) / Σ(Volume)
    """

    def __init__(self, threshold_afastamento_percent: float = 0.3):
        """
        Args:
            threshold_afastamento_percent: % de afastamento para alerta (default 0.3%)
        """
        self.threshold_afastamento_percent = threshold_afastamento_percent
        self.ticks: List[TickVWAP] = []
        self._vwap_cache: Optional[float] = None
        self._volume_total: int = 0
        self._pv_acumulado: float = 0.0  # Preço × Volume acumulado

    def adicionar_tick(self, timestamp: datetime, preco: float, volume: int):
        """
        Adiciona tick para cálculo de VWAP

        Args:
            timestamp: Momento do tick
            preco: Preço negociado
            volume: Volume negociado
        """
        tick = TickVWAP(timestamp, preco, volume)
        self.ticks.append(tick)

        # Atualizar acumuladores
        self._pv_acumulado += preco * volume
        self._volume_total += volume

        # Invalidar cache
        self._vwap_cache = None

    def calcular_vwap(self) -> float:
        """
        Calcula VWAP atual

        Returns:
            VWAP ou 0.0 se sem dados
        """
        if self._vwap_cache is not None:
            return self._vwap_cache

        if self._volume_total == 0:
            return 0.0

        self._vwap_cache = self._pv_acumulado / self._volume_total
        return self._vwap_cache

    def analisar(self, preco_atual: float) -> ResultadoVWAP:
        """
        Analisa posição do preço em relação à VWAP

        Args:
            preco_atual: Preço atual de mercado

        Returns:
            ResultadoVWAP com análise completa
        """
        vwap = self.calcular_vwap()

        if vwap == 0.0:
            # Sem dados suficientes
            return ResultadoVWAP(
                vwap=0.0,
                distancia_pts=0.0,
                distancia_percent=0.0,
                preco_acima_vwap=False,
                afastamento_excessivo=False,
                volume_acumulado=0,
                num_trades=0
            )

        # Distâncias
        dist_pts = preco_atual - vwap
        dist_pct = (dist_pts / vwap) * 100.0

        # Análises
        acima = preco_atual > vwap
        afastamento_excessivo = abs(dist_pct) > self.threshold_afastamento_percent

        return ResultadoVWAP(
            vwap=vwap,
            distancia_pts=dist_pts,
            distancia_percent=dist_pct,
            preco_acima_vwap=acima,
            afastamento_excessivo=afastamento_excessivo,
            volume_acumulado=self._volume_total,
            num_trades=len(self.ticks)
        )

    def resetar(self):
        """Reseta VWAP (útil na abertura de novo pregão)"""
        self.ticks.clear()
        self._vwap_cache = None
        self._volume_total = 0
        self._pv_acumulado = 0.0

    def calcular_vtc(self) -> Optional[float]:
        """
        Calcula VTC (Volume Tilt Channel)
        Média ponderada por volume com viés direcional

        Returns:
            VTC ou None se dados insuficientes
        """
        if len(self.ticks) < 10:
            return None

        # Últimos N ticks
        recent_ticks = self.ticks[-50:]

        # Calcular momentum de volume
        volumes = [t.volume for t in recent_ticks]
        precos = [t.preco for t in recent_ticks]

        # VTC usa peso exponencial nos volumes recentes
        weights = np.exp(np.linspace(0, 1, len(volumes)))
        weighted_volumes = np.array(volumes) * weights

        vtc = np.average(precos, weights=weighted_volumes)
        return vtc


class ValidadorCurvaJuros:
    """
    Validador Macro - Análise de Curva de Juros

    Monitora relação entre DI Curto e DI Longo para detectar
    pressão estrutural no câmbio.

    LÓGICA:
    - DI Longo cai + DI Curto estável = Pressão de VENDA no Dólar
    - DI Longo sobe + DI Curto estável = Pressão de COMPRA no Dólar
    - Dólar sobe enquanto DI Longo cai = DIVERGÊNCIA (alta falsa/especulativa)
    """

    def __init__(self, threshold_achatamento_bps: float = 50.0):
        """
        Args:
            threshold_achatamento_bps: Limite para considerar achatamento (bps)
        """
        self.threshold_achatamento_bps = threshold_achatamento_bps

        # Cache de taxas anteriores para detectar variação
        self.di_curto_anterior: Optional[float] = None
        self.di_longo_anterior: Optional[float] = None

    def analisar_curva(
        self,
        di_curto: PontoCurvaJuros,
        di_longo: PontoCurvaJuros
    ) -> ResultadoCurvaJuros:
        """
        Analisa estrutura da curva de juros

        Args:
            di_curto: Ponto curto da curva (ex: DI 1 ano)
            di_longo: Ponto longo da curva (ex: DI 5 anos)

        Returns:
            ResultadoCurvaJuros com análise completa
        """
        # Spread em basis points
        spread_bps = (di_longo.taxa_percent - di_curto.taxa_percent) * 100

        # Classificar inclinação
        if spread_bps > self.threshold_achatamento_bps:
            inclinacao = "NORMAL"
        elif spread_bps < -self.threshold_achatamento_bps:
            inclinacao = "INVERTIDA"
        else:
            inclinacao = "ACHATADA"

        # Calcular variações (se temos histórico)
        var_curto = 0.0
        var_longo = 0.0

        if self.di_curto_anterior is not None:
            var_curto = di_curto.taxa_percent - self.di_curto_anterior

        if self.di_longo_anterior is not None:
            var_longo = di_longo.taxa_percent - self.di_longo_anterior

        # Atualizar cache
        self.di_curto_anterior = di_curto.taxa_percent
        self.di_longo_anterior = di_longo.taxa_percent

        # Interpretar pressão no câmbio
        pressao = self._interpretar_pressao_cambio(var_curto, var_longo, inclinacao)

        return ResultadoCurvaJuros(
            spread_curto_longo_bps=spread_bps,
            inclinacao=inclinacao,
            di_curto_variacao=var_curto,
            di_longo_variacao=var_longo,
            pressao_cambio=pressao,
            divergencia_detectada=False  # Será setado externamente
        )

    @staticmethod
    def _interpretar_pressao_cambio(
        var_curto: float,
        var_longo: float,
        inclinacao: str
    ) -> str:
        """
        Interpreta pressão no câmbio baseado em movimento da curva

        Returns:
            "COMPRA", "VENDA" ou "NEUTRA"
        """
        # Limiares (em pontos percentuais)
        limiar_var = 0.05  # 5 bps

        # DI Longo caindo forte = expectativa de melhora fiscal = venda de dólar
        if var_longo < -limiar_var and abs(var_curto) < limiar_var:
            return "VENDA"

        # DI Longo subindo forte = deterioração fiscal = compra de dólar
        if var_longo > limiar_var and abs(var_curto) < limiar_var:
            return "COMPRA"

        # Curva invertida = stress = compra de dólar
        if inclinacao == "INVERTIDA":
            return "COMPRA"

        return "NEUTRA"

    def detectar_divergencia(
        self,
        resultado_curva: ResultadoCurvaJuros,
        variacao_dolar_percent: float
    ) -> bool:
        """
        Detecta divergência entre movimento do dólar e curva de juros

        Divergência = sinal de movimento especulativo/temporário

        Args:
            resultado_curva: Resultado da análise de curva
            variacao_dolar_percent: Variação % do dólar no período

        Returns:
            True se há divergência suspeita
        """
        limiar_divergencia = 0.1  # 0.1%

        # Caso 1: Dólar sobe mas DI Longo cai (melhora expectativa)
        if (variacao_dolar_percent > limiar_divergencia and
                resultado_curva.di_longo_variacao < -0.05):
            return True

        # Caso 2: Dólar cai mas DI Longo sobe (piora expectativa)
        if (variacao_dolar_percent < -limiar_divergencia and
                resultado_curva.di_longo_variacao > 0.05):
            return True

        # Caso 3: Pressão da curva diz VENDA mas dólar sobe forte
        if (resultado_curva.pressao_cambio == "VENDA" and
                variacao_dolar_percent > limiar_divergencia * 2):
            return True

        # Caso 4: Pressão da curva diz COMPRA mas dólar cai forte
        if (resultado_curva.pressao_cambio == "COMPRA" and
                variacao_dolar_percent < -limiar_divergencia * 2):
            return True

        return False


class AnalisadorContexto:
    """
    Gerenciador central dos validadores de contexto
    Combina VWAP e Curva de Juros para validação integrada
    """

    def __init__(
        self,
        threshold_afastamento_vwap: float = 0.3,
        threshold_achatamento_curva: float = 50.0
    ):
        """
        Args:
            threshold_afastamento_vwap: % afastamento VWAP para alerta
            threshold_achatamento_curva: bps para considerar curva achatada
        """
        self.validador_vwap = ValidadorVWAP(threshold_afastamento_vwap)
        self.validador_curva = ValidadorCurvaJuros(threshold_achatamento_curva)

    def processar_tick(self, timestamp: datetime, preco: float, volume: int):
        """Processa tick para VWAP"""
        self.validador_vwap.adicionar_tick(timestamp, preco, volume)

    def obter_vwap(self) -> float:
        """Retorna VWAP atual"""
        return self.validador_vwap.calcular_vwap()

    def analisar_vwap(self, preco_atual: float) -> ResultadoVWAP:
        """Analisa posição em relação à VWAP"""
        return self.validador_vwap.analisar(preco_atual)

    def analisar_curva_juros(
        self,
        di_curto: PontoCurvaJuros,
        di_longo: PontoCurvaJuros
    ) -> ResultadoCurvaJuros:
        """Analisa curva de juros"""
        return self.validador_curva.analisar_curva(di_curto, di_longo)

    def validar_compra(self, preco_atual: float) -> Tuple[bool, str]:
        """
        Valida se contexto permite COMPRA

        Returns:
            (permitido, motivo)
        """
        resultado_vwap = self.validador_vwap.analisar(preco_atual)

        # PROIBIDO: Comprar muito acima da VWAP
        if resultado_vwap.preco_acima_vwap and resultado_vwap.afastamento_excessivo:
            return False, "Preço muito acima da VWAP (zona de risco)"

        return True, "Contexto permite compra"

    def validar_venda(self, preco_atual: float) -> Tuple[bool, str]:
        """
        Valida se contexto permite VENDA

        Returns:
            (permitido, motivo)
        """
        resultado_vwap = self.validador_vwap.analisar(preco_atual)

        # PROIBIDO: Vender muito abaixo da VWAP
        if not resultado_vwap.preco_acima_vwap and resultado_vwap.afastamento_excessivo:
            return False, "Preço muito abaixo da VWAP (zona de risco)"

        return True, "Contexto permite venda"

    def resetar_vwap(self):
        """Reseta VWAP (novo pregão)"""
        self.validador_vwap.resetar()
