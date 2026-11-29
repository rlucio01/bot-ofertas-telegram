# Guia de Implantação 24x7 na VPS (Docker Swarm + Portainer + Traefik) 🚀

Este guia explica o passo a passo completo para colocar e atualizar o **Bot de Ofertas (Telegram + WhatsApp)** rodando 24h na sua VPS, incluindo como **conectar e testar o WhatsApp via QR Code**.

---

## 📋 Visão Geral da Arquitetura

No Docker Swarm, o bot roda em um único container com:
- **Python 3.12 + Playwright Chromium**: coleta promoções (ML, Shopee, Amazon, AliExpress, Terabyte) e posta no Telegram.
- **Node.js 22 + Ponte WhatsApp (Baileys)**: roda internamente em `127.0.0.1:8494` para postar em Canais e Grupos do WhatsApp.
- **Persistência em `/opt/bot-ofertas/data`**: guarda banco SQLite (`ofertas.db`), sessão do Mercado Livre (`ml_profile/` e `ml_state.json`), sessão do WhatsApp (`whatsapp-auth/`), cache do destino (`canal.json`) e nichos (`nichos.json`).
- **Traefik**: expõe o Painel Web em HTTPS (`https://ofertas.seudominio.com`) para você escanear o QR Code do WhatsApp e gerenciar tudo pelo navegador.

---

## 🎯 Escolha o Modo de Operação (`APP_MODE`)

| Modo | Descrição | Quando usar |
|---|---|---|
| **`APP_MODE=painel`** (Recomendado p/ WhatsApp) | Sobe o **Painel Web na porta 8481** (QR Code, prévia de links, nichos, logs) e liga o bot automaticamente (`AUTO_START_BOT=true`). | Necessário na primeira vez para ler o **QR Code do WhatsApp** pelo navegador (protegido com senha BasicAuth do Traefik). |
| **`APP_MODE=run`** | Roda somente o bot + ponte WhatsApp em segundo plano, sem servidor web. | Opcional depois que o WhatsApp já estiver conectado (`whatsapp-auth/` salvo), se quiser economizar ainda mais recursos. |

---

## 📦 Passo 1: Atualizar os Arquivos e Imagem na VPS

Se você já tem o bot rodando via [`deploy_vps.py`](deploy_vps.py), basta rodar no PowerShell do seu PC:
```powershell
uv run python deploy_vps.py
```
Ele envia os arquivos novos (incluindo `ponte/`, `Dockerfile`, `ofertas/whatsapp.py`, etc.) e reconstrói a imagem Docker na VPS.

Se preferir fazer manualmente na VPS:
```bash
sudo mkdir -p /opt/bot-ofertas/data/whatsapp-auth /opt/bot-ofertas/data/ml_profile
cd /opt/bot-ofertas
docker build -t bot-ofertas:latest -t bot-ofertas-telegram:latest .
```

---

## 🚢 Passo 2: Atualizar a Stack no Portainer

1. No **Portainer**, vá em **Swarm** → **Stacks** → abra a stack `bot-ofertas` → aba **Editor**.
2. Atualize o conteúdo usando [`portainer-stack-swarm.yml`](portainer-stack-swarm.yml).
3. Confira as variáveis de ambiente na stack:

| Variável | Exemplo de Valor | Obrigatório |
|---|---|---|
| `APP_MODE` | `painel` | Sim (para ver o QR Code no painel) |
| `DOMAIN` | `ofertas.seudominio.com` | Sim (no modo painel com Traefik) |
| `CERT_RESOLVER` | `letsencrypt` | Sim |
| `TELEGRAM_BOT_TOKEN` | `123456:ABC...` | Se usar Telegram |
| `TELEGRAM_CHAT_ID` | `-1001234567890` | Se usar Telegram |
| `TELEGRAM_OWNER_ID` | `20192477` | Se usar Telegram |
| `WHATSAPP_CANAL` | `https://chat.whatsapp.com/...` ou `https://whatsapp.com/channel/...` | Se usar WhatsApp (pode deixar vazio e preencher pelo painel) |
| `ML_ETIQUETA` | `sua_etiqueta` | Se usar Mercado Livre |
| `AMAZON_TAG` | `seunome-20` | Se usar Amazon |
| `SHOPEE_APP_ID` / `SECRET` | `...` | Se usar Shopee |
| `ALIEXPRESS_APP_KEY` / `SECRET` / `TRACKING_ID` | `...` | Opcional (AliExpress) |
| `TERABYTE_PARCEIRO` | `...` | Opcional (Terabyte) |

