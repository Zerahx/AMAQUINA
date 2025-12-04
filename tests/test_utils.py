"""
Testes para módulo de utilitários
"""

import pytest
from datetime import datetime, date
from delta_zero.utils.validators import (
    ValidadorDados,
    ResultadoValidacao,
    TipoErroValidacao,
    ValidadorErro
)
from delta_zero.utils.helpers import (
    safe_divide,
    clamp,
    format_bps,
    format_percent,
    format_pontos,
    calcular_variacao_percentual,
    normalizar_sigma,
    truncar_string,
    primeiro_nao_nulo
)
from delta_zero.utils.constants import (
    DiasUteis,
    Volatilidade,
    Bandas,
    Thresholds
)


class TestValidadorDados:
    """Testes para ValidadorDados"""

    def test_validar_preco_valido(self):
        """Testa validação de preço válido"""
        resultado = ValidadorDados.validar_preco(5800.0, "preco_wdo")
        assert resultado.valido is True

    def test_validar_preco_nulo(self):
        """Testa validação de preço nulo"""
        resultado = ValidadorDados.validar_preco(None, "preco_wdo")
        assert resultado.valido is False
        assert resultado.tipo_erro == TipoErroValidacao.VALOR_NULO

    def test_validar_preco_negativo(self):
        """Testa validação de preço negativo"""
        resultado = ValidadorDados.validar_preco(-100.0, "preco_wdo")
        assert resultado.valido is False
        assert resultado.tipo_erro == TipoErroValidacao.VALOR_NEGATIVO

    def test_validar_preco_fora_intervalo(self):
        """Testa validação de preço fora do intervalo"""
        resultado = ValidadorDados.validar_preco(1000.0, "preco_wdo")  # Muito baixo
        assert resultado.valido is False
        assert resultado.tipo_erro == TipoErroValidacao.FORA_DO_INTERVALO

    def test_validar_taxa_juros_valida(self):
        """Testa validação de taxa de juros válida"""
        resultado = ValidadorDados.validar_taxa_juros(11.0)
        assert resultado.valido is True

    def test_validar_taxa_juros_extrema(self):
        """Testa validação de taxa extrema"""
        resultado = ValidadorDados.validar_taxa_juros(100.0)  # 100% ao ano
        assert resultado.valido is False

    def test_validar_volatilidade_valida(self):
        """Testa validação de volatilidade válida"""
        resultado = ValidadorDados.validar_volatilidade(15.0)
        assert resultado.valido is True

    def test_validar_volatilidade_negativa(self):
        """Testa validação de volatilidade negativa"""
        resultado = ValidadorDados.validar_volatilidade(-5.0)
        assert resultado.valido is False

    def test_validar_dias_uteis_valido(self):
        """Testa validação de dias úteis válido"""
        resultado = ValidadorDados.validar_dias_uteis(21)
        assert resultado.valido is True

    def test_validar_dias_uteis_zero(self):
        """Testa validação de dias úteis zero"""
        resultado = ValidadorDados.validar_dias_uteis(0)
        assert resultado.valido is False

    def test_validar_volume_valido(self):
        """Testa validação de volume válido"""
        resultado = ValidadorDados.validar_volume(1000)
        assert resultado.valido is True

    def test_validar_volume_negativo(self):
        """Testa validação de volume negativo"""
        resultado = ValidadorDados.validar_volume(-100)
        assert resultado.valido is False

    def test_validar_tick_valido(self):
        """Testa validação de tick válido"""
        valido, resultados = ValidadorDados.validar_tick(
            bid=5800.0,
            ask=5802.0,
            last=5801.0,
            volume=100
        )
        assert valido is True

    def test_validar_tick_bid_maior_ask(self):
        """Testa validação de tick com bid > ask"""
        valido, resultados = ValidadorDados.validar_tick(
            bid=5810.0,  # Maior que ask!
            ask=5802.0,
            last=5801.0,
            volume=100
        )
        assert valido is False
        erros = [r for r in resultados if not r.valido]
        assert any("bid" in r.campo.lower() for r in erros)

    def test_validar_snapshot_mercado(self):
        """Testa validação de snapshot completo"""
        valido, resultados = ValidadorDados.validar_snapshot_mercado(
            preco_wdo=5800.0,
            spot_brl=5.75,
            dias_uteis=21,
            taxa_di=11.0,
            taxa_ext=4.5,
            volatilidade=15.0
        )
        assert valido is True


