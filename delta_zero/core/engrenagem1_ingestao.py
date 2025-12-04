"""
ENGRENAGEM 1: INGESTÃO E SINCRONIA DE DADOS
Sistema de captura tick-by-tick com sincronizador temporal
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, List, Tuple
from collections import deque
import numpy as np


@dataclass
class TickData:
    """Snapshot de dados de mercado em um instante"""
    timestamp: datetime
    bid: float
    ask: float
    last: float
    volume: int = 0

    @property
    def mid(self) -> float:
        """Preço médio bid-ask"""
        return (self.bid + self.ask) / 2.0


@dataclass
class MarketSnapshot:
    """
    Snapshot completo do mercado sincronizado
    Dados críticos obrigatórios para o Protocolo Delta-Zero
    """
    timestamp: datetime

    # 1. Ativo Objeto (WDO - Dólar Futuro)
    wdo_tick: TickData

    # 2. Ativo Spot (Dólar Comercial / PTAX)
    spot_brl: float

    # 3. Tempo até vencimento
    dias_uteis: int
    data_vencimento: date

    # 4. Taxa Livre de Risco Doméstica (DI1)
    taxa_di_percent: float  # Em % ao ano

    # 5. Taxa Externa (Fed Funds / Cupom Cambial)
    taxa_ext_percent: float  # Em % ao ano

    # Dados adicionais para análise
    volatilidade_implicita_anual: Optional[float] = None
    volume_acumulado: int = 0

    @property
    def preco_wdo(self) -> float:
        """Preço atual do WDO (usa mid price para maior precisão)"""
        return self.wdo_tick.mid

    @property
    def taxa_di_decimal(self) -> float:
        """Taxa DI em formato decimal (ex: 11.5% -> 0.115)"""
        return self.taxa_di_percent / 100.0

    @property
    def taxa_ext_decimal(self) -> float:
        """Taxa externa em formato decimal"""
        return self.taxa_ext_percent / 100.0


class SincronizadorTemporal:
    """
    O "Pulo do Gato" da Precisão

    Sincroniza dados que chegam em momentos diferentes para evitar
    ruído de "flickering" (piscada de preço).

    Usa média móvel dos últimos X milissegundos para suavizar.
    """

    def __init__(self, janela_ms: int = 500, max_buffer: int = 100):
        """
        Args:
            janela_ms: Janela de tempo em milissegundos para média
            max_buffer: Tamanho máximo do buffer de ticks
        """
        self.janela_ms = janela_ms
        self.max_buffer = max_buffer
        self.buffer_wdo: deque = deque(maxlen=max_buffer)
        self.buffer_spot: deque = deque(maxlen=max_buffer)

    def adicionar_tick_wdo(self, tick: TickData):
        """Adiciona tick do WDO ao buffer"""
        self.buffer_wdo.append(tick)

    def adicionar_tick_spot(self, timestamp: datetime, preco: float):
        """Adiciona tick do Spot ao buffer"""
        self.buffer_spot.append((timestamp, preco))

    def obter_preco_sincronizado_wdo(self) -> Optional[TickData]:
        """
        Retorna tick médio do WDO na janela temporal
        Usa média ponderada por tempo para maior precisão
        """
        if not self.buffer_wdo:
            return None

        agora = datetime.now()
        ticks_validos = [
            tick for tick in self.buffer_wdo
            if (agora - tick.timestamp).total_seconds() * 1000 <= self.janela_ms
        ]

        if not ticks_validos:
            return self.buffer_wdo[-1]  # Retorna mais recente

        # Média dos bids, asks e lasts
        bid_medio = np.mean([t.bid for t in ticks_validos])
        ask_medio = np.mean([t.ask for t in ticks_validos])
        last_medio = np.mean([t.last for t in ticks_validos])
        volume_total = sum([t.volume for t in ticks_validos])

        return TickData(
            timestamp=ticks_validos[-1].timestamp,
            bid=bid_medio,
            ask=ask_medio,
            last=last_medio,
            volume=volume_total
        )

    def obter_preco_sincronizado_spot(self) -> Optional[float]:
        """Retorna preço médio do Spot na janela temporal"""
        if not self.buffer_spot:
            return None

        agora = datetime.now()
        precos_validos = [
            preco for timestamp, preco in self.buffer_spot
            if (agora - timestamp).total_seconds() * 1000 <= self.janela_ms
        ]

        if not precos_validos:
            return self.buffer_spot[-1][1]  # Retorna mais recente

        return np.mean(precos_validos)


class CalculadoraDiasUteis:
    """
    Calcula dias úteis até vencimento do contrato

    Vencimento do WDO: Sempre no 1º dia útil do mês seguinte
    """

    # Feriados brasileiros fixos (adicionar dinâmicos se necessário)
    FERIADOS_FIXOS = [
        (1, 1),   # Ano Novo
        (4, 21),  # Tiradentes
        (5, 1),   # Dia do Trabalho
        (9, 7),   # Independência
        (10, 12), # Nossa Senhora Aparecida
        (11, 2),  # Finados
        (11, 15), # Proclamação da República
        (11, 20), # Consciência Negra
        (12, 25), # Natal
    ]

    @staticmethod
    def eh_dia_util(data: date) -> bool:
        """Verifica se é dia útil (seg-sex, exceto feriados)"""
        # Fim de semana
        if data.weekday() >= 5:
            return False

        # Feriados fixos
        if (data.month, data.day) in CalculadoraDiasUteis.FERIADOS_FIXOS:
            return False

        return True

    @staticmethod
    def calcular_dias_uteis(data_inicial: date, data_final: date) -> int:
        """
        Calcula número de dias úteis entre duas datas (exclusive)

        Args:
            data_inicial: Data de início
            data_final: Data de término (exclusive)

        Returns:
            Número de dias úteis
        """
        dias_uteis = 0
        data_atual = data_inicial

        while data_atual < data_final:
            if CalculadoraDiasUteis.eh_dia_util(data_atual):
                dias_uteis += 1
            data_atual = date.fromordinal(data_atual.toordinal() + 1)

        return dias_uteis

    @staticmethod
    def proximo_dia_util(data: date) -> date:
        """Retorna próximo dia útil após a data informada"""
        proxima = date.fromordinal(data.toordinal() + 1)
        while not CalculadoraDiasUteis.eh_dia_util(proxima):
            proxima = date.fromordinal(proxima.toordinal() + 1)
        return proxima

    @staticmethod
    def primeiro_dia_util_mes(ano: int, mes: int) -> date:
        """Retorna primeiro dia útil do mês"""
        data = date(ano, mes, 1)
        if CalculadoraDiasUteis.eh_dia_util(data):
            return data
        return CalculadoraDiasUteis.proximo_dia_util(data)

    @staticmethod
    def calcular_vencimento_wdo(data_referencia: date) -> date:
        """
        Calcula data de vencimento do WDO
        Regra: 1º dia útil do mês seguinte
        """
        if data_referencia.month == 12:
            ano_venc = data_referencia.year + 1
            mes_venc = 1
        else:
            ano_venc = data_referencia.year
            mes_venc = data_referencia.month + 1

        return CalculadoraDiasUteis.primeiro_dia_util_mes(ano_venc, mes_venc)


class GerenciadorDados:
    """
    Gerenciador principal de ingestão de dados
    Centraliza a sincronização e fornecimento de snapshots de mercado
    """

    def __init__(self, janela_sinc_ms: int = 500):
        """
        Args:
            janela_sinc_ms: Janela de sincronização em milissegundos
        """
        self.sincronizador = SincronizadorTemporal(janela_ms=janela_sinc_ms)
        self.calc_du = CalculadoraDiasUteis()

        # Cache de dados intraday (atualizados via feed)
        self._taxa_di_atual: float = 11.0  # Default
        self._taxa_ext_atual: float = 4.5  # Default Fed Funds
        self._volatilidade_implicita: Optional[float] = None
        self._data_vencimento: Optional[date] = None

    def atualizar_taxa_di(self, taxa_percent: float):
        """Atualiza taxa DI1 atual (% ao ano)"""
        self._taxa_di_atual = taxa_percent

    def atualizar_taxa_externa(self, taxa_percent: float):
        """Atualiza taxa externa (Fed Funds / Cupom) (% ao ano)"""
        self._taxa_ext_atual = taxa_percent

    def atualizar_volatilidade_implicita(self, vol_anual: float):
        """Atualiza volatilidade implícita das opções ATM (% ao ano)"""
        self._volatilidade_implicita = vol_anual

    def definir_data_vencimento(self, data_venc: date):
        """Define data de vencimento do contrato atual"""
        self._data_vencimento = data_venc

    def processar_tick_wdo(self, tick: TickData):
        """Processa novo tick do WDO"""
        self.sincronizador.adicionar_tick_wdo(tick)

    def processar_tick_spot(self, timestamp: datetime, preco: float):
        """Processa novo tick do Spot"""
        self.sincronizador.adicionar_tick_spot(timestamp, preco)

    def obter_snapshot_mercado(self, spot_brl: Optional[float] = None) -> Optional[MarketSnapshot]:
        """
        Obtém snapshot completo e sincronizado do mercado

        Args:
            spot_brl: Preço spot atual (se None, usa sincronizador)

        Returns:
            MarketSnapshot ou None se dados insuficientes
        """
        # Obter dados sincronizados
        tick_wdo = self.sincronizador.obter_preco_sincronizado_wdo()
        if tick_wdo is None:
            return None

        # Spot: usa fornecido ou sincronizado
        if spot_brl is None:
            spot_brl = self.sincronizador.obter_preco_sincronizado_spot()
            if spot_brl is None:
                return None

        # Calcular vencimento e dias úteis
        hoje = date.today()
        if self._data_vencimento is None:
            data_venc = self.calc_du.calcular_vencimento_wdo(hoje)
        else:
            data_venc = self._data_vencimento

        dias_uteis = self.calc_du.calcular_dias_uteis(hoje, data_venc)

        return MarketSnapshot(
            timestamp=datetime.now(),
            wdo_tick=tick_wdo,
            spot_brl=spot_brl,
            dias_uteis=dias_uteis,
            data_vencimento=data_venc,
            taxa_di_percent=self._taxa_di_atual,
            taxa_ext_percent=self._taxa_ext_atual,
            volatilidade_implicita_anual=self._volatilidade_implicita,
            volume_acumulado=tick_wdo.volume
        )
