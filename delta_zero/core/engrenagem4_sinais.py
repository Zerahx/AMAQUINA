"""
ENGRENAGEM 4: MATRIZ DE DECISÃO
Gerador de sinais binários que funde todas as engrenagens

Sinais: COMPRA (LONG), VENDA (SHORT), ESPERA (WAIT)
Critério: Múltiplas confirmações (pelo menos 3 de 4 condições)
"""

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
from delta_zero.core.engrenagem2_calculo import ResultadoCalculos
from delta_zero.core.engrenagem3_validadores import ResultadoVWAP, ResultadoCurvaJuros


class TipoSinal(Enum):
    """Tipos de sinal do sistema"""
    COMPRA = "COMPRA"
    VENDA = "VENDA"
    ESPERA = "ESPERA"


class NivelConfianca(Enum):
    """Nível de confiança do sinal"""
    MUITO_ALTO = "MUITO_ALTO"  # 4/4 condições
    ALTO = "ALTO"  # 3/4 condições
    MEDIO = "MEDIO"  # 2/4 condições
    BAIXO = "BAIXO"  # 1/4 condições
    NULO = "NULO"  # 0/4 condições


@dataclass
class CondicaoSinal:
    """Uma condição individual para sinal"""
    nome: str
    ativa: bool
    descricao: str
    valor_atual: float = 0.0
    valor_referencia: float = 0.0


@dataclass
class Sinal:
    """Sinal de trading gerado pelo sistema"""
    tipo: TipoSinal
    confianca: NivelConfianca
    num_condicoes_ativas: int
    total_condicoes: int
    condicoes: List[CondicaoSinal]

    # Níveis de operação
    preco_entrada_sugerido: float
    preco_alvo_tp: float
    preco_stop_loss: float

    # Contexto
    motivo_principal: str
    alertas: List[str]

    @property
    def score(self) -> float:
        """Score de 0 a 1 baseado em condições ativas"""
        if self.total_condicoes == 0:
            return 0.0
        return self.num_condicoes_ativas / self.total_condicoes

    @property
    def deve_operar(self) -> bool:
        """Retorna True se deve executar operação (>= 3 condições)"""
        return self.num_condicoes_ativas >= 3


class ProtocoloVenda:
    """
    PROTOCOLO DE VENDA (SHORT)

    Dispara alerta se PELO MENOS 3 das 4 condições forem verdadeiras:

    1. Distorção de Preço: Tela > Fair Value (mercado "caro")
    2. Exaustão Estatística: Preço tocou banda +2σ
    3. Distorção de Juros: Sintético > DI (arbitragem)
    4. Afastamento VWAP: Preço esticado acima da VWAP

    ALVO: Retorno à VWAP ou VTC
    STOP: Rompimento consolidado +3σ (Cisne Negro)
    """

    def __init__(
        self,
        threshold_spread_justo: float = 10.0,
        threshold_delta_juros_bps: float = 15.0,
        threshold_afastamento_vwap: float = 0.2
    ):
        """
        Args:
            threshold_spread_justo: Mínimo spread (pts) para considerar distorção
            threshold_delta_juros_bps: Mínimo delta juros (bps) para arbitragem
            threshold_afastamento_vwap: % afastamento VWAP para sinal
        """
        self.threshold_spread = threshold_spread_justo
        self.threshold_juros = threshold_delta_juros_bps
        self.threshold_vwap = threshold_afastamento_vwap

    def avaliar(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP
    ) -> List[CondicaoSinal]:
        """
        Avalia condições para VENDA

        Returns:
            Lista de condições avaliadas
        """
        condicoes = []

        # 1. Distorção de Preço (Tela > Fair Value)
        distorcao_preco = calculos.delta_justo > self.threshold_spread
        condicoes.append(CondicaoSinal(
            nome="Distorção de Preço",
            ativa=distorcao_preco,
            descricao="Preço de mercado acima do Fair Value",
            valor_atual=calculos.preco_atual,
            valor_referencia=calculos.fair_value
        ))

        # 2. Exaustão Estatística (+2σ)
        exaustao = calculos.sigma_atual >= 2.0
        condicoes.append(CondicaoSinal(
            nome="Exaustão Estatística",
            ativa=exaustao,
            descricao="Preço atingiu ou superou +2σ",
            valor_atual=calculos.sigma_atual,
            valor_referencia=2.0
        ))

        # 3. Distorção de Juros (Sintético > DI)
        distorcao_juros = calculos.delta_juros_bps > self.threshold_juros
        condicoes.append(CondicaoSinal(
            nome="Distorção de Juros",
            ativa=distorcao_juros,
            descricao="Juros Sintético acima do DI (arbitragem)",
            valor_atual=calculos.juros_sintetico_percent,
            valor_referencia=calculos.juros_sintetico_percent - calculos.delta_juros_percent
        ))

        # 4. Afastamento da VWAP
        afastamento_vwap = (
            vwap_result.preco_acima_vwap and
            abs(vwap_result.distancia_percent) > self.threshold_vwap
        )
        condicoes.append(CondicaoSinal(
            nome="Afastamento VWAP",
            ativa=afastamento_vwap,
            descricao="Preço esticado acima da VWAP",
            valor_atual=vwap_result.distancia_percent,
            valor_referencia=self.threshold_vwap
        ))

        return condicoes

    def calcular_niveis(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP
    ) -> tuple[float, float, float]:
        """
        Calcula níveis de entrada, alvo e stop

        Returns:
            (entrada, alvo, stop)
        """
        # Entrada: Preço atual (ou ligeiramente melhor)
        entrada = calculos.preco_atual

        # Alvo: VWAP ou Fair Value (o que for mais conservador)
        alvo = min(vwap_result.vwap, calculos.fair_value)

        # Stop: Banda +3σ (proteção contra Cisne Negro)
        stop = calculos.banda_superior_3sigma

        return entrada, alvo, stop


