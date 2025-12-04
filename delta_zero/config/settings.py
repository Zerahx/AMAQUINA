"""
CONFIGURAÇÕES DO PROTOCOLO DELTA-ZERO
Parâmetros ajustáveis do sistema
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ConfigIngestao:
    """Configurações da Engrenagem 1 (Ingestão)"""
    # Sincronizador Temporal
    janela_sincronizacao_ms: int = 500  # Janela de sincronização em ms
    max_buffer_ticks: int = 100  # Tamanho máximo do buffer

    # Data providers
    update_interval_ms: int = 100  # Intervalo de atualização


@dataclass
class ConfigCalculos:
    """Configurações da Engrenagem 2 (Cálculos)"""
    # Fair Value
    dias_uteis_ano: int = 252  # Convenção Brasil

    # Volatilidade default
    volatilidade_default_anual: float = 15.0  # 15% para WDO

    # Bandas
    usar_bandas_dinamicas: bool = True


@dataclass
class ConfigValidadores:
    """Configurações da Engrenagem 3 (Validadores)"""
    # VWAP
    threshold_afastamento_vwap_percent: float = 0.3  # 0.3%

    # Curva de Juros
    threshold_achatamento_curva_bps: float = 50.0  # 50 bps
    limiar_variacao_di_bps: float = 5.0  # 5 bps


@dataclass
class ConfigSinais:
    """Configurações da Engrenagem 4 (Sinais)"""
    # Thresholds para distorções
    threshold_spread_justo_pts: float = 10.0  # 10 pontos
    threshold_delta_juros_bps: float = 15.0  # 15 bps
    threshold_afastamento_vwap: float = 0.2  # 0.2%

    # Protocolo Espera
    threshold_volatilidade_minima: float = 5.0  # 5% anual
    threshold_delta_juros_max_bps: float = 10.0  # 10 bps

    # Confirmações mínimas
    min_condicoes_compra: int = 3  # Mínimo 3/4 condições
    min_condicoes_venda: int = 3  # Mínimo 3/4 condições


@dataclass
class ConfigDashboard:
    """Configurações do Dashboard"""
    usar_cores: bool = True
    limpar_tela_auto: bool = False
    intervalo_refresh_segundos: int = 1


@dataclass
class ConfigGeral:
    """Configuração geral do sistema"""
    # Modo de operação
    modo_simulacao: bool = True  # True = simulação, False = real

    # Logging
    nivel_log: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    log_para_arquivo: bool = True
    arquivo_log: str = "delta_zero.log"

    # Dados de mercado padrão
    taxa_di_default: float = 11.0  # 11% a.a.
    taxa_externa_default: float = 4.5  # 4.5% a.a. (Fed Funds)

    # Timeouts
    timeout_conexao_segundos: int = 30
    timeout_dados_segundos: int = 5


class Settings:
    """Classe principal de configurações"""

    def __init__(self):
        self.ingestao = ConfigIngestao()
        self.calculos = ConfigCalculos()
        self.validadores = ConfigValidadores()
        self.sinais = ConfigSinais()
        self.dashboard = ConfigDashboard()
        self.geral = ConfigGeral()

    def to_dict(self) -> dict:
        """Converte configurações para dicionário"""
        return {
            'ingestao': self.ingestao.__dict__,
            'calculos': self.calculos.__dict__,
            'validadores': self.validadores.__dict__,
            'sinais': self.sinais.__dict__,
            'dashboard': self.dashboard.__dict__,
            'geral': self.geral.__dict__,
        }

    def __repr__(self) -> str:
        """Representação string"""
        import json
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


# Instância global de configurações
settings = Settings()
