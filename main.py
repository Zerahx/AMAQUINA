#!/usr/bin/env python3
"""
PROTOCOLO DELTA-ZERO
Sistema de Engenharia Reversa de Mercado para Dólar Futuro (WDO)

Ponto de entrada principal do sistema
"""

import sys
import time
from datetime import datetime, date
from pathlib import Path

# Adicionar diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent))

from delta_zero.core.engrenagem1_ingestao import (
    GerenciadorDados,
    TickData,
    MarketSnapshot
)
from delta_zero.core.engrenagem2_calculo import NucleoMatematico
from delta_zero.core.engrenagem3_validadores import (
    AnalisadorContexto,
    PontoCurvaJuros
)
from delta_zero.core.engrenagem4_sinais import MatrizDecisao
from delta_zero.dashboard.painel_controle import PainelControle
from delta_zero.config.settings import settings


class ProtocoloDeltaZero:
    """
    Classe principal do Protocolo Delta-Zero
    Orquestra todas as 4 engrenagens
    """

    def __init__(self):
        """Inicializa o sistema"""
        print("Inicializando Protocolo Delta-Zero...")

        # Engrenagem 1: Ingestão
        self.gerenciador_dados = GerenciadorDados(
            janela_sinc_ms=settings.ingestao.janela_sincronizacao_ms
        )

        # Engrenagem 2: Núcleo Matemático
        self.nucleo = NucleoMatematico()

        # Engrenagem 3: Validadores
        self.analisador_contexto = AnalisadorContexto(
            threshold_afastamento_vwap=settings.validadores.threshold_afastamento_vwap_percent,
            threshold_achatamento_curva=settings.validadores.threshold_achatamento_curva_bps
        )

        # Engrenagem 4: Matriz de Decisão
        self.matriz_decisao = MatrizDecisao(
            threshold_spread_justo=settings.sinais.threshold_spread_justo_pts,
            threshold_delta_juros_bps=settings.sinais.threshold_delta_juros_bps,
            threshold_afastamento_vwap=settings.sinais.threshold_afastamento_vwap
        )

        print("✓ Sistema inicializado com sucesso!")

    def processar_tick_mercado(
        self,
        timestamp: datetime,
        wdo_bid: float,
        wdo_ask: float,
        wdo_last: float,
        volume: int = 1
    ):
        """
        Processa tick de mercado do WDO

        Args:
            timestamp: Momento do tick
            wdo_bid: Bid do WDO
            wdo_ask: Ask do WDO
            wdo_last: Last do WDO
            volume: Volume negociado
        """
        tick = TickData(
            timestamp=timestamp,
            bid=wdo_bid,
            ask=wdo_ask,
            last=wdo_last,
            volume=volume
        )

        # Processar na Engrenagem 1
        self.gerenciador_dados.processar_tick_wdo(tick)

        # Processar para VWAP
        preco_medio = (wdo_bid + wdo_ask) / 2.0
        self.analisador_contexto.processar_tick(timestamp, preco_medio, volume)

    def processar_snapshot_completo(
        self,
        spot_brl: float,
        atualizar_painel: bool = True
    ):
        """
        Processa snapshot completo e gera sinal

        Args:
            spot_brl: Preço spot do dólar
            atualizar_painel: Se deve exibir painel

        Returns:
            Sinal gerado
        """
        # Obter snapshot de mercado (Engrenagem 1)
        snapshot = self.gerenciador_dados.obter_snapshot_mercado(spot_brl)

        if snapshot is None:
            print("⚠ Dados insuficientes para processar snapshot")
            return None

        # Processar cálculos (Engrenagem 2)
        calculos = self.nucleo.processar(snapshot)

        if calculos is None:
            print("⚠ Erro ao processar cálculos")
            return None

        # Analisar contexto (Engrenagem 3)
        vwap_result = self.analisador_contexto.analisar_vwap(snapshot.preco_wdo)

        # Gerar sinal (Engrenagem 4)
        sinal = self.matriz_decisao.gerar_sinal(calculos, vwap_result)

        # Exibir painel
        if atualizar_painel:
            PainelControle.exibir_painel_completo(
                snapshot=snapshot,
                calculos=calculos,
                vwap_result=vwap_result,
                sinal=sinal,
                limpar=settings.dashboard.limpar_tela_auto
            )

        return sinal

    def resetar_dia(self, preco_abertura: float):
        """
        Reseta sistema para novo dia de trading

        Args:
            preco_abertura: Preço de abertura do dia
        """
        print(f"\nResetando sistema para novo dia (Abertura: {preco_abertura:,.2f})...")

        # Resetar referência das bandas
        self.nucleo.resetar_referencia_bandas(preco_abertura)

        # Resetar VWAP
        self.analisador_contexto.resetar_vwap()

        print("✓ Sistema resetado para novo pregão")


