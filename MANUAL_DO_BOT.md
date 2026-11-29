# Manual Completo do Bot de Ofertas (Telegram + WhatsApp) 🤖🔥

Este guia reúne o funcionamento interno, os comandos do Telegram, a operação no WhatsApp, o conversor de links e as dicas de manutenção para uso local ou na VPS.

---

## 📑 Sumário
1. [Como o Bot Funciona por Baixo dos Panos](#1-como-o-bot-funciona-por-baixo-dos-panos)
2. [As 5 Lojas e Como Geram Comissões](#2-as-5-lojas-e-como-geram-comissões)
3. [Integração com WhatsApp (Canais e Grupos)](#3-integração-com-whatsapp-canais-e-grupos)
4. [Comandos e Interações no Telegram](#4-comandos-e-interações-no-telegram)
5. [O Conversor Manual (Telegram e Painel Web)](#5-o-conversor-manual-telegram-e-painel-web)
6. [Configurações, Filtros e Anti-Ban (`config.yaml`)](#6-configurações-filtros-e-anti-ban-configyaml)
7. [Manutenção, Logs e Resolução de Problemas](#7-manutenção-logs-e-resolução-de-problemas)

---

## 1. Como o Bot Funciona por Baixo dos Panos

A cada ciclo automático (padrão a cada 45 minutos), o bot executa 5 etapas:

```text
[1. Coleta] ──> [2. Filtros] ──> [3. Seleção] ──> [4. Links Afiliados] ──> [5. Publicação]
 (5 lojas)      (Desconto,       (Top N por          (ML Linkbuilder        (Telegram HTML/botão
                 Anti-repetição)  desconto/nichos)    e APIs/tags)           + WhatsApp foto/texto)
```

1. **Coleta**: busca promoções nas lojas ativas no `config.yaml` (respeitando os nichos escolhidos no painel).
2. **Filtros**:
   - Descarta itens sem título ou já postados nos últimos $X$ dias (`nao_repetir_dias` no `ofertas.db`).
   - Exige desconto mínimo (`desconto_minimo`), respeita `preco_minimo`/`preco_maximo` e remove itens com `palavras_bloqueadas`.
3. **Seleção**: ordena pelo maior desconto, alterna entre as lojas e evita variações repetidas do mesmo produto.
4. **Links de Afiliado**: gera os links curtos do Mercado Livre (`meli.la/...`) apenas para as ofertas aprovadas.
5. **Publicação**:
   - Envia no **Telegram** (foto + legenda HTML + botão `🛒 Pegar oferta`).
   - Envia no **WhatsApp** (foto + texto Markdown com o link no corpo), respeitando `max_posts_dia_whatsapp` e pausa aleatória (`variacao_espacamento_segundos`).

---

## 2. As 5 Lojas e Como Geram Comissões

- **💛 Mercado Livre**: scraping de ofertas + Linkbuilder autenticado (`data/ml_profile` / `data/ml_state.json`).
- **🧡 Shopee**: Open API oficial (`productOfferV2`) via `SHOPEE_APP_ID` e `SHOPEE_APP_SECRET`.
- **📦 Amazon**: Creators API (quando configurada) ou scraping com aplicação da `AMAZON_TAG`.
- **🛒 AliExpress**: API oficial AliExpress Portals (`ALIEXPRESS_APP_KEY`, `SECRET` e `TRACKING_ID`).
- **🖥️ Terabyte**: aplica `?p=TERABYTE_PARCEIRO` no conversor manual. A coleta automática (`terabyte.ativa`) vem desligada por padrão e conta com orçamento de chamadas em `data/terabyte_chamadas.json`.

---

## 3. Integração com WhatsApp (Canais e Grupos)

- **Ponte local (`ponte/ponte.mjs`)**: roda em Node.js com Baileys na porta `127.0.0.1:8494`.
- **Destinos aceitos em `WHATSAPP_CANAL`**:
  - Link de Canal: `https://whatsapp.com/channel/...` (o número conectado deve ser **Dono** ou **Administrador**).
  - Link de Grupo: `https://chat.whatsapp.com/...` (o bot tenta entrar se ainda não participar e valida se tem permissão de envio).
  - JID direto: `123456@newsletter` ou `123456@g.us` (pode usar o botão **👥 Listar grupos** no painel).
  - Múltiplos destinos: separe com vírgula (ex.: canal + grupo).
- **Segurança da conta**: sempre utilize um **chip separado** do seu WhatsApp pessoal.

---

## 4. Comandos e Interações no Telegram

Envie no privado do bot (liberado apenas para os IDs em `TELEGRAM_OWNER_ID`):

| Comando | O que faz |
|---|---|
| `/status` | Mostra total de postagens, situação e contagem diária do WhatsApp, fontes ativas e filtros. |
| `/ciclo` | Dispara uma rodada imediata de busca e postagem nos destinos ativos. |
| `/id` | Mostra o seu User ID e o Chat ID (encaminhe um post do canal para descobrir o ID dele). |
| `/start` | Exibe o resumo de ajuda. |

---

## 5. O Conversor Manual (Telegram e Painel Web)

- **Pelo Telegram**: cole qualquer link de produto das 5 lojas no privado do bot. Ele gera a prévia com botões:
  - **✅ Só Telegram**
  - **📲 Só WhatsApp**
  - **🚀 Postar nos dois**
  - **🗑 Descartar**
- **Pelo Painel Web**: na seção **🔗 Publicar um link**, cole a URL, clique em **👀 Gerar prévia** e escolha publicar nos dois, só no Telegram ou só no WhatsApp.

---

## 6. Configurações, Filtros e Anti-Ban (`config.yaml`)

```yaml
geral:
  intervalo_minutos: 45              # Frequência dos ciclos
  max_posts_por_ciclo: 3             # Máximo de ofertas por ciclo
  espacamento_segundos: 120          # Pausa base entre posts
  variacao_espacamento_segundos: 60  # Variação aleatória extra quando posta no WhatsApp
  max_posts_dia_whatsapp: 30         # Teto diário para o WhatsApp (0 = ilimitado)
  nao_repetir_dias: 7                # Prazo para não repetir o mesmo item
  horario_ativo: "08:00-23:00"       # Janela de horário permitida
```

---

## 7. Manutenção, Logs e Resolução de Problemas

- **Logs do Bot e da Ponte**: no Painel Web, use as abas **Logs do Bot** e **Logs da Ponte WhatsApp** para acompanhar cada envio (inclusive confirmação `ack` do WhatsApp).
- **Sessão do Mercado Livre expirou**: rode `uv run python -m ofertas ml-login` e `uv run python -m ofertas ml-export`, depois envie `data/ml_state.json` para `/opt/bot-ofertas/data/` na VPS.
- **Reiniciar na VPS**: no Portainer, vá em **Services** → `bot-ofertas_bot-ofertas` → **Restart** (mantendo `replicas: 1`).