class ProtocoloCompra:
    """
    PROTOCOLO DE COMPRA (LONG)

    Dispara alerta se PELO MENOS 3 das 4 condições forem verdadeiras:

    1. Distorção de Preço: Tela < Fair Value (mercado "barato")
    2. Exaustão Estatística: Preço tocou banda -2σ
    3. Distorção de Juros: Sintético < DI (desconto)
    4. Afastamento VWAP: Preço esticado abaixo da VWAP

    ALVO: Retorno à VWAP ou Fair Value
    STOP: Rompimento consolidado -3σ
    """

    def __init__(
        self,
        threshold_spread_justo: float = 10.0,
        threshold_delta_juros_bps: float = 15.0,
        threshold_afastamento_vwap: float = 0.2
    ):
        """
        Args:
            threshold_spread_justo: Mínimo spread (pts) para considerar distorção
            threshold_delta_juros_bps: Mínimo delta juros (bps) para sinal
            threshold_afastamento_vwap: % afastamento VWAP para sinal
        """
        self.threshold_spread = threshold_spread_justo
        self.threshold_juros = threshold_delta_juros_bps
        self.threshold_vwap = threshold_afastamento_vwap

    def avaliar(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP
    ) -> List[CondicaoSinal]:
        """
        Avalia condições para COMPRA

        Returns:
            Lista de condições avaliadas
        """
        condicoes = []

        # 1. Distorção de Preço (Tela < Fair Value)
        distorcao_preco = calculos.delta_justo < -self.threshold_spread
        condicoes.append(CondicaoSinal(
            nome="Distorção de Preço",
            ativa=distorcao_preco,
            descricao="Preço de mercado abaixo do Fair Value",
            valor_atual=calculos.preco_atual,
            valor_referencia=calculos.fair_value
        ))

        # 2. Exaustão Estatística (-2σ)
        exaustao = calculos.sigma_atual <= -2.0
        condicoes.append(CondicaoSinal(
            nome="Exaustão Estatística",
            ativa=exaustao,
            descricao="Preço atingiu ou caiu abaixo de -2σ",
            valor_atual=calculos.sigma_atual,
            valor_referencia=-2.0
        ))

        # 3. Distorção de Juros (Sintético < DI)
        distorcao_juros = calculos.delta_juros_bps < -self.threshold_juros
        condicoes.append(CondicaoSinal(
            nome="Distorção de Juros",
            ativa=distorcao_juros,
            descricao="Juros Sintético abaixo do DI (desconto)",
            valor_atual=calculos.juros_sintetico_percent,
            valor_referencia=calculos.juros_sintetico_percent - calculos.delta_juros_percent
        ))

        # 4. Afastamento da VWAP
        afastamento_vwap = (
            not vwap_result.preco_acima_vwap and
            abs(vwap_result.distancia_percent) > self.threshold_vwap
        )
        condicoes.append(CondicaoSinal(
            nome="Afastamento VWAP",
            ativa=afastamento_vwap,
            descricao="Preço esticado abaixo da VWAP",
            valor_atual=vwap_result.distancia_percent,
            valor_referencia=-self.threshold_vwap
        ))

        return condicoes

    def calcular_niveis(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP
    ) -> tuple[float, float, float]:
        """
        Calcula níveis de entrada, alvo e stop

        Returns:
            (entrada, alvo, stop)
        """
        # Entrada: Preço atual
        entrada = calculos.preco_atual

        # Alvo: VWAP ou Fair Value (o que for mais conservador)
        alvo = max(vwap_result.vwap, calculos.fair_value)

        # Stop: Banda -3σ
        stop = calculos.banda_inferior_3sigma

        return entrada, alvo, stop


