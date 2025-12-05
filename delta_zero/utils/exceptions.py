"""
EXCEÇÕES PERSONALIZADAS - PROTOCOLO DELTA-ZERO
Hierarquia de exceções para tratamento de erros
"""

from typing import Optional, Any


class DeltaZeroException(Exception):
    """Exceção base para todo o sistema Delta-Zero"""

    def __init__(self, mensagem: str, codigo: Optional[str] = None, detalhes: Optional[dict] = None):
        self.mensagem = mensagem
        self.codigo = codigo or "DZ000"
        self.detalhes = detalhes or {}
        super().__init__(self.mensagem)

    def __str__(self) -> str:
        return f"[{self.codigo}] {self.mensagem}"

    def to_dict(self) -> dict:
        """Converte exceção para dicionário (útil para logging)"""
        return {
            'codigo': self.codigo,
            'mensagem': self.mensagem,
            'detalhes': self.detalhes,
            'tipo': self.__class__.__name__
        }


# =============================================================================
# Exceções de Ingestão de Dados (Engrenagem 1)
# =============================================================================

class IngestaoException(DeltaZeroException):
    """Exceções relacionadas à ingestão de dados"""

    def __init__(self, mensagem: str, detalhes: Optional[dict] = None):
        super().__init__(mensagem, codigo="DZ100", detalhes=detalhes)


class DadosInsuficientesException(IngestaoException):
    """Dados insuficientes para processamento"""

    def __init__(self, campo: str, minimo_requerido: int, atual: int):
        mensagem = f"Dados insuficientes para '{campo}': requer {minimo_requerido}, tem {atual}"
        super().__init__(mensagem, detalhes={
            'campo': campo,
            'minimo_requerido': minimo_requerido,
            'atual': atual
        })
        self.codigo = "DZ101"


class SincronizacaoException(IngestaoException):
    """Erro de sincronização temporal"""

    def __init__(self, mensagem: str, janela_ms: Optional[int] = None):
        super().__init__(mensagem, detalhes={'janela_ms': janela_ms})
        self.codigo = "DZ102"


class TickInvalidoException(IngestaoException):
    """Tick de mercado inválido"""

    def __init__(self, campo: str, valor: Any, motivo: str):
        mensagem = f"Tick inválido: {campo}={valor} - {motivo}"
        super().__init__(mensagem, detalhes={
            'campo': campo,
            'valor': valor,
            'motivo': motivo
        })
        self.codigo = "DZ103"


# =============================================================================
# Exceções de Cálculo (Engrenagem 2)
# =============================================================================

class CalculoException(DeltaZeroException):
    """Exceções relacionadas a cálculos matemáticos"""

    def __init__(self, mensagem: str, detalhes: Optional[dict] = None):
        super().__init__(mensagem, codigo="DZ200", detalhes=detalhes)


class FairValueException(CalculoException):
    """Erro no cálculo de Fair Value"""

    def __init__(self, mensagem: str, spot: Optional[float] = None, taxas: Optional[dict] = None):
        super().__init__(mensagem, detalhes={'spot': spot, 'taxas': taxas})
        self.codigo = "DZ201"


class JurosSinteticoException(CalculoException):
    """Erro no cálculo de Juros Sintético"""

    def __init__(self, mensagem: str, preco_wdo: Optional[float] = None, spot: Optional[float] = None):
        super().__init__(mensagem, detalhes={'preco_wdo': preco_wdo, 'spot': spot})
        self.codigo = "DZ202"


class BandasException(CalculoException):
    """Erro no cálculo de Bandas de Frequência"""

    def __init__(self, mensagem: str, volatilidade: Optional[float] = None):
        super().__init__(mensagem, detalhes={'volatilidade': volatilidade})
        self.codigo = "DZ203"


class DivisaoPorZeroException(CalculoException):
    """Tentativa de divisão por zero em cálculo"""

    def __init__(self, operacao: str, denominador_nome: str):
        mensagem = f"Divisão por zero em '{operacao}': {denominador_nome} é zero"
        super().__init__(mensagem, detalhes={
            'operacao': operacao,
            'denominador': denominador_nome
        })
        self.codigo = "DZ204"


# =============================================================================
# Exceções de Validação (Engrenagem 3)
# =============================================================================

class ValidacaoException(DeltaZeroException):
    """Exceções relacionadas à validação de contexto"""

    def __init__(self, mensagem: str, detalhes: Optional[dict] = None):
        super().__init__(mensagem, codigo="DZ300", detalhes=detalhes)