class TestHelpers:
    """Testes para funções auxiliares"""

    def test_safe_divide_normal(self):
        """Testa divisão normal"""
        assert safe_divide(10, 2) == 5.0

    def test_safe_divide_por_zero(self):
        """Testa divisão por zero"""
        assert safe_divide(10, 0) == 0.0
        assert safe_divide(10, 0, default=-1.0) == -1.0

    def test_clamp(self):
        """Testa limitação de valor"""
        assert clamp(5, 0, 10) == 5
        assert clamp(-5, 0, 10) == 0
        assert clamp(15, 0, 10) == 10

    def test_format_bps(self):
        """Testa formatação em bps"""
        assert format_bps(15.5) == "+15.5 bps"
        assert format_bps(-10.0) == "-10.0 bps"

    def test_format_percent(self):
        """Testa formatação percentual"""
        assert format_percent(12.5) == "+12.50%"
        assert format_percent(-5.25) == "-5.25%"

    def test_format_pontos(self):
        """Testa formatação em pontos"""
        resultado = format_pontos(5850.25)
        assert "5,850.25" in resultado
        assert "pts" in resultado

    def test_calcular_variacao_percentual(self):
        """Testa cálculo de variação percentual"""
        variacao = calcular_variacao_percentual(110, 100)
        assert variacao == pytest.approx(10.0)

        variacao = calcular_variacao_percentual(90, 100)
        assert variacao == pytest.approx(-10.0)

    def test_calcular_variacao_base_zero(self):
        """Testa variação com base zero"""
        variacao = calcular_variacao_percentual(100, 0)
        assert variacao == 0.0

    def test_normalizar_sigma(self):
        """Testa normalização de sigma"""
        assert normalizar_sigma(1.5) == "+1.50σ"
        assert normalizar_sigma(-2.0) == "-2.00σ"

    def test_truncar_string(self):
        """Testa truncamento de string"""
        texto = "Texto muito longo"
        resultado = truncar_string(texto, 10)
        assert len(resultado) <= 10
        assert resultado.endswith("...")

    def test_truncar_string_curta(self):
        """Testa que string curta não é truncada"""
        texto = "Curto"
        resultado = truncar_string(texto, 10)
        assert resultado == texto

    def test_primeiro_nao_nulo(self):
        """Testa obtenção do primeiro não nulo"""
        assert primeiro_nao_nulo(None, None, 5, 10) == 5
        assert primeiro_nao_nulo(1, 2, 3) == 1
        assert primeiro_nao_nulo(None, None) is None


class TestConstants:
    """Testes para constantes"""

    def test_dias_uteis(self):
        """Testa constantes de dias úteis"""
        assert DiasUteis.ANO == 252
        assert DiasUteis.MES == 21

    def test_volatilidade(self):
        """Testa constantes de volatilidade"""
        assert Volatilidade.DEFAULT_ANUAL == 15.0
        assert Volatilidade.MINIMA_OPERACIONAL == 5.0

    def test_bandas(self):
        """Testa constantes de bandas"""
        assert Bandas.SIGMA_RUIDO == 1.0
        assert Bandas.SIGMA_EXAUSTAO == 2.0
        assert Bandas.SIGMA_CISNE_NEGRO == 3.0

    def test_thresholds(self):
        """Testa thresholds operacionais"""
        assert Thresholds.SPREAD_JUSTO_PTS == 10.0
        assert Thresholds.DELTA_JUROS_ARBITRAGEM_BPS == 15.0


class TestValidadorErro:
    """Testes para exceção de validação"""

    def test_criar_erro(self):
        """Testa criação de erro de validação"""
        resultado = ResultadoValidacao(
            valido=False,
            campo="preco",
            valor=-100,
            tipo_erro=TipoErroValidacao.VALOR_NEGATIVO,
            mensagem="Preço não pode ser negativo"
        )

        erro = ValidadorErro(resultado)
        assert "preco" in str(erro)
        assert "negativo" in str(erro).lower()