def exemplo_uso_basico():
    """Exemplo básico de uso do sistema"""
    print("=" * 80)
    print("EXEMPLO DE USO - PROTOCOLO DELTA-ZERO")
    print("=" * 80)
    print()

    # Criar instância do sistema
    sistema = ProtocoloDeltaZero()

    # Configurar dados de mercado
    sistema.gerenciador_dados.atualizar_taxa_di(11.50)  # DI em 11.50%
    sistema.gerenciador_dados.atualizar_taxa_externa(4.50)  # Fed Funds 4.50%
    sistema.gerenciador_dados.atualizar_volatilidade_implicita(18.0)  # Vol 18% a.a.

    # Definir vencimento (exemplo: próximo mês)
    from delta_zero.core.engrenagem1_ingestao import CalculadoraDiasUteis
    hoje = date.today()
    vencimento = CalculadoraDiasUteis.calcular_vencimento_wdo(hoje)
    sistema.gerenciador_dados.definir_data_vencimento(vencimento)

    # Simular abertura do mercado
    preco_abertura = 5850.00
    sistema.resetar_dia(preco_abertura)

    # Simular alguns ticks
    print("\nSimulando ticks de mercado...\n")

    agora = datetime.now()
    spot = 5800.00

    # Tick 1: Próximo da abertura
    sistema.processar_tick_mercado(
        timestamp=agora,
        wdo_bid=5848.00,
        wdo_ask=5852.00,
        wdo_last=5850.00,
        volume=100
    )

    # Adicionar spot
    sistema.gerenciador_dados.processar_tick_spot(agora, spot)

    # Processar e exibir
    sistema.processar_snapshot_completo(spot, atualizar_painel=True)

    print("\n✓ Exemplo concluído!")
    print("\nPara uso em produção:")
    print("1. Conecte a API de dados de mercado (B3, Bloomberg, etc)")
    print("2. Configure feed de ticks em tempo real")
    print("3. Ajuste thresholds em config/settings.py conforme sua estratégia")
    print("4. Implemente sistema de risk management e execução")


def exemplo_uso_avancado():
    """Exemplo avançado com análise de curva de juros"""
    sistema = ProtocoloDeltaZero()

    # Configuração
    sistema.gerenciador_dados.atualizar_taxa_di(11.25)
    sistema.gerenciador_dados.atualizar_taxa_externa(4.50)
    sistema.gerenciador_dados.atualizar_volatilidade_implicita(16.5)

    # Simular dados
    agora = datetime.now()
    spot = 5820.00
    preco_wdo = 5875.00

    # Processar tick
    sistema.processar_tick_mercado(
        timestamp=agora,
        wdo_bid=preco_wdo - 2,
        wdo_ask=preco_wdo + 2,
        wdo_last=preco_wdo,
        volume=150
    )
    sistema.gerenciador_dados.processar_tick_spot(agora, spot)

    # Análise de curva de juros
    di_curto = PontoCurvaJuros("DI1F25", 30, 11.25)
    di_longo = PontoCurvaJuros("DI1F30", 1800, 11.80)

    resultado_curva = sistema.analisador_contexto.analisar_curva_juros(di_curto, di_longo)

    print(f"\nAnálise de Curva de Juros:")
    print(f"Spread: {resultado_curva.spread_curto_longo_bps:.0f} bps")
    print(f"Inclinação: {resultado_curva.inclinacao}")
    print(f"Pressão Câmbio: {resultado_curva.pressao_cambio}")

    # Processar snapshot
    sistema.processar_snapshot_completo(spot, atualizar_painel=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Protocolo Delta-Zero")
    parser.add_argument(
        "--modo",
        choices=["basico", "avancado"],
        default="basico",
        help="Modo de exemplo"
    )

    args = parser.parse_args()

    try:
        if args.modo == "basico":
            exemplo_uso_basico()
        else:
            exemplo_uso_avancado()

    except KeyboardInterrupt:
        print("\n\nSistema interrompido pelo usuário.")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Erro: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
