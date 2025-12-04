"""
Módulo de Utilitários - PROTOCOLO DELTA-ZERO

Inclui:
- Sistema de logging estruturado
- Validadores de dados
- Constantes centralizadas
- Funções auxiliares
- Exceções personalizadas
"""

from delta_zero.utils.logging_config import (
    DeltaZeroLogger,
    get_logger,
    configurar_logging
)

from delta_zero.utils.validators import (
    ValidadorDados,
    ResultadoValidacao,
    TipoErroValidacao,
    ValidadorErro
)

from delta_zero.utils.constants import (
    DiasUteis,
    Volatilidade,
    TaxasJuros,
    Bandas,
    Thresholds,
    Sincronizacao,
    Confirmacoes,
    LimitesPreco,
    FeriadosBrasil,
    Timeouts,
    Dashboard,
    Probabilidades
)

from delta_zero.utils.exceptions import (
    DeltaZeroException,
    IngestaoException,
    DadosInsuficientesException,
    SincronizacaoException,
    TickInvalidoException,
    CalculoException,
    FairValueException,
    JurosSinteticoException,
    BandasException,
    DivisaoPorZeroException,
    ValidacaoException,
    VWAPException,
    CurvaJurosException,
    ContextoInvalidoException,
    SinalException,
    CondicoesInsuficientesException,
    NiveisInvalidosException,
    ConfiguracaoException,
    ParametroInvalidoException,
    ConexaoException,
    TimeoutException,
    DadosIndisponiveisException
)

from delta_zero.utils.helpers import (
    safe_divide,
    clamp,
    format_bps,
    format_percent,
    format_pontos,
    format_preco_brl,
    format_timestamp,
    retry,
    memoize,
    timer,
    primeiro_nao_nulo,
    truncar_string,
    calcular_variacao_percentual,
    normalizar_sigma,
    esta_em_horario_pregao
)

__all__ = [
    # Logging
    'DeltaZeroLogger',
    'get_logger',
    'configurar_logging',
    # Validação
    'ValidadorDados',
    'ResultadoValidacao',
    'TipoErroValidacao',
    'ValidadorErro',
    # Constantes
    'DiasUteis',
    'Volatilidade',
    'TaxasJuros',
    'Bandas',
    'Thresholds',
    'Sincronizacao',
    'Confirmacoes',
    'LimitesPreco',
    'FeriadosBrasil',
    'Timeouts',
    'Dashboard',
    'Probabilidades',
    # Exceções
    'DeltaZeroException',
    'IngestaoException',
    'DadosInsuficientesException',
    'CalculoException',
    'ValidacaoException',
    'SinalException',
    'ConfiguracaoException',
    'ConexaoException',
    # Helpers
    'safe_divide',
    'clamp',
    'format_bps',
    'format_percent',
    'format_pontos',
    'format_preco_brl',
    'retry',
    'memoize',
    'timer',
    'primeiro_nao_nulo',
    'truncar_string',
    'calcular_variacao_percentual',
    'normalizar_sigma',
    'esta_em_horario_pregao',
]