class ProtocoloEspera:
    """
    PROTOCOLO DE ESPERA (WAIT/NEUTRAL)

    Bloqueia operações se:
    1. Preço dentro da banda ±1σ (ruído normal)
    2. Volatilidade implícita caiu drasticamente (mercado morto)
    3. Não há divergência entre Sintético e DI (mercado eficiente)
    """

    def __init__(
        self,
        threshold_vol_minima: float = 5.0,
        threshold_delta_juros_max_bps: float = 10.0
    ):
        """
        Args:
            threshold_vol_minima: Vol mínima para operar (% anual)
            threshold_delta_juros_max_bps: Delta máximo para considerar eficiente
        """
        self.threshold_vol = threshold_vol_minima
        self.threshold_juros = threshold_delta_juros_max_bps

    def deve_esperar(self, calculos: ResultadoCalculos) -> tuple[bool, List[str]]:
        """
        Avalia se deve entrar em modo ESPERA

        Returns:
            (deve_esperar, motivos)
        """
        motivos = []

        # 1. Preço dentro de ±1σ (zona de ruído)
        if abs(calculos.sigma_atual) < 1.0:
            motivos.append("Preço em zona de ruído (< 1σ)")

        # 2. Volatilidade muito baixa
        vol_anual = calculos.volatilidade_diaria * (252 ** 0.5)
        if vol_anual < self.threshold_vol:
            motivos.append(f"Volatilidade muito baixa ({vol_anual:.1f}%)")

        # 3. Mercado eficiente (sem arbitragem)
        if abs(calculos.delta_juros_bps) < self.threshold_juros:
            motivos.append("Mercado eficiente (sem distorção de juros)")

        return len(motivos) >= 2, motivos