> [!IMPORTANT]
> **Proteja o Painel Web com senha (Traefik BasicAuth):**  
> Como o painel exibe o QR Code do WhatsApp e controles do bot, **não deixe o painel aberto sem senha na internet**.  
> Na VPS, gere o usuário/senha e descomente as linhas de `basicauth` no [`portainer-stack-swarm.yml`](portainer-stack-swarm.yml):
> ```bash
> sudo apt-get install -y apache2-utils
> echo $(htpasswd -nb admin sua_senha_forte) | sed -e s/\\$/\\$\\$/g
> ```

4. Clique em **Update the stack** (mantendo **sempre `replicas: 1`**).

---

## 📲 Passo 3: Conectar e Testar um WhatsApp na Prática pela VPS

Para testar com segurança sem arriscar seu número principal:

1. **Prepare o WhatsApp de teste**:
   - Pegue um **chip secundário** (ou número de teste) no WhatsApp.
   - Crie um **Grupo de Teste** só com você (ou um Canal de Teste onde esse número seja **Administrador**).
2. **Abra o Painel Web da VPS**:
   - Acesse `https://seu-dominio` (com usuário e senha do BasicAuth).
3. **Leia o QR Code**:
   - No card **📲 Conectar WhatsApp**, clique em **Ligar ponte WhatsApp** (se ainda não estiver ligada) e aguarde o **QR Code** aparecer.
   - No celular de teste: **WhatsApp → ⋮ → Aparelhos conectados → Conectar um aparelho** → aponte a câmera para a tela.
   - Em segundos o painel mostrará: `✅ Conectado como +55...`.
4. **Escolha o grupo ou canal de teste**:
   - **Se for Grupo**: clique no botão **👥 Listar grupos** no painel e clique no seu grupo de teste — ele preenche o campo automaticamente; depois clique em **💾 Salvar e verificar**.
   - **Se for Canal**: cole o link `https://whatsapp.com/channel/...` e clique em **💾 Salvar e verificar**.
   - *(Dica: também funciona via link de convite de grupo `https://chat.whatsapp.com/...`)*.
5. **Envie um post de teste**:
   - Clique em **✉️ Enviar post de teste** e confira se chegou no grupo/canal do WhatsApp.
   - Depois, teste convertendo um produto real no card **🔗 Publicar um link** → **👀 Gerar prévia** → **📲 Só WhatsApp** (ou **🚀 Postar nos dois**).
6. **Teste pelo privado do Telegram** *(se usar Telegram junto)*:
   - Mande um link de produto para o seu bot no privado do Telegram: ele responderá com os botões **✅ Só Telegram**, **📲 Só WhatsApp** e **🚀 Postar nos dois**.
   - Mande `/status` para confirmar que o WhatsApp aparece conectado e contabilizando os envios de hoje.

---

## 🔁 Depois de Conectar: Posso Voltar para `APP_MODE=run`?

**Sim!** A sessão do WhatsApp fica salva na VPS em `/opt/bot-ofertas/data/whatsapp-auth/` e o destino em `/opt/bot-ofertas/data/canal.json`.
- Se quiser deixar o painel fechado depois de conectar o WhatsApp, mude `APP_MODE=run` na stack (lembrando de garantir que `WHATSAPP_CANAL` esteja preenchido nas variáveis de ambiente da stack ou no `/app/.env`).
- Se precisar trocar o número do WhatsApp ou ler outro QR Code, volte para `APP_MODE=painel`.

---

## 🛠️ Dúvidas Comuns

- **O WhatsApp desconectou ou pediu QR Code de novo**: se você clicar em "Desconectar" no celular, a sessão é apagada automaticamente e um novo QR aparece no painel.
- **Post recusado no Canal**: confira se o número conectado é **Dono ou Administrador** do canal (seguidor comum não pode postar).
- **Por que `replicas: 1`?** Tanto o polling do Telegram (`409 Conflict`) quanto a sessão única do WhatsApp (`Stream Errored / conflict`) exigem exatamente **1 instância** rodando por vez.
