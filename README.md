# Bot de Ofertas — Telegram & WhatsApp 🔥📲

[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/node.js-22%20LTS-green?logo=node.js)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![Docker Swarm](https://img.shields.io/badge/docker%20swarm-compatible-blue?logo=docker)](https://docs.docker.com/engine/swarm/)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-blue?logo=telegram)](https://core.telegram.org/bots/api)
[![WhatsApp](https://img.shields.io/badge/WhatsApp-Canais%20%26%20Grupos-25D366?logo=whatsapp&logoColor=white)](https://www.whatsapp.com/)
[![Playwright](https://img.shields.io/badge/playwright-chromium-green.svg?logo=playwright)](https://playwright.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Um bot autônomo e **100% híbrido** que garimpa promoções reais no **Mercado Livre**, **Shopee**, **Amazon**, **AliExpress** e **Terabyte**, aplica automaticamente os **seus links de afiliado** e publica as ofertas no **Telegram** e/ou no **WhatsApp** (Canais e Grupos).

> 💰 **100% dos seus ganhos**: Não há intermediários nem taxas. Todas as comissões das vendas vão diretamente para as suas próprias contas de afiliado.

<p align="center">
  <img src="docs/images/demonstracao-post-telegram.png" alt="Demonstração de Postagem no Telegram" width="520">
  <br>
  <em>Exemplo real de oferta garimpada e postada automaticamente com foto, desconto e link de afiliado</em>
</p>

> 📢 **Veja o bot em ação!**  
> Confira um canal de demonstração rodando com este projeto: 👉 **[t.me/ofertasdolucio](https://t.me/ofertasdolucio)**

---

## 🌟 O que o Bot Faz (Para Quem Está Começando)

Você pode usar o bot no **Telegram**, no **WhatsApp** ou **nos dois ao mesmo tempo**:

```text
                  ┌─────────────────────────────────────────┐
                  │              BOT DE OFERTAS             │
                  └────────────────────┬────────────────────┘
                                       │
            ┌──────────────────────────┴──────────────────────────┐
            ▼                                                     ▼
┌───────────────────────┐                             ┌───────────────────────┐
│   CENÁRIO 1: NO PC    │                             │  CENÁRIO 2: NA NUVEM  │
│       (Windows)       │                             │  (VPS Linux / Docker) │
├───────────────────────┤                             ├───────────────────────┤
│ • Painel web visual   │                             │ • Ligado 24h x 7 dias │
│ • 2 cliques p/ abrir  │                             │ • Docker Swarm/Compose│
│ • Sem custo de server │                             │ • QR Code no painel   │
│ • Ideal para começar  │                             │ • Traefik com HTTPS   │
└───────────────────────┘                             └───────────────────────┘
```

### Principais Recursos

- **5 Lojas Suportadas**:
  - 💛 **Mercado Livre**: garimpa ofertas reais e gera links curtos oficiais `meli.la/...` via Linkbuilder integrado.
  - 🧡 **Shopee**: busca pela Open API oficial de afiliados com link rastreado.
  - 📦 **Amazon**: busca por departamento/Creators API com a sua tag (`seunome-20`).
  - 🛒 **AliExpress**: busca pela API oficial do AliExpress Portals.
  - 🖥️ **Terabyte**: conversor de links de parceiro (`?p=`) e coleta opcional controlada.
- **Telegram + WhatsApp Juntos (ou Separados)**:
  - No **Telegram**: posta com foto, preço riscado *De / Por*, percentual de desconto e botão `🛒 Pegar oferta`.
  - No **WhatsApp**: conecta via **QR Code** direto no painel web e posta com foto + texto formatado em **Canais** (`whatsapp.com/channel/...`) e/ou **Grupos** (`chat.whatsapp.com/...`).
- **Dois Modos de Uso**:
  1. **Piloto Automático**: a cada X minutos (padrão 45 min), busca as melhores promoções, evita repetir produtos e posta respeitando horário comercial e limites anti-ban do WhatsApp.
  2. **Conversor Manual**: cole qualquer link de produto no privado do bot no Telegram (e escolha **Só Telegram**, **Só WhatsApp** ou **Postar nos dois**) ou cole direto no **Painel Web** em *Publicar um link*.
- **Seletor Visual de Nichos**: escolha categorias prontas no painel (Tecnologia, Celulares, Games, Casa, Moda, Beleza, Pet, etc.) ou deixe tudo marcado para postar de todas as categorias.

---

## ⚠️ Aviso Importante Sobre o WhatsApp

A conexão com o WhatsApp funciona por meio de uma ponte local (biblioteca **Baileys**, semelhante ao WhatsApp Web). Como não é a API oficial paga da Meta, existe risco de restrição ou banimento caso seja usada de forma abusiva.

**Boas práticas para não ter problemas:**
1. Use um **chip secundário** (número separado do seu WhatsApp pessoal).
2. Adicione esse número secundário como **administrador do seu Canal** (ou membro/admin do seu Grupo).
3. Mantenha os limites de segurança no [`config.yaml`](config.yaml) (`max_posts_dia_whatsapp: 30` e `variacao_espacamento_segundos: 60`).

---

## 🛒 Resumo das Contas de Afiliado

Você só precisa preencher as lojas que quiser usar:

| Loja | O que você precisa ter | Onde pegar |
|---|---|---|
| **Mercado Livre** | Etiqueta de afiliado + login único | Painel de Afiliados ML → **Linkbuilder** (`ML_ETIQUETA`) |
| **Shopee** | App ID e App Secret | Portal de Afiliados Shopee → **Abrir API / Open API** |
| **Amazon** | Tag de associado (ex: `seunome-20`) | Amazon Associados Brasil (Creators API é opcional) |
| **AliExpress** | App Key, App Secret e Tracking ID | `portals.aliexpress.com` → Tools → API |
| **Terabyte** | Código de parceiro (`p=`) | Central do Cliente Terabyte → Parceiros → Links |

---

## 🚀 Passo a Passo — Rodando no Seu Computador (Windows)

Se você quer testar ou usar no seu próprio PC sem mexer com servidor, siga estes 4 passos:

### Passo 1: Instalar o `uv` e o `Node.js`
Abra o **PowerShell** (ou Terminal do Windows) e cole estes dois comandos:
```powershell
winget install astral-sh.uv
winget install OpenJS.NodeJS.LTS
```
*(O `Node.js` é usado apenas se você for conectar o WhatsApp. Depois de instalar, feche e abra o PowerShell novamente.)*

### Passo 2: Baixar o projeto
```powershell
git clone https://github.com/rlucio01/bot-ofertas.git
cd bot-ofertas
```
*(Ou baixe o ZIP pelo GitHub e extraia em uma pasta.)*

### Passo 3: Abrir o Painel Visual
Dê **2 cliques no arquivo [`PAINEL.bat`](PAINEL.bat)**.  
Ele instala tudo sozinho na primeira vez e abre o painel no navegador em **`http://127.0.0.1:8481`**.

### Passo 4: Configurar tudo pelo Painel (sem mexer em código)
1. **Conectar WhatsApp** *(opcional)*:
   - Na caixa **📲 Conectar WhatsApp**, aparecerá um **QR Code**.
   - No celular do chip do bot: abra o WhatsApp → **⋮ (ou Configurações)** → **Aparelhos conectados** → **Conectar um aparelho** → aponte para o QR Code.
   - Cole o link do seu **Canal** (`https://whatsapp.com/channel/...`) ou **Grupo** (`https://chat.whatsapp.com/...`) — ou clique em **👥 Listar grupos** para selecionar com 1 clique.
   - Clique em **💾 Salvar e verificar** e depois em **✉️ Enviar post de teste**.
2. **Configurar Telegram** *(opcional — pode usar só WhatsApp, só Telegram ou os dois)*:
   - Preencha o **Token do bot** (criado no `@BotFather`), clique em **💾 Salvar** e depois em **🔎 Detectar IDs do Telegram** para preencher seu ID e o ID do canal com 1 clique.
3. **Preencher as lojas de afiliado**: coloque os códigos de ML, Shopee, Amazon, AliExpress e/ou Terabyte e clique em **💾 Salvar**.
4. **Mercado Livre**: clique em **⬇️ Instalar navegador** e depois em **🔑 Login Mercado Livre** (entre na sua conta do ML no navegador que abrir e feche a janela).
5. **Ligar o bot**: clique no botão **Ligar bot** no topo do painel!

> [!TIP]
> Depois de tudo configurado, você pode fechar o painel e usar o [`run.bat`](run.bat) sempre que quiser rodar o bot direto sem abrir a tela web.

---

## ☁️ Passo a Passo — Rodando 24h na VPS (Docker / Portainer)

Se você usa uma VPS Linux com **Docker** ou **Portainer + Traefik**, o mesmo container já inclui Python, Chromium (Playwright) e Node.js (ponte do WhatsApp).

### 1. Como funciona o QR Code do WhatsApp na VPS?
Como a VPS não tem tela, você abre o **Painel Web** do container no navegador (`https://seu-dominio` com senha do Traefik, ou por túnel SSH `http://localhost:8481`), escaneia o QR Code **uma única vez** e pronto: a sessão fica salva para sempre em `/opt/bot-ofertas/data/whatsapp-auth`.

### 2. Passos rápidos na VPS
1. **No seu PC**, faça o login do Mercado Livre uma vez (se usar ML) e exporte os cookies:
   ```powershell
   uv run python -m ofertas ml-login
   uv run python -m ofertas ml-export
   ```
   Envie `data/ml_state.json` e `config.yaml` para `/opt/bot-ofertas/` na VPS.
2. **Na VPS**, faça o build da imagem Docker atualizada:
   ```bash
   docker build -t bot-ofertas:latest .
   ```
3. **No Portainer (Swarm)**, use o arquivo [`portainer-stack-swarm.yml`](portainer-stack-swarm.yml):
   - Deixe `APP_MODE=painel` (com BasicAuth do Traefik ativado para proteger com senha!) enquanto conecta o WhatsApp e lê o QR Code.
   - Preencha `WHATSAPP_CANAL` nas variáveis de ambiente (ou preencha direto pelo painel web depois que subir).
   - **Nunca** altere `replicas: 1` (o Telegram e o WhatsApp aceitam apenas 1 instância ativa por sessão).

> [!NOTE]
> Veja o guia completo e detalhado para VPS, conexão de WhatsApp de teste, BasicAuth e túnel SSH em: **[DEPLOY_VPS_PORTAINER.md](DEPLOY_VPS_PORTAINER.md)**.

---

## 🔑 Como Obter Cada Credencial

<details>
<summary><b>1. Telegram (Token, Canal e Meu ID)</b></summary>

1. No Telegram, converse com o [@BotFather](https://t.me/BotFather), envie `/newbot`, dê um nome e um `@username` terminado em `bot`. Copie o **Token**.
2. Crie um canal no Telegram e adicione o seu bot como **Administrador** com permissão de publicar mensagens.
3. Coloque o token no painel, salve, mande `/start` para o seu bot no privado, encaminhe uma mensagem do canal para ele e clique em **🔎 Detectar IDs do Telegram**.
4. *(Opcional)* No `@BotFather`, envie `/setcommands` para criar o menu azul com:
   ```text
   status - Ver saúde das fontes, WhatsApp e estatísticas
   ciclo - Disparar ciclo imediato de postagens
   id - Descobrir meu ID de usuário e ID do canal
   ```
</details>

<details>
<summary><b>2. WhatsApp (Canal ou Grupo)</b></summary>

- **Para Canal**: entre no seu canal → **⋮** → **Informações do canal** → **Compartilhar link** (`https://whatsapp.com/channel/...`). Certifique-se de que o chip conectado é dono ou administrador do canal (**⋮ > Informações do canal > Convidar administradores**).
- **Para Grupo**: copie o link de convite (`https://chat.whatsapp.com/...`) ou, depois de ler o QR Code no painel, clique em **👥 Listar grupos** e selecione o grupo na lista.
- **Vários destinos**: você pode colocar mais de um link/JID separado por vírgula (ex: `https://whatsapp.com/channel/abc, https://chat.whatsapp.com/xyz`).
</details>

<details>
<summary><b>3. Mercado Livre, Shopee, Amazon, AliExpress e Terabyte</b></summary>

- **Mercado Livre**: acesse [mercadolivre.com.br/afiliados](https://www.mercadolivre.com.br/afiliados) → **Linkbuilder** → copie a **Etiqueta em uso** (`ML_ETIQUETA`).
- **Shopee**: acesse [affiliate.shopee.com.br](https://affiliate.shopee.com.br/) → **Open API** → copie `App ID` e `App Secret`.
- **Amazon**: acesse [associados.amazon.com.br](https://associados.amazon.com.br/) → copie sua tag (`seunome-20`). *(Creators API é opcional).*
- **AliExpress**: acesse `portals.aliexpress.com` → **Tools → API** → copie `App Key`, `App Secret` e `Tracking ID`.
- **Terabyte**: Central do Cliente → **Parceiros → Links** → copie o código depois de `p=`.
</details>

---

## ⚙️ Configurações de Filtros e Anti-Ban (`config.yaml`)

O arquivo [`config.yaml`](config.yaml) controla horários, descontos e proteções contra banimento:

```yaml
geral:
  intervalo_minutos: 45              # Busca novas ofertas a cada 45 min
  max_posts_por_ciclo: 3             # Máximo de ofertas por rodada
  espacamento_segundos: 120          # Pausa base entre um post e outro
  variacao_espacamento_segundos: 60  # + até 60s aleatórios no WhatsApp (ritmo humano)
  max_posts_dia_whatsapp: 30         # Teto diário no WhatsApp (0 = sem teto)
  nao_repetir_dias: 7                # Não repete o mesmo produto dentro de 7 dias
  horario_ativo: "08:00-23:00"       # Só posta nesse horário ("" = 24h)
```

---

## 💻 Comandos Úteis no Terminal

| Comando | O que faz |
|---|---|
| `uv run python -m ofertas painel` | Abre o painel web gráfico (porta 8481) |
| `uv run python -m ofertas check` | Mostra o status do Telegram, WhatsApp e lojas |
| `uv run python -m ofertas run` | Roda o bot 24x7 (ciclos automáticos + conversor) |
| `uv run python -m ofertas ciclo` | Executa 1 rodada de busca e postagem agora |
| `uv run python -m ofertas converter <URL>` | Converte um link e mostra a prévia (sem postar) |
| `uv run python -m ofertas postar <URL>` | Converte e posta (aceita `--destino ambos/telegram/whatsapp`) |
| `uv run python -m ofertas testar <loja>` | Testa `ml`, `shopee`, `amazon`, `aliexpress` ou `terabyte` |

---

## 📁 Estrutura do Projeto

```text
bot-ofertas/
├── config.yaml               # Intervalos, filtros, anti-ban e lojas ativas
├── .env.example              # Modelo das chaves e tokens (copie para .env)
├── Dockerfile                # Container Python 3.12 + Node.js 22 + Chromium
├── docker-compose.yml        # Orquestração Docker local
├── portainer-stack-swarm.yml # Stack Docker Swarm + Traefik
├── PAINEL.bat / run.bat      # Atalhos com 2 cliques no Windows
├── DEPLOY_VPS_PORTAINER.md   # Guia passo a passo na VPS
├── MANUAL_DO_BOT.md          # Manual detalhado de uso
│
├── ponte/                    # Ponte Node.js para WhatsApp (Baileys)
│   ├── package.json
│   └── ponte.mjs
│
├── data/                     # Dados persistentes (não vai para o Git)
│   ├── ml_profile/           # Sessão do Mercado Livre
│   ├── whatsapp-auth/        # Sessão conectada do WhatsApp
│   ├── canal.json            # Cache dos canais/grupos do WhatsApp
│   ├── nichos.json           # Nichos selecionados no painel
│   └── ofertas.db            # Histórico anti-repetição (SQLite)
│
└── ofertas/                  # Código Python principal
    ├── bot_interativo.py     # Bot do Telegram + conversor TG/WA + loop
    ├── pipeline.py           # Coleta -> Filtro -> Escolha -> Afiliado -> Post
    ├── whatsapp.py           # Cliente HTTP da ponte WhatsApp
    ├── telegram_poster.py    # Envio de fotos e botões no Telegram
    ├── formatter.py          # Layout HTML (Telegram) e Markdown (WhatsApp)
    ├── painel.py / html      # Painel web (QR Code, prévia, nichos, logs)
    └── sources/              # Mercado Livre, Shopee, Amazon, AliExpress, Terabyte
```

---

## ⚖️ Boas Práticas e Segurança

- **Aviso de Afiliado**: os programas de afiliados exigem transparência. Coloque na descrição do seu canal/grupo:
  > *"Como participante de programas de afiliados, podemos receber comissão pelas compras qualificadas realizadas através dos links postados, sem custo adicional para você."*
- **Nunca compartilhe `.env` ou a pasta `data/`**: eles guardam tokens e sessões logadas.

---

## 👏 Créditos e Licença

Baseado inicialmente no projeto em vídeo de **Kenzo Nakagawa** ([assista no YouTube](https://youtu.be/Wjt_LMtGftI?si=5ruxvaG5ORmTT5Dj)) e evoluído para uma arquitetura híbrida multi-plataforma (**Telegram + WhatsApp**, **5 lojas**, **Docker/Swarm + Painel Web**).

Distribuído sob a licença **MIT**.
