"""
FUNÇÕES AUXILIARES - PROTOCOLO DELTA-ZERO
Helpers para operações comuns
"""

from datetime import datetime, date, timedelta
from typing import Optional, List, TypeVar, Callable, Any
import functools
import time

T = TypeVar('T')


def safe_divide(
    numerador: float,
    denominador: float,
    default: float = 0.0
) -> float:
    """
    Divisão segura com fallback para evitar ZeroDivisionError

    Args:
        numerador: Valor do numerador
        denominador: Valor do denominador
        default: Valor padrão se divisão for impossível

    Returns:
        Resultado da divisão ou valor default
    """
    if denominador == 0 or denominador is None:
        return default
    return numerador / denominador


def clamp(valor: float, minimo: float, maximo: float) -> float:
    """
    Limita valor a um intervalo

    Args:
        valor: Valor a limitar
        minimo: Valor mínimo
        maximo: Valor máximo

    Returns:
        Valor limitado ao intervalo [minimo, maximo]
    """
    return max(minimo, min(maximo, valor))


def format_bps(valor: float) -> str:
    """
    Formata valor em basis points

    Args:
        valor: Valor em bps

    Returns:
        String formatada (ex: "+15.5 bps")
    """
    sinal = "+" if valor >= 0 else ""
    return f"{sinal}{valor:.1f} bps"


def format_percent(valor: float, casas: int = 2) -> str:
    """
    Formata valor como percentual

    Args:
        valor: Valor em %
        casas: Casas decimais

    Returns:
        String formatada (ex: "+12.50%")
    """
    sinal = "+" if valor >= 0 else ""
    return f"{sinal}{valor:.{casas}f}%"


def format_pontos(valor: float, casas: int = 2) -> str:
    """
    Formata valor em pontos

    Args:
        valor: Valor em pontos
        casas: Casas decimais

    Returns:
        String formatada (ex: "5,850.25 pts")
    """
    return f"{valor:,.{casas}f} pts"


def format_preco_brl(valor: float) -> str:
    """
    Formata valor como preço em BRL

    Args:
        valor: Valor monetário

    Returns:
        String formatada (ex: "R$ 5.850,25")
    """
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_timestamp(dt: datetime, formato: str = "%H:%M:%S.%f") -> str:
    """
    Formata timestamp para display

    Args:
        dt: Datetime a formatar
        formato: Formato de saída

    Returns:
        String formatada
    """
    return dt.strftime(formato)[:-3]  # Remove últimos 3 dígitos dos microssegundos


def retry(
    max_tentativas: int = 3,
    delay_inicial: float = 1.0,
    fator_backoff: float = 2.0,
    excecoes: tuple = (Exception,)
) -> Callable:
    """
    Decorador para retry com backoff exponencial

    Args:
        max_tentativas: Número máximo de tentativas
        delay_inicial: Delay inicial em segundos
        fator_backoff: Multiplicador do delay a cada tentativa
        excecoes: Tuple de exceções para capturar

    Returns:
        Função decorada
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            delay = delay_inicial
            ultima_excecao = None

            for tentativa in range(max_tentativas):
                try:
                    return func(*args, **kwargs)
                except excecoes as e:
                    ultima_excecao = e
                    if tentativa < max_tentativas - 1:
                        time.sleep(delay)
                        delay *= fator_backoff

            raise ultima_excecao

        return wrapper
    return decorator


def memoize(func: Callable[..., T]) -> Callable[..., T]:
    """
    Decorador para cache de resultados (memoization)

    Args:
        func: Função a cachear

    Returns:
        Função com cache
    """
    cache = {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        key = (args, tuple(sorted(kwargs.items())))
        if key not in cache:
            cache[key] = func(*args, **kwargs)
        return cache[key]

    wrapper.cache_clear = cache.clear
    return wrapper


def timer(func: Callable[..., T]) -> Callable[..., T]:
    """
    Decorador para medir tempo de execução

    Args:
        func: Função a medir

    Returns:
        Função com medição de tempo
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> T:
        inicio = time.perf_counter()
        resultado = func(*args, **kwargs)
        fim = time.perf_counter()
        duracao = (fim - inicio) * 1000  # em ms
        print(f"[TIMER] {func.__name__}: {duracao:.2f}ms")
        return resultado

    return wrapper


def primeiro_nao_nulo(*valores: Optional[T]) -> Optional[T]:
    """
    Retorna o primeiro valor não nulo

    Args:
        *valores: Valores a verificar

    Returns:
        Primeiro valor não nulo ou None
    """
    for valor in valores:
        if valor is not None:
            return valor
    return None


def lista_para_dict(lista: List[Any], chave: str) -> dict:
    """
    Converte lista de objetos para dicionário

    Args:
        lista: Lista de objetos
        chave: Nome do atributo a usar como chave

    Returns:
        Dicionário com objetos indexados pela chave
    """
    return {getattr(item, chave): item for item in lista if hasattr(item, chave)}


def truncar_string(texto: str, max_len: int, sufixo: str = "...") -> str:
    """
    Trunca string mantendo sufixo indicativo

    Args:
        texto: Texto a truncar
        max_len: Comprimento máximo
        sufixo: Sufixo a adicionar se truncado

    Returns:
        String truncada
    """
    if len(texto) <= max_len:
        return texto
    return texto[:max_len - len(sufixo)] + sufixo


def calcular_variacao_percentual(valor_atual: float, valor_anterior: float) -> float:
    """
    Calcula variação percentual entre dois valores

    Args:
        valor_atual: Valor atual
        valor_anterior: Valor anterior

    Returns:
        Variação percentual
    """
    if valor_anterior == 0:
        return 0.0
    return ((valor_atual - valor_anterior) / valor_anterior) * 100


def normalizar_sigma(sigma: float) -> str:
    """
    Normaliza valor sigma para display

    Args:
        sigma: Valor em sigmas

    Returns:
        String formatada (ex: "+1.5σ")
    """
    sinal = "+" if sigma >= 0 else ""
    return f"{sinal}{sigma:.2f}σ"


def obter_horario_pregao() -> dict:
    """
    Retorna horários de pregão da B3

    Returns:
        Dict com horários
    """
    return {
        'abertura': datetime.now().replace(hour=9, minute=0, second=0, microsecond=0),
        'fechamento': datetime.now().replace(hour=18, minute=0, second=0, microsecond=0),
        'call_abertura_inicio': datetime.now().replace(hour=9, minute=45, second=0, microsecond=0),
        'call_abertura_fim': datetime.now().replace(hour=10, minute=0, second=0, microsecond=0),
        'call_fechamento_inicio': datetime.now().replace(hour=17, minute=55, second=0, microsecond=0),
        'call_fechamento_fim': datetime.now().replace(hour=18, minute=0, second=0, microsecond=0),
    }


def esta_em_horario_pregao() -> bool:
    """
    Verifica se estamos em horário de pregão

    Returns:
        True se em horário de pregão
    """
    agora = datetime.now()
    horarios = obter_horario_pregao()

    return horarios['abertura'] <= agora <= horarios['fechamento']