class VWAPException(ValidacaoException):
    """Erro na validação/cálculo de VWAP"""

    def __init__(self, mensagem: str, vwap: Optional[float] = None, preco: Optional[float] = None):
        super().__init__(mensagem, detalhes={'vwap': vwap, 'preco': preco})
        self.codigo = "DZ301"


class CurvaJurosException(ValidacaoException):
    """Erro na análise de curva de juros"""

    def __init__(self, mensagem: str, spread_bps: Optional[float] = None):
        super().__init__(mensagem, detalhes={'spread_bps': spread_bps})
        self.codigo = "DZ302"


class ContextoInvalidoException(ValidacaoException):
    """Contexto de mercado inválido para operação"""

    def __init__(self, tipo_operacao: str, motivo: str):
        mensagem = f"Contexto inválido para {tipo_operacao}: {motivo}"
        super().__init__(mensagem, detalhes={
            'tipo_operacao': tipo_operacao,
            'motivo': motivo
        })
        self.codigo = "DZ303"


# =============================================================================
# Exceções de Sinais (Engrenagem 4)
# =============================================================================

class SinalException(DeltaZeroException):
    """Exceções relacionadas à geração de sinais"""

    def __init__(self, mensagem: str, detalhes: Optional[dict] = None):
        super().__init__(mensagem, codigo="DZ400", detalhes=detalhes)


class CondicoesInsuficientesException(SinalException):
    """Condições insuficientes para gerar sinal"""

    def __init__(self, tipo_sinal: str, condicoes_ativas: int, minimo_requerido: int):
        mensagem = f"Condições insuficientes para {tipo_sinal}: {condicoes_ativas}/{minimo_requerido}"
        super().__init__(mensagem, detalhes={
            'tipo_sinal': tipo_sinal,
            'condicoes_ativas': condicoes_ativas,
            'minimo_requerido': minimo_requerido
        })
        self.codigo = "DZ401"


class NiveisInvalidosException(SinalException):
    """Níveis de entrada/alvo/stop inválidos"""

    def __init__(self, entrada: float, alvo: float, stop: float, tipo: str):
        mensagem = f"Níveis inválidos para {tipo}: entrada={entrada}, alvo={alvo}, stop={stop}"
        super().__init__(mensagem, detalhes={
            'entrada': entrada,
            'alvo': alvo,
            'stop': stop,
            'tipo': tipo
        })
        self.codigo = "DZ402"


# =============================================================================
# Exceções de Configuração
# =============================================================================

class ConfiguracaoException(DeltaZeroException):
    """Exceções relacionadas à configuração do sistema"""

    def __init__(self, mensagem: str, parametro: Optional[str] = None):
        super().__init__(mensagem, codigo="DZ500", detalhes={'parametro': parametro})


class ParametroInvalidoException(ConfiguracaoException):
    """Parâmetro de configuração inválido"""

    def __init__(self, parametro: str, valor: Any, motivo: str):
        mensagem = f"Parâmetro inválido '{parametro}': {valor} - {motivo}"
        super().__init__(mensagem, parametro=parametro)
        self.detalhes['valor'] = valor
        self.detalhes['motivo'] = motivo
        self.codigo = "DZ501"


# =============================================================================
# Exceções de Conexão/Dados
# =============================================================================

class ConexaoException(DeltaZeroException):
    """Exceções relacionadas a conexões externas"""

    def __init__(self, mensagem: str, fonte: Optional[str] = None):
        super().__init__(mensagem, codigo="DZ600", detalhes={'fonte': fonte})


class TimeoutException(ConexaoException):
    """Timeout na operação"""

    def __init__(self, operacao: str, timeout_segundos: int):
        mensagem = f"Timeout na operação '{operacao}' após {timeout_segundos}s"
        super().__init__(mensagem, fonte=operacao)
        self.detalhes['timeout_segundos'] = timeout_segundos
        self.codigo = "DZ601"


class DadosIndisponiveisException(ConexaoException):
    """Dados não disponíveis da fonte"""

    def __init__(self, fonte: str, tipo_dado: str):
        mensagem = f"Dados '{tipo_dado}' indisponíveis da fonte '{fonte}'"
        super().__init__(mensagem, fonte=fonte)
        self.detalhes['tipo_dado'] = tipo_dado
        self.codigo = "DZ602"
