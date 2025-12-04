"""
VALIDADORES DE DADOS - PROTOCOLO DELTA-ZERO
Funções de validação para garantir integridade dos dados de entrada
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, List, Tuple, Any
from enum import Enum


class TipoErroValidacao(Enum):
    """Tipos de erro de validação"""
    VALOR_NULO = "VALOR_NULO"
    VALOR_NEGATIVO = "VALOR_NEGATIVO"
    VALOR_ZERO = "VALOR_ZERO"
    FORA_DO_INTERVALO = "FORA_DO_INTERVALO"
    TIPO_INVALIDO = "TIPO_INVALIDO"
    DATA_INVALIDA = "DATA_INVALIDA"
    LOGICA_INVALIDA = "LOGICA_INVALIDA"


@dataclass
class ResultadoValidacao:
    """Resultado de uma validação"""
    valido: bool
    campo: str
    valor: Any
    tipo_erro: Optional[TipoErroValidacao] = None
    mensagem: str = ""

    def __bool__(self) -> bool:
        return self.valido


class ValidadorDados:
    """
    Validador central de dados de entrada

    Valida todos os dados antes do processamento para garantir
    integridade e evitar erros em tempo de execução.
    """

    # Limites de sanidade para preços
    PRECO_WDO_MIN = 4000.0   # ~R$4,00 por dólar
    PRECO_WDO_MAX = 10000.0  # ~R$10,00 por dólar

    # Limites para taxas de juros (% ao ano)
    TAXA_JUROS_MIN = -5.0    # Taxa mínima (pode ser negativa)
    TAXA_JUROS_MAX = 50.0    # Taxa máxima razoável

    # Limites para volatilidade (% ao ano)
    VOLATILIDADE_MIN = 0.1   # 0.1% anual
    VOLATILIDADE_MAX = 200.0 # 200% anual (extremo)

    # Limites para dias úteis
    DIAS_UTEIS_MIN = 1
    DIAS_UTEIS_MAX = 252     # Um ano

    @staticmethod
    def validar_preco(
        valor: Optional[float],
        campo: str = "preco",
        minimo: Optional[float] = None,
        maximo: Optional[float] = None
    ) -> ResultadoValidacao:
        """
        Valida um valor de preço

        Args:
            valor: Preço a validar
            campo: Nome do campo para mensagem de erro
            minimo: Valor mínimo aceito
            maximo: Valor máximo aceito

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: valor não pode ser nulo"
            )

        if not isinstance(valor, (int, float)):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado número, recebeu {type(valor).__name__}"
            )

        if valor <= 0:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NEGATIVO,
                mensagem=f"{campo}: preço deve ser positivo (recebeu {valor})"
            )

        min_val = minimo if minimo is not None else ValidadorDados.PRECO_WDO_MIN
        max_val = maximo if maximo is not None else ValidadorDados.PRECO_WDO_MAX

        if valor < min_val or valor > max_val:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.FORA_DO_INTERVALO,
                mensagem=f"{campo}: valor {valor} fora do intervalo [{min_val}, {max_val}]"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_taxa_juros(
        valor: Optional[float],
        campo: str = "taxa_juros"
    ) -> ResultadoValidacao:
        """
        Valida uma taxa de juros (% ao ano)

        Args:
            valor: Taxa a validar
            campo: Nome do campo

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: taxa de juros não pode ser nula"
            )

        if not isinstance(valor, (int, float)):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado número, recebeu {type(valor).__name__}"
            )

        if valor < ValidadorDados.TAXA_JUROS_MIN or valor > ValidadorDados.TAXA_JUROS_MAX:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.FORA_DO_INTERVALO,
                mensagem=f"{campo}: taxa {valor}% fora do intervalo razoável"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_volatilidade(
        valor: Optional[float],
        campo: str = "volatilidade"
    ) -> ResultadoValidacao:
        """
        Valida volatilidade (% ao ano)

        Args:
            valor: Volatilidade a validar
            campo: Nome do campo

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: volatilidade não pode ser nula"
            )

        if not isinstance(valor, (int, float)):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado número, recebeu {type(valor).__name__}"
            )

        if valor <= 0:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NEGATIVO,
                mensagem=f"{campo}: volatilidade deve ser positiva"
            )

        if valor > ValidadorDados.VOLATILIDADE_MAX:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.FORA_DO_INTERVALO,
                mensagem=f"{campo}: volatilidade {valor}% muito alta"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_dias_uteis(
        valor: Optional[int],
        campo: str = "dias_uteis"
    ) -> ResultadoValidacao:
        """
        Valida número de dias úteis

        Args:
            valor: Dias úteis a validar
            campo: Nome do campo

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: dias úteis não pode ser nulo"
            )

        if not isinstance(valor, int):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado inteiro, recebeu {type(valor).__name__}"
            )

        if valor < ValidadorDados.DIAS_UTEIS_MIN:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NEGATIVO,
                mensagem=f"{campo}: dias úteis deve ser >= {ValidadorDados.DIAS_UTEIS_MIN}"
            )

        if valor > ValidadorDados.DIAS_UTEIS_MAX:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.FORA_DO_INTERVALO,
                mensagem=f"{campo}: dias úteis {valor} muito alto (máx: {ValidadorDados.DIAS_UTEIS_MAX})"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_volume(
        valor: Optional[int],
        campo: str = "volume"
    ) -> ResultadoValidacao:
        """
        Valida volume negociado

        Args:
            valor: Volume a validar
            campo: Nome do campo

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: volume não pode ser nulo"
            )

        if not isinstance(valor, int):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado inteiro, recebeu {type(valor).__name__}"
            )

        if valor < 0:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NEGATIVO,
                mensagem=f"{campo}: volume não pode ser negativo"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_data(
        valor: Optional[date],
        campo: str = "data",
        deve_ser_futuro: bool = False
    ) -> ResultadoValidacao:
        """
        Valida uma data

        Args:
            valor: Data a validar
            campo: Nome do campo
            deve_ser_futuro: Se True, data deve ser no futuro

        Returns:
            ResultadoValidacao
        """
        if valor is None:
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.VALOR_NULO,
                mensagem=f"{campo}: data não pode ser nula"
            )

        if not isinstance(valor, date):
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.TIPO_INVALIDO,
                mensagem=f"{campo}: esperado date, recebeu {type(valor).__name__}"
            )

        if deve_ser_futuro and valor <= date.today():
            return ResultadoValidacao(
                valido=False,
                campo=campo,
                valor=valor,
                tipo_erro=TipoErroValidacao.DATA_INVALIDA,
                mensagem=f"{campo}: data {valor} deve ser no futuro"
            )

        return ResultadoValidacao(valido=True, campo=campo, valor=valor)

    @staticmethod
    def validar_tick(
        bid: Optional[float],
        ask: Optional[float],
        last: Optional[float],
        volume: Optional[int] = 0
    ) -> Tuple[bool, List[ResultadoValidacao]]:
        """
        Valida dados de um tick de mercado

        Args:
            bid: Preço de compra
            ask: Preço de venda
            last: Último preço negociado
            volume: Volume negociado

        Returns:
            (valido, lista_de_resultados)
        """
        resultados = []

        # Validar preços individuais
        resultados.append(ValidadorDados.validar_preco(bid, "bid"))
        resultados.append(ValidadorDados.validar_preco(ask, "ask"))
        resultados.append(ValidadorDados.validar_preco(last, "last"))
        resultados.append(ValidadorDados.validar_volume(volume, "volume"))

        # Validação lógica: bid <= ask
        if bid is not None and ask is not None and bid > ask:
            resultados.append(ResultadoValidacao(
                valido=False,
                campo="bid_ask",
                valor=(bid, ask),
                tipo_erro=TipoErroValidacao.LOGICA_INVALIDA,
                mensagem=f"bid ({bid}) não pode ser maior que ask ({ask})"
            ))

        # Validação lógica: last deve estar entre bid e ask (tolerância de 0.5%)
        if all(v is not None for v in [bid, ask, last]):
            tolerancia = ask * 0.005  # 0.5%
            if last < bid - tolerancia or last > ask + tolerancia:
                resultados.append(ResultadoValidacao(
                    valido=False,
                    campo="last",
                    valor=last,
                    tipo_erro=TipoErroValidacao.LOGICA_INVALIDA,
                    mensagem=f"last ({last}) muito distante do spread bid-ask ({bid}-{ask})"
                ))

        valido = all(r.valido for r in resultados)
        return valido, resultados

    @staticmethod
    def validar_snapshot_mercado(
        preco_wdo: Optional[float],
        spot_brl: Optional[float],
        dias_uteis: Optional[int],
        taxa_di: Optional[float],
        taxa_ext: Optional[float],
        volatilidade: Optional[float] = None
    ) -> Tuple[bool, List[ResultadoValidacao]]:
        """
        Valida um snapshot completo de mercado

        Returns:
            (valido, lista_de_resultados)
        """
        resultados = []

        resultados.append(ValidadorDados.validar_preco(preco_wdo, "preco_wdo"))
        resultados.append(ValidadorDados.validar_preco(spot_brl, "spot_brl", minimo=3.0, maximo=15.0))
        resultados.append(ValidadorDados.validar_dias_uteis(dias_uteis, "dias_uteis"))
        resultados.append(ValidadorDados.validar_taxa_juros(taxa_di, "taxa_di"))
        resultados.append(ValidadorDados.validar_taxa_juros(taxa_ext, "taxa_ext"))

        if volatilidade is not None:
            resultados.append(ValidadorDados.validar_volatilidade(volatilidade, "volatilidade"))

        valido = all(r.valido for r in resultados)
        return valido, resultados


class ValidadorErro(Exception):
    """Exceção para erros de validação"""

    def __init__(self, resultado: ResultadoValidacao):
        self.resultado = resultado
        super().__init__(resultado.mensagem)

    def __str__(self):
        return f"Erro de Validação [{self.resultado.campo}]: {self.resultado.mensagem}"