class MatrizDecisao:
    """
    MATRIZ DE DECISÃO PRINCIPAL

    Funde todas as engrenagens em sinais binários:
    - 1 = GO (COMPRA ou VENDA)
    - 0 = WAIT

    Lógica de múltiplas confirmações para robustez
    """

    def __init__(
        self,
        threshold_spread_justo: float = 10.0,
        threshold_delta_juros_bps: float = 15.0,
        threshold_afastamento_vwap: float = 0.2
    ):
        """
        Args:
            threshold_spread_justo: Mínimo spread para distorção de preço
            threshold_delta_juros_bps: Mínimo delta juros para arbitragem
            threshold_afastamento_vwap: % afastamento VWAP para sinal
        """
        self.protocolo_venda = ProtocoloVenda(
            threshold_spread_justo,
            threshold_delta_juros_bps,
            threshold_afastamento_vwap
        )
        self.protocolo_compra = ProtocoloCompra(
            threshold_spread_justo,
            threshold_delta_juros_bps,
            threshold_afastamento_vwap
        )
        self.protocolo_espera = ProtocoloEspera()

    def gerar_sinal(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        curva_result: Optional[ResultadoCurvaJuros] = None
    ) -> Sinal:
        """
        Gera sinal de trading baseado em todas as condições

        Args:
            calculos: Resultados dos cálculos matemáticos
            vwap_result: Resultado da análise VWAP
            curva_result: Resultado análise curva (opcional)

        Returns:
            Sinal de trading
        """
        # Verificar se deve esperar
        deve_esperar, motivos_espera = self.protocolo_espera.deve_esperar(calculos)

        if deve_esperar:
            return self._criar_sinal_espera(calculos, motivos_espera)

        # Avaliar condições de VENDA
        condicoes_venda = self.protocolo_venda.avaliar(calculos, vwap_result)
        num_venda = sum(1 for c in condicoes_venda if c.ativa)

        # Avaliar condições de COMPRA
        condicoes_compra = self.protocolo_compra.avaliar(calculos, vwap_result)
        num_compra = sum(1 for c in condicoes_compra if c.ativa)

        # Decidir sinal (priorizar maior score)
        if num_venda >= num_compra and num_venda >= 2:
            return self._criar_sinal_venda(
                calculos, vwap_result, condicoes_venda, num_venda, curva_result
            )
        elif num_compra > num_venda and num_compra >= 2:
            return self._criar_sinal_compra(
                calculos, vwap_result, condicoes_compra, num_compra, curva_result
            )
        else:
            return self._criar_sinal_espera(
                calculos, ["Condições insuficientes (< 2 confirmações)"]
            )

    def _criar_sinal_venda(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        condicoes: List[CondicaoSinal],
        num_ativas: int,
        curva_result: Optional[ResultadoCurvaJuros]
    ) -> Sinal:
        """Cria sinal de VENDA"""
        entrada, alvo, stop = self.protocolo_venda.calcular_niveis(calculos, vwap_result)

        confianca = self._mapear_confianca(num_ativas, 4)

        alertas = []
        if curva_result and curva_result.divergencia_detectada:
            alertas.append("ALERTA: Divergência com curva de juros detectada")

        motivo = f"Sinal de VENDA ({num_ativas}/4 condições ativas)"

        return Sinal(
            tipo=TipoSinal.VENDA,
            confianca=confianca,
            num_condicoes_ativas=num_ativas,
            total_condicoes=4,
            condicoes=condicoes,
            preco_entrada_sugerido=entrada,
            preco_alvo_tp=alvo,
            preco_stop_loss=stop,
            motivo_principal=motivo,
            alertas=alertas
        )

    def _criar_sinal_compra(
        self,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        condicoes: List[CondicaoSinal],
        num_ativas: int,
        curva_result: Optional[ResultadoCurvaJuros]
    ) -> Sinal:
        """Cria sinal de COMPRA"""
        entrada, alvo, stop = self.protocolo_compra.calcular_niveis(calculos, vwap_result)

        confianca = self._mapear_confianca(num_ativas, 4)

        alertas = []
        if curva_result and curva_result.divergencia_detectada:
            alertas.append("ALERTA: Divergência com curva de juros detectada")

        motivo = f"Sinal de COMPRA ({num_ativas}/4 condições ativas)"

        return Sinal(
            tipo=TipoSinal.COMPRA,
            confianca=confianca,
            num_condicoes_ativas=num_ativas,
            total_condicoes=4,
            condicoes=condicoes,
            preco_entrada_sugerido=entrada,
            preco_alvo_tp=alvo,
            preco_stop_loss=stop,
            motivo_principal=motivo,
            alertas=alertas
        )

    def _criar_sinal_espera(
        self,
        calculos: ResultadoCalculos,
        motivos: List[str]
    ) -> Sinal:
        """Cria sinal de ESPERA"""
        return Sinal(
            tipo=TipoSinal.ESPERA,
            confianca=NivelConfianca.NULO,
            num_condicoes_ativas=0,
            total_condicoes=4,
            condicoes=[],
            preco_entrada_sugerido=calculos.preco_atual,
            preco_alvo_tp=calculos.preco_atual,
            preco_stop_loss=calculos.preco_atual,
            motivo_principal="Aguardar melhores condições",
            alertas=motivos
        )

    @staticmethod
    def _mapear_confianca(num_ativas: int, total: int) -> NivelConfianca:
        """Mapeia número de condições para nível de confiança"""
        if num_ativas >= total:
            return NivelConfianca.MUITO_ALTO
        elif num_ativas >= 3:
            return NivelConfianca.ALTO
        elif num_ativas == 2:
            return NivelConfianca.MEDIO
        elif num_ativas == 1:
            return NivelConfianca.BAIXO
        else:
            return NivelConfianca.NULO
