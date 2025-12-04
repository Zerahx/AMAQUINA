# 🔧 PROTOCOLO DELTA-ZERO

**Sistema de Engenharia Reversa de Mercado para Dólar Futuro (WDO)**

Sistema quantitativo avançado que identifica quando a equação fundamental do mercado quebrou (oportunidade de arbitragem) ou quando atingiu seu limite elástico (exaustão de volatilidade).

---

## 📋 Sumário

1. [Visão Geral](#visão-geral)
2. [Arquitetura](#arquitetura)
3. [Instalação](#instalação)
4. [Uso Rápido](#uso-rápido)
5. [Documentação Técnica](#documentação-técnica)
6. [Configuração](#configuração)
7. [Exemplos](#exemplos)

---

## 🎯 Visão Geral

O Protocolo Delta-Zero **não é um sistema de "topos e fundos"**, mas uma **máquina de detecção de distorções estruturais** no pricing do Dólar Futuro.

### Objetivo

Identificar com precisão matemática:
- **Oportunidades de Arbitragem**: Quando Fair Value ≠ Preço de Mercado
- **Exaustão Estatística**: Quando o preço atinge limites probabilísticos (±2σ)
- **Distorções de Juros**: Quando a taxa implícita diverge do DI de mercado
- **Mean Reversion**: Quando o preço se afasta excessivamente da VWAP

### Diferenciais

✅ **Matemática Rigorosa**: Paridade coberta de juros, Black-Scholes, análise estatística
✅ **Múltiplas Confirmações**: Sinais exigem 3/4 condições simultâneas
✅ **Sincronização Temporal**: Elimina ruído de "flickering" de preços
✅ **Análise Macro Integrada**: Curva de juros DI para contexto estrutural
✅ **Detecção de Divergências**: Identifica movimentos especulativos vs fundamentados

---

## 🏗️ Arquitetura

O sistema é construído em **4 Engrenagens** independentes e modulares:

```
┌─────────────────────────────────────────────────────────────────┐
│                    PROTOCOLO DELTA-ZERO                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ ENGRENAGEM 1: Ingestão e Sincronia de Dados              │ │
│  │  • Captura tick-by-tick                                  │ │
│  │  • Sincronizador temporal (elimina flickering)           │ │
│  │  • Cálculo de dias úteis                                 │ │
│  │  • Gestão de snapshots de mercado                        │ │
│  └───────────────────────────────────────────────────────────┘ │
│                            ↓                                    │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ ENGRENAGEM 2: Núcleo Matemático                          │ │
│  │  • Fair Value (Paridade Coberta de Juros)               │ │
│  │  • Juros Sintético (Detector de Arbitragem)             │ │
│  │  • Bandas de Frequência (Black-Scholes)                 │ │
│  └───────────────────────────────────────────────────────────┘ │
│                            ↓                                    │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ ENGRENAGEM 3: Analisador de Contexto                     │ │
│  │  • Validador de Fluxo (VWAP)                            │ │
│  │  • Validador Macro (Curva de Juros DI)                  │ │
│  │  • Detector de divergências                             │ │
│  └───────────────────────────────────────────────────────────┘ │
│                            ↓                                    │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ ENGRENAGEM 4: Matriz de Decisão                          │ │
│  │  • Protocolo de COMPRA (3/4 confirmações)               │ │
│  │  • Protocolo de VENDA (3/4 confirmações)                │ │
│  │  • Protocolo de ESPERA                                   │ │
│  │  • Geração de sinais binários (GO/WAIT)                 │ │
│  └───────────────────────────────────────────────────────────┘ │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Instalação

### Pré-requisitos

- Python 3.9+
- pip

### Instalação

```bash
# Clone o repositório
git clone <seu-repo>
cd AMAQUINA

# Instale dependências
pip install -r requirements.txt

# Verifique instalação
python main.py --modo basico
```

---

## ⚡ Uso Rápido

### Exemplo Básico

```python
from main import ProtocoloDeltaZero
from datetime import datetime

# Criar instância
sistema = ProtocoloDeltaZero()

# Configurar taxas
sistema.gerenciador_dados.atualizar_taxa_di(11.50)
sistema.gerenciador_dados.atualizar_taxa_externa(4.50)
sistema.gerenciador_dados.atualizar_volatilidade_implicita(18.0)

# Processar tick de mercado
sistema.processar_tick_mercado(
    timestamp=datetime.now(),
    wdo_bid=5848.00,
    wdo_ask=5852.00,
    wdo_last=5850.00,
    volume=100
)

# Gerar sinal
sinal = sistema.processar_snapshot_completo(spot_brl=5800.00)

print(f"Sinal: {sinal.tipo.value}")
print(f"Confiança: {sinal.confianca.value}")
print(f"Deve operar: {sinal.deve_operar}")
```

### Executar Exemplos

```bash
# Exemplo básico
python main.py --modo basico

# Exemplo avançado (com curva de juros)
python main.py --modo avancado
```

---

## 📚 Documentação Técnica

### Engrenagem 1: Ingestão de Dados

**Dados Críticos Obrigatórios:**

| Dado | Descrição | Fonte |
|------|-----------|-------|
| WDO Bid/Ask/Last | Cotação Dólar Futuro | B3 |
| Spot BRL | Dólar Comercial | PTAX/Mercado |
| Dias Úteis (DU) | Até vencimento | Calculado |
| Taxa DI (r_dom) | DI1 mesmo vencimento | B3 |
| Taxa Externa (r_ext) | Fed Funds / Cupom | Fed/B3 |
| Vol Implícita | Opções ATM | B3 |

**Sincronizador Temporal:**
- Janela: 500ms (configurável)
- Elimina ruído de flickering
- Média ponderada por tempo

### Engrenagem 2: Núcleo Matemático

#### 2.1 Fair Value (Preço Justo)

```
Fair_WDO = Spot_BRL × [(1 + r_dom) / (1 + r_ext)]^(DU/252)
```

**Onde:**
- `r_dom` = Taxa DI (doméstica)
- `r_ext` = Taxa externa (Fed Funds)
- `DU` = Dias úteis até vencimento
- `252` = Dias úteis/ano (Brasil)

**Output:**
- `Delta_Justo` = Preço_Tela - Fair_Value

#### 2.2 Juros Sintético (Detector de Arbitragem)

```
Juros_Sintético = [(WDO / Spot) - 1] × (252 / DU) × 100
```

**Lógica:**
- Inverte a equação para descobrir taxa implícita
- Se `Sintético - DI > 15 bps` → Oportunidade de arbitragem
- Robôs de arbitragem forçam convergência

#### 2.3 Bandas de Frequência

```
σ_dia = σ_anual / √252
Banda_±Nσ = Preço_Ref ± (Preço_Ref × σ_dia × N)
```

**Níveis:**
- `±1σ`: Zona normal (~68% prob.)
- `±2σ`: **Exaustão** (~95% prob.) → **SINAIS FORTES**
- `±3σ`: Cisne Negro (~99.7% prob.) → **STOP LOSS**

### Engrenagem 3: Validadores de Contexto

#### 3.1 VWAP (Validador de Fluxo)

```
VWAP = Σ(Preço × Volume) / Σ(Volume)
```

**Regra de Ouro:**
- Sistema **PROÍBE** compras muito acima da VWAP
- Foco: Operar **retorno à VWAP** (mean reversion)
- VWAP = "Gravidade" do mercado

#### 3.2 Curva de Juros (Validador Macro)

**Análise:**
- Spread DI Curto vs DI Longo
- Inclinação: Normal / Invertida / Achatada
- Pressão no câmbio:
  - DI Longo cai → Pressão de **VENDA** no Dólar
  - DI Longo sobe → Pressão de **COMPRA** no Dólar

**Divergência:**
- Dólar sobe + DI Longo cai = **Alta Falsa/Especulativa**

### Engrenagem 4: Matriz de Decisão

#### Protocolo de VENDA (SHORT)

**Condições (mín. 3/4):**
1. ✓ Preço > Fair Value (mercado caro)
2. ✓ Preço tocou +2σ (exaustão estatística)
3. ✓ Sintético > DI (distorção de juros)
4. ✓ Preço acima VWAP + esticado

**Alvos:**
- Take Profit: VWAP ou Fair Value
- Stop Loss: Banda +3σ

#### Protocolo de COMPRA (LONG)

**Condições (mín. 3/4):**
1. ✓ Preço < Fair Value (mercado barato)
2. ✓ Preço tocou -2σ (exaustão estatística)
3. ✓ Sintético < DI (desconto)
4. ✓ Preço abaixo VWAP + esticado

**Alvos:**
- Take Profit: VWAP ou Fair Value
- Stop Loss: Banda -3σ

#### Protocolo de ESPERA (WAIT)

**Bloqueio se:**
1. Preço dentro de ±1σ (ruído normal)
2. Volatilidade implícita < 5% (mercado morto)
3. |Sintético - DI| < 10 bps (mercado eficiente)

---

## ⚙️ Configuração

Edite `delta_zero/config/settings.py`:

```python
# Thresholds de distorção
threshold_spread_justo_pts = 10.0      # Mín. 10 pts para Fair Value
threshold_delta_juros_bps = 15.0       # Mín. 15 bps para arbitragem
threshold_afastamento_vwap = 0.2       # 0.2% afastamento VWAP

# Confirmações mínimas
min_condicoes_compra = 3               # 3/4 condições
min_condicoes_venda = 3                # 3/4 condições

# Volatilidade
volatilidade_default_anual = 15.0      # 15% se sem dados

# Sincronização
janela_sincronizacao_ms = 500          # 500ms
```

---

## 📊 Painel de Controle

O sistema exibe um dashboard completo com:

```
┌─ INDICADORES PRINCIPAIS
│ Spread Justo (pts)      |    +12.50 | AÇÃO!
│ Sintético - DI (bps)    |    +18.00 | AÇÃO!
│ Posição Sigma (σ)       |     +2.15 | EXAUSTÃO!
│ Distância VWAP (pts)    |    +25.00 | Esticado
│ Pressão Curva DI        |     VENDA |

┌─ SINAL DE TRADING
│ >>> VENDA <<<
│ Confiança: MUITO_ALTO (4/4 condições)
│ Níveis:
│   Entrada:   5,875.00
│   Alvo:      5,850.00
│   Stop:      5,900.00
```

---

## 🧪 Exemplos

### Exemplo 1: Detecção de Arbitragem

```python
# Fair Value = 5850
# Preço Tela = 5875
# Delta Justo = +25 pts (> 10 threshold)

# Juros DI = 11.00%
# Juros Sintético = 11.35%
# Delta = +35 bps (> 15 threshold)

# → SINAL: VENDA (arbitragem confirmada)
```

### Exemplo 2: Exaustão Estatística

```python
# Preço referência = 5850
# Vol implícita = 18% a.a.
# Banda +2σ = 5872

# Preço atual = 5878 (rompeu +2σ)
# Prob. estatística < 5%

# → SINAL: VENDA (exaustão confirmada)
```

### Exemplo 3: Modo ESPERA

```python
# Preço dentro de ±1σ
# Delta Juros = 8 bps (< 10 threshold)
# Vol implícita = 4% (< 5% mínimo)

# → SINAL: ESPERA (mercado eficiente/morto)
```

---

## 🔬 Fundamentos Matemáticos

### Paridade Coberta de Juros

Base teórica: **Covered Interest Rate Parity (CIRP)**

No equilíbrio, não deve haver oportunidade de arbitragem sem risco entre:
- Investir em ativo doméstico a `r_dom`
- Investir em ativo externo a `r_ext` + hedge cambial

### Distribuição Normal (Gaussiana)

Probabilidades nas bandas:
- ±1σ: 68.27%
- ±2σ: 95.45% → **5% de cauda (raro)**
- ±3σ: 99.73% → **0.3% de cauda (cisne negro)**

### VWAP como Âncora

VWAP representa o "preço justo" médio do dia ponderado por volume, funcionando como ímã gravitacional para mean reversion.

---

## 🛠️ Desenvolvimento

### Estrutura do Projeto

```
AMAQUINA/
├── delta_zero/
│   ├── core/
│   │   ├── engrenagem1_ingestao.py      # Ingestão de dados
│   │   ├── engrenagem2_calculo.py       # Núcleo matemático
│   │   ├── engrenagem3_validadores.py   # Validadores
│   │   └── engrenagem4_sinais.py        # Matriz de decisão
│   ├── data/
│   │   └── providers.py                  # Data providers
│   ├── utils/
│   │   └── math_utils.py                 # Utilitários
│   ├── dashboard/
│   │   └── painel_controle.py            # Dashboard
│   └── config/
│       └── settings.py                   # Configurações
├── main.py                               # Entry point
├── requirements.txt
└── README.md
```

### Extensões Futuras

- [ ] Integração com APIs de mercado (B3, Bloomberg)
- [ ] Backtesting engine
- [ ] Risk management avançado
- [ ] Machine Learning para otimização de thresholds
- [ ] WebSocket real-time feed
- [ ] Sistema de alertas (Telegram, email)
- [ ] Execução automática de ordens

---

## ⚠️ Avisos Importantes

### Não é Conselho de Investimento

Este sistema é uma **ferramenta educacional e de pesquisa**. Não constitui conselho financeiro ou recomendação de investimento.

### Riscos

- Mercados podem permanecer irracionais por períodos prolongados
- Arbitragens podem não convergir no prazo esperado
- Volatilidade extrema pode invalidar pressupostos estatísticos
- Sempre use stop loss adequado
- Nunca opere com capital que não pode perder

### Responsabilidade

O uso deste sistema é por sua conta e risco. Os desenvolvedores não se responsabilizam por perdas financeiras.

---

## 📝 Licença

[Insira sua licença aqui]

---

## 👤 Autor

Protocolo Delta-Zero

---

## 🙏 Agradecimentos

Baseado em princípios de:
- Covered Interest Rate Parity
- Black-Scholes-Merton Model
- Garman-Kohlhagen Model
- Market Microstructure Theory

---

## 📞 Suporte

Para dúvidas ou sugestões, abra uma issue no repositório.

---

**ATENÇÃO**: Este sistema requer conhecimento avançado de mercados financeiros, matemática aplicada e programação. Use com responsabilidade.
