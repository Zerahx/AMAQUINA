"""
PAINEL DE CONTROLE DELTA-ZERO
Dashboard em tempo real para monitoramento de todas as métricas
"""

from datetime import datetime
from typing import Optional
from delta_zero.core.engrenagem1_ingestao import MarketSnapshot
from delta_zero.core.engrenagem2_calculo import ResultadoCalculos
from delta_zero.core.engrenagem3_validadores import ResultadoVWAP, ResultadoCurvaJuros
from delta_zero.core.engrenagem4_sinais import Sinal, TipoSinal


class PainelControle:
    """
    Painel de Controle Principal
    Exibe indicadores numéricos conforme especificado no Resumo Operacional
    """

    # Cores ANSI para terminal
    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"

    @staticmethod
    def _formatar_cor(texto: str, cor: str) -> str:
        """Formata texto com cor"""
        return f"{cor}{texto}{PainelControle.RESET}"

    @staticmethod
    def _cor_delta(valor: float) -> str:
        """Retorna cor baseada em delta (+ = verde, - = vermelho)"""
        return PainelControle.GREEN if valor >= 0 else PainelControle.RED

    @staticmethod
    def exibir_header():
        """Exibe cabeçalho do sistema"""
        linha = "=" * 80
        print(PainelControle._formatar_cor(linha, PainelControle.CYAN))
        print(PainelControle._formatar_cor(
            "PROTOCOLO DELTA-ZERO | SISTEMA DE ENGENHARIA REVERSA DE MERCADO".center(80),
            PainelControle.BOLD + PainelControle.CYAN
        ))
        print(PainelControle._formatar_cor(linha, PainelControle.CYAN))
        print()

    @staticmethod
    def exibir_snapshot_mercado(snapshot: MarketSnapshot):
        """
        Exibe snapshot de dados de mercado

        Args:
            snapshot: Dados de mercado
        """
        print(PainelControle._formatar_cor("┌─ DADOS DE MERCADO", PainelControle.BOLD))
        print(f"│ Timestamp:        {snapshot.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"│ WDO (Futuro):     {snapshot.preco_wdo:,.2f}")
        print(f"│ Spot BRL:         {snapshot.spot_brl:,.2f}")
        print(f"│ Dias Úteis:       {snapshot.dias_uteis}")
        print(f"│ Vencimento:       {snapshot.data_vencimento}")
        print(f"│ Taxa DI:          {snapshot.taxa_di_percent:.2f}%")
        print(f"│ Taxa Externa:     {snapshot.taxa_ext_percent:.2f}%")
        if snapshot.volatilidade_implicita_anual:
            print(f"│ Vol Implícita:    {snapshot.volatilidade_implicita_anual:.2f}% a.a.")
        print("└" + "─" * 78)
        print()

    @staticmethod
    def exibir_indicadores_principais(
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        curva_result: Optional[ResultadoCurvaJuros] = None
    ):
        """
        Exibe tabela de indicadores principais
        Conforme especificado no Resumo Operacional
        """
        print(PainelControle._formatar_cor("┌─ INDICADORES PRINCIPAIS", PainelControle.BOLD))
        print("│")

        # Header da tabela
        print("│ " + "─" * 76)
        print(f"│ {'Indicador':<25} | {'Valor Atual':<15} | {'Referência':<15} | {'Status':<10}")
        print("│ " + "─" * 76)

        # 1. Spread Justo (Tela - Fair Value)
        spread_status = "AÇÃO!" if abs(calculos.spread_justo_pts) > 10 else "Normal"
        cor_spread = PainelControle.YELLOW if abs(calculos.spread_justo_pts) > 10 else PainelControle.WHITE
        print(f"│ {'Spread Justo (pts)':<25} | {calculos.spread_justo_pts:>14.2f} | {0.0:>15.2f} | " +
              PainelControle._formatar_cor(f"{spread_status:<10}", cor_spread))

        # 2. Sintético vs DI
        delta_juros = calculos.delta_juros_bps
        sint_status = "AÇÃO!" if abs(delta_juros) > 15 else "Normal"
        cor_sint = PainelControle.YELLOW if abs(delta_juros) > 15 else PainelControle.WHITE
        print(f"│ {'Sintético - DI (bps)':<25} | {delta_juros:>14.2f} | {0.0:>15.2f} | " +
              PainelControle._formatar_cor(f"{sint_status:<10}", cor_sint))

        # 3. Sigma Status
        sigma = calculos.sigma_atual
        if abs(sigma) >= 2.0:
            sigma_status = "EXAUSTÃO!"
            cor_sigma = PainelControle.RED
        elif abs(sigma) >= 1.0:
            sigma_status = "Alerta"
            cor_sigma = PainelControle.YELLOW
        else:
            sigma_status = "Normal"
            cor_sigma = PainelControle.WHITE

        print(f"│ {'Posição Sigma (σ)':<25} | {sigma:>14.2f} | {0.0:>15.2f} | " +
              PainelControle._formatar_cor(f"{sigma_status:<10}", cor_sigma))

        # 4. Distância VWAP
        dist_vwap = vwap_result.distancia_pts
        dist_vwap_pct = vwap_result.distancia_percent
        vwap_status = "Esticado" if vwap_result.afastamento_excessivo else "Normal"
        cor_vwap = PainelControle.YELLOW if vwap_result.afastamento_excessivo else PainelControle.WHITE
        print(f"│ {'Distância VWAP (pts)':<25} | {dist_vwap:>14.2f} | {0.0:>15.2f} | " +
              PainelControle._formatar_cor(f"{vwap_status:<10}", cor_vwap))

        # 5. Status Curva (se disponível)
        if curva_result:
            curva_status = curva_result.pressao_cambio
            cor_curva = {
                "COMPRA": PainelControle.GREEN,
                "VENDA": PainelControle.RED,
                "NEUTRA": PainelControle.WHITE
            }.get(curva_status, PainelControle.WHITE)

            print(f"│ {'Pressão Curva DI':<25} | {curva_result.inclinacao:>14} | {'---':>15} | " +
                  PainelControle._formatar_cor(f"{curva_status:<10}", cor_curva))

        print("│ " + "─" * 76)
        print("└" + "─" * 78)
        print()

    @staticmethod
    def exibir_detalhes_calculos(calculos: ResultadoCalculos):
        """Exibe detalhes dos cálculos matemáticos"""
        print(PainelControle._formatar_cor("┌─ DETALHES DOS CÁLCULOS", PainelControle.BOLD))
        print("│")
        print(f"│ FAIR VALUE:")
        print(f"│   Preço Justo:      {calculos.fair_value:,.2f}")
        print(f"│   Preço Mercado:    {calculos.preco_atual:,.2f}")
        print(f"│   Delta:            " +
              PainelControle._formatar_cor(
                  f"{calculos.delta_justo:+.2f} pts",
                  PainelControle._cor_delta(calculos.delta_justo)
              ))
        print("│")
        print(f"│ JUROS SINTÉTICO:")
        print(f"│   Taxa Sintética:   {calculos.juros_sintetico_percent:.2f}%")
        print(f"│   Taxa DI (ref):    {calculos.juros_sintetico_percent - calculos.delta_juros_percent:.2f}%")
        print(f"│   Delta:            " +
              PainelControle._formatar_cor(
                  f"{calculos.delta_juros_percent:+.2f}% ({calculos.delta_juros_bps:+.0f} bps)",
                  PainelControle._cor_delta(calculos.delta_juros_percent)
              ))
        print("│")
        print(f"│ BANDAS DE FREQUÊNCIA:")
        print(f"│   Volatilidade Dia: {calculos.volatilidade_diaria:.2f}%")
        print(f"│   Referência:       {calculos.preco_referencia:,.2f}")
        print(f"│   +3σ (Cisne):      {calculos.banda_superior_3sigma:,.2f}")
        print(f"│   +2σ (Exaustão):   " +
              PainelControle._formatar_cor(f"{calculos.banda_superior_2sigma:,.2f}", PainelControle.RED))
        print(f"│   +1σ:              {calculos.banda_superior_1sigma:,.2f}")
        print(f"│   Preço Atual:      " +
              PainelControle._formatar_cor(f"{calculos.preco_atual:,.2f}", PainelControle.BOLD))
        print(f"│   -1σ:              {calculos.banda_inferior_1sigma:,.2f}")
        print(f"│   -2σ (Exaustão):   " +
              PainelControle._formatar_cor(f"{calculos.banda_inferior_2sigma:,.2f}", PainelControle.RED))
        print(f"│   -3σ (Cisne):      {calculos.banda_inferior_3sigma:,.2f}")
        print("│")
        print(f"│   Sigma Atual:      " +
              PainelControle._formatar_cor(f"{calculos.sigma_atual:+.2f}σ", PainelControle.BOLD))
        print(f"│   Prob. Excesso:    {calculos.probabilidade_excesso*100:.2f}%")
        print("└" + "─" * 78)
        print()

    @staticmethod
    def exibir_sinal(sinal: Sinal):
        """
        Exibe sinal de trading gerado

        Args:
            sinal: Sinal gerado pela matriz de decisão
        """
        # Cor baseada no tipo de sinal
        cores_sinal = {
            TipoSinal.COMPRA: PainelControle.GREEN,
            TipoSinal.VENDA: PainelControle.RED,
            TipoSinal.ESPERA: PainelControle.YELLOW
        }
        cor = cores_sinal.get(sinal.tipo, PainelControle.WHITE)

        print(PainelControle._formatar_cor("┌─ SINAL DE TRADING", PainelControle.BOLD))
        print("│")

        # Tipo e confiança
        tipo_texto = f">>> {sinal.tipo.value} <<<"
        print("│ " + PainelControle._formatar_cor(tipo_texto.center(76), PainelControle.BOLD + cor))
        print(f"│ Confiança:        {sinal.confianca.value} ({sinal.num_condicoes_ativas}/{sinal.total_condicoes} condições)")
        print(f"│ Score:            {sinal.score*100:.0f}%")
        print("│")

        # Condições
        if sinal.condicoes:
            print("│ CONDIÇÕES ATIVAS:")
            for cond in sinal.condicoes:
                status = "✓" if cond.ativa else "✗"
                cor_cond = PainelControle.GREEN if cond.ativa else PainelControle.WHITE
                print("│   " + PainelControle._formatar_cor(f"[{status}] {cond.nome}", cor_cond))
                if cond.ativa:
                    print(f"│       {cond.descricao}")
            print("│")

        # Níveis operacionais
        if sinal.tipo != TipoSinal.ESPERA:
            print("│ NÍVEIS OPERACIONAIS:")
            print(f"│   Entrada:        {sinal.preco_entrada_sugerido:,.2f}")
            print(f"│   Alvo (TP):      " +
                  PainelControle._formatar_cor(f"{sinal.preco_alvo_tp:,.2f}", PainelControle.GREEN))
            print(f"│   Stop Loss:      " +
                  PainelControle._formatar_cor(f"{sinal.preco_stop_loss:,.2f}", PainelControle.RED))

            # Calcular R:R
            if sinal.tipo == TipoSinal.COMPRA:
                risco = sinal.preco_entrada_sugerido - sinal.preco_stop_loss
                retorno = sinal.preco_alvo_tp - sinal.preco_entrada_sugerido
            else:  # VENDA
                risco = sinal.preco_stop_loss - sinal.preco_entrada_sugerido
                retorno = sinal.preco_entrada_sugerido - sinal.preco_alvo_tp

            if risco > 0:
                rr = retorno / risco
                print(f"│   Risco/Retorno:  1:{rr:.2f}")
            print("│")

        # Motivo e alertas
        print(f"│ MOTIVO: {sinal.motivo_principal}")
        if sinal.alertas:
            print("│")
            print("│ ALERTAS:")
            for alerta in sinal.alertas:
                print(f"│   ⚠ {alerta}")

        print("└" + "─" * 78)
        print()

    @staticmethod
    def exibir_resumo_operacional(
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        sinal: Sinal,
        curva_result: Optional[ResultadoCurvaJuros] = None
    ):
        """
        Exibe resumo operacional completo
        Tabela conforme especificado no documento
        """
        print(PainelControle._formatar_cor("┌─ RESUMO OPERACIONAL", PainelControle.BOLD))
        print("│")
        print("│ " + "─" * 76)
        print(f"│ {'Indicador':<25} | {'Fonte':<15} | {'Função':<20} | {'Leitura':<10}")
        print("│ " + "─" * 76)

        # Spread Justo
        spread = calculos.spread_justo_pts
        spread_leitura = "> 10pts ✓" if abs(spread) > 10 else "Normal"
        cor_s = PainelControle.GREEN if abs(spread) > 10 else PainelControle.WHITE
        print(f"│ {'Spread Justo':<25} | {'Calculado':<15} | {'Ágio/Deságio':<20} | " +
              PainelControle._formatar_cor(f"{spread_leitura:<10}", cor_s))

        # Sintético vs DI
        delta_j = calculos.delta_juros_percent
        delta_leitura = "> 0.15% ✓" if abs(delta_j) > 0.15 else "Normal"
        cor_j = PainelControle.GREEN if abs(delta_j) > 0.15 else PainelControle.WHITE
        print(f"│ {'Sintético vs DI':<25} | {'Calculado':<15} | {'Fluxo HFT':<20} | " +
              PainelControle._formatar_cor(f"{delta_leitura:<10}", cor_j))

        # Sigma Status
        sigma = calculos.sigma_atual
        sigma_leitura = "2σ ✓" if abs(sigma) >= 2.0 else f"{sigma:.1f}σ"
        cor_sig = PainelControle.GREEN if abs(sigma) >= 2.0 else PainelControle.WHITE
        print(f"│ {'Sigma Status':<25} | {'Estatístico':<15} | {'Curva Gaussiana':<20} | " +
              PainelControle._formatar_cor(f"{sigma_leitura:<10}", cor_sig))

        # Distância VWAP
        dist_v = vwap_result.distancia_pts
        vwap_leitura = "Esticado ✓" if vwap_result.afastamento_excessivo else "Normal"
        cor_v = PainelControle.GREEN if vwap_result.afastamento_excessivo else PainelControle.WHITE
        print(f"│ {'Distância VWAP':<25} | {'Calculado':<15} | {'Elástico Preço':<20} | " +
              PainelControle._formatar_cor(f"{vwap_leitura:<10}", cor_v))

        # Status Curva
        if curva_result:
            curva_leitura = curva_result.pressao_cambio
            cor_curva = {
                "VENDA": PainelControle.RED,
                "COMPRA": PainelControle.GREEN,
                "NEUTRA": PainelControle.WHITE
            }.get(curva_leitura, PainelControle.WHITE)
            print(f"│ {'Status Curva':<25} | {'DI Longo':<15} | {'Sentimento Macro':<20} | " +
                  PainelControle._formatar_cor(f"{curva_leitura:<10}", cor_curva))

        print("│ " + "─" * 76)
        print("│")

        # Decisão final
        decisao = f"DECISÃO: {sinal.tipo.value}"
        if sinal.deve_operar:
            decisao += " [OPERAR AGORA]"
            cor_decisao = PainelControle.BOLD + (
                PainelControle.GREEN if sinal.tipo == TipoSinal.COMPRA else PainelControle.RED
            )
        else:
            decisao += " [AGUARDAR]"
            cor_decisao = PainelControle.YELLOW

        print("│ " + PainelControle._formatar_cor(decisao.center(76), cor_decisao))
        print("└" + "─" * 78)
        print()

    @staticmethod
    def limpar_tela():
        """Limpa a tela (útil para modo real-time)"""
        import os
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def exibir_painel_completo(
        snapshot: MarketSnapshot,
        calculos: ResultadoCalculos,
        vwap_result: ResultadoVWAP,
        sinal: Sinal,
        curva_result: Optional[ResultadoCurvaJuros] = None,
        limpar: bool = False
    ):
        """
        Exibe painel completo com todas as informações

        Args:
            snapshot: Dados de mercado
            calculos: Resultados dos cálculos
            vwap_result: Resultado VWAP
            sinal: Sinal gerado
            curva_result: Resultado curva (opcional)
            limpar: Se deve limpar tela antes
        """
        if limpar:
            PainelControle.limpar_tela()

        PainelControle.exibir_header()
        PainelControle.exibir_snapshot_mercado(snapshot)
        PainelControle.exibir_indicadores_principais(calculos, vwap_result, curva_result)
        PainelControle.exibir_detalhes_calculos(calculos)
        PainelControle.exibir_sinal(sinal)
        PainelControle.exibir_resumo_operacional(calculos, vwap_result, sinal, curva_result)

        # Footer
        print(PainelControle._formatar_cor("─" * 80, PainelControle.CYAN))
        print(f"Última atualização: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(PainelControle._formatar_cor("─" * 80, PainelControle.CYAN))
