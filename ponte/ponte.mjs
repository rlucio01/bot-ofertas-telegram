// Ponte local entre o app de ofertas (Python) e o WhatsApp, via Baileys.
//
// Conecta UM número lendo o QR code (como o WhatsApp Web) e expõe uma API HTTP
// só em 127.0.0.1 para o app:
//   GET  /status          -> { estado, conectado, numero, qr (data URL quando aguardando leitura) }
//   GET  /grupos          -> { grupos: [{ jid, nome, participantes, papel }] }
//   POST /canal/resolver  -> { link }            => { tipo, jid, nome, seguidores, papel }
//   POST /enviar          -> { jid, texto, imagem_url? } => { ok, id }
//   POST /sair            -> desconecta e apaga a sessão (pede QR de novo)
//
// Suporta Canais (@newsletter) e Grupos (@g.us).
// AVISO: automação do WhatsApp por conexão não oficial viola os termos do WhatsApp
// e o número pode ser banido. Use um chip separado e poste só nos seus próprios canais/grupos.
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import crypto from 'node:crypto'
import makeWASocket, {
  Browsers, DisconnectReason, encodeNewsletterMessage, fetchLatestWaWebVersion,
  generateMessageIDV2, proto, useMultiFileAuthState,
} from 'baileys'
import pino from 'pino'
import QRCode from 'qrcode'

const AQUI = path.dirname(fileURLToPath(import.meta.url))
const PORTA = Number(process.env.PONTE_PORTA || 8494)
const PASTA_AUTH = process.env.PONTE_AUTH || path.join(AQUI, '..', 'data', 'whatsapp-auth')

const log = (...a) => console.log(new Date().toTimeString().slice(0, 8), '[ponte]', ...a)
const logger = pino({ level: 'silent' })

let sock = null
let estado = 'iniciando'       // iniciando | aguardando_qr | conectado | desconectado | sessao_encerrada
let qrDataUrl = null
let numero = null
let tentativas = 0

// O WhatsApp recusa o QR ("não foi possível conectar o dispositivo") quando a versão
// do WhatsApp Web informada é antiga. Buscamos a atual no próprio web.whatsapp.com.
let versaoWa = null
async function versaoAtual() {
  if (versaoWa) return versaoWa
  try {
    const r = await fetchLatestWaWebVersion({})
    if (r?.isLatest && Array.isArray(r.version)) {
      versaoWa = r.version
      log('versão do WhatsApp Web:', versaoWa.join('.'))
    }
  } catch (e) {
    log('não consegui consultar a versão do WhatsApp Web — usando a embutida:', e?.message || e)
  }
  return versaoWa || undefined
}

async function conectar() {
  fs.mkdirSync(PASTA_AUTH, { recursive: true })
  const { state, saveCreds } = await useMultiFileAuthState(PASTA_AUTH)
  const version = await versaoAtual()
  sock = makeWASocket({
    ...(version ? { version } : {}),
    auth: state,
    logger,
    browser: Browsers.windows('Chrome'),
    markOnlineOnConnect: false,
    syncFullHistory: false,
    shouldSyncHistoryMessage: () => false,
    generateHighQualityLinkPreview: false,
  })
  sock.ev.on('creds.update', saveCreds)
  sock.ev.on('connection.update', async ({ connection, lastDisconnect, qr }) => {
    if (qr) {
      estado = 'aguardando_qr'
      qrDataUrl = await QRCode.toDataURL(qr, { margin: 1, width: 320 })
      log('QR code pronto — escaneie no painel (WhatsApp > Aparelhos conectados)')
    }
    if (connection === 'open') {
      estado = 'conectado'
      qrDataUrl = null
      tentativas = 0
      numero = (sock.user?.id || '').split(':')[0].split('@')[0] || null
      log('conectado como', numero)
    }
    if (connection === 'close') {
      const codigo = lastDisconnect?.error?.output?.statusCode
      if (codigo === DisconnectReason.loggedOut) {
        estado = 'sessao_encerrada'
        numero = null
        log('sessão encerrada no celular — apagando credenciais; será preciso ler o QR de novo')
        fs.rmSync(PASTA_AUTH, { recursive: true, force: true })
        setTimeout(conectar, 2000)
        return
      }
      estado = 'desconectado'
      tentativas += 1
      const espera = Math.min(60000, 2000 * tentativas)
      log(`conexão caiu (código ${codigo ?? '?'}) — reconectando em ${espera / 1000}s`)
      setTimeout(conectar, espera)
    }
  })
}

// ── Mídia ──────────────────────────────────────────────────────────────

async function baixarImagem(url) {
  const pegar = async (u) => {
    const r = await fetch(u, { headers: { 'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36' } })
    if (!r.ok) throw new Error(`foto: HTTP ${r.status}`)
    return { tipo: (r.headers.get('content-type') || '').split(';')[0].trim(), dados: Buffer.from(await r.arrayBuffer()) }
  }
  let img = await pegar(url)
  // WhatsApp não mostra WebP como foto; ML/Shopee servem a mesma imagem em .jpg
  if (img.tipo === 'image/webp' && /\.webp(\?|$)/i.test(url)) {
    img = await pegar(url.replace(/\.webp(\?|$)/i, '.jpg$1')).catch(() => img)
  }
  if (!['image/jpeg', 'image/png'].includes(img.tipo)) throw new Error(`foto em formato ${img.tipo || 'desconhecido'}`)
  return img
}

async function subirFotoCanal(dados) {
  const hash = crypto.createHash('sha256').update(dados).digest()
  const token = hash.toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
  let conn = await sock.refreshMediaConn(false)
  for (let tentativa = 0; tentativa < 2; tentativa++) {
    for (const { hostname } of conn.hosts) {
      const url = `https://${hostname}/newsletter/newsletter-image/${token}?auth=${encodeURIComponent(conn.auth)}&token=${token}`
      try {
        const r = await fetch(url, { method: 'POST', body: dados, headers: { 'Content-Type': 'application/octet-stream', Origin: 'https://web.whatsapp.com' } })
        const j = await r.json().catch(() => ({}))
        if (j.url || j.direct_path) return { url: j.url, directPath: j.direct_path, handle: j.handle, hash }
      } catch { /* tenta o próximo servidor */ }
    }
    conn = await sock.refreshMediaConn(true)
  }
  throw new Error('upload da foto falhou')
}

async function enviarFotoCanal(jid, imagemUrl, legenda, id) {
  const { tipo, dados } = await baixarImagem(imagemUrl)
  const up = await subirFotoCanal(dados)
  const msg = proto.Message.fromObject({
    imageMessage: {
      url: up.url, directPath: up.directPath, mimetype: tipo,
      fileSha256: up.hash, fileLength: dados.length, caption: legenda || '',
    },
  })
  await sock.sendNode({
    tag: 'message',
    attrs: { to: jid, id, type: 'media', ...(up.handle ? { media_id: up.handle } : {}) },
    content: [{ tag: 'plaintext', attrs: { mediatype: 'image' }, content: encodeNewsletterMessage(msg) }],
  })
}

async function enviarConfirmado(jid, texto, imagemUrl = null, esperaMs = 15000) {
  const id = generateMessageIDV2(sock.user?.id)
  let resolver
  const ack = new Promise((ok) => { resolver = ok })
  const ouvir = (node) => { if (node?.attrs?.id === id) resolver(node.attrs) }
  sock.ws.on('CB:ack,class:message', ouvir)
  const limite = setTimeout(() => resolver(null), esperaMs)
  try {
    if (jid.endsWith('@newsletter')) {
      if (imagemUrl) {
        await enviarFotoCanal(jid, imagemUrl, texto, id)
      } else {
        await sock.sendMessage(jid, { text: texto || '' }, { messageId: id })
      }
    } else {
      // Grupo (@g.us): baixa a imagem antes para tratar .webp -> .jpg e enviar via Buffer
      if (imagemUrl) {
        const { tipo, dados } = await baixarImagem(imagemUrl)
        await sock.sendMessage(jid, { image: dados, mimetype: tipo, caption: texto || '' }, { messageId: id })
      } else {
        await sock.sendMessage(jid, { text: texto || '' }, { messageId: id })
      }
    }
    const a = await ack
    if (!a) {
      log(`post ${id}: sem confirmação do WhatsApp em ${esperaMs / 1000}s`)
      return { erro: 'sem confirmação do WhatsApp (o post pode não ter chegado)' }
    }
    if (a.error) {
      log(`post ${id}: RECUSADO pelo WhatsApp (erro ${a.error})`, JSON.stringify(a))
      return { erro: `erro ${a.error}` }
    }
    log(`post ${id}: confirmado pelo WhatsApp ✓`)
    return { id }
  } finally {
    clearTimeout(limite)
    sock.ws.off('CB:ack,class:message', ouvir)
  }
}

// ── Resolução de Canais e Grupos ───────────────────────────────────────

function codigoCanalDoLink(link) {
  const m = String(link || '').match(/whatsapp\.com\/channel\/([A-Za-z0-9_-]+)/)
  return m ? m[1] : null
}

function codigoGrupoDoLink(link) {
  const m = String(link || '').match(/chat\.whatsapp\.com\/(?:invite\/)?([A-Za-z0-9_-]+)/)
  return m ? m[1] : null
}

function papelNoGrupo(meta) {
  const meuId = (sock.user?.id || '').split(':')[0].split('@')[0]
  const meuLid = (sock.user?.lid || '').split(':')[0].split('@')[0]
  const part = (meta?.participants || []).find((p) => {
    const pid = (p.id || '').split(':')[0].split('@')[0]
    const plid = (p.lid || '').split(':')[0].split('@')[0]
    return (meuId && (pid === meuId || plid === meuId)) || (meuLid && (pid === meuLid || plid === meuLid))
  })
  if (!part) return 'NON_MEMBER'
  if (part.admin === 'superadmin') return 'OWNER'
  if (part.admin === 'admin') return 'ADMIN'
  return meta?.announce ? 'SUBSCRIBER' : 'MEMBER'
}

async function resolverDestino(entrada) {
  const alvo = String(entrada || '').trim()
  if (!alvo) throw new Error('Informe o link do canal ou grupo do WhatsApp')

  // JID direto
  if (alvo.endsWith('@newsletter')) {
    const meta = await sock.newsletterMetadata('jid', alvo)
    if (!meta?.id) throw new Error('Canal não encontrado')
    const bruto = meta.name || meta.thread_metadata?.name || ''
    const nome = typeof bruto === 'string' ? bruto : (bruto.text || '')
    const segs = meta.subscribers ?? meta.thread_metadata?.subscribers_count ?? null
    const papel = meta.viewer_metadata?.role || null
    return { tipo: 'canal', jid: meta.id, nome, seguidores: segs != null ? Number(segs) : null, papel }
  }

  if (alvo.endsWith('@g.us')) {
    const meta = await sock.groupMetadata(alvo)
    if (!meta?.id) throw new Error('Grupo não encontrado')
    const papel = papelNoGrupo(meta)
    return { tipo: 'grupo', jid: meta.id, nome: meta.subject || '', seguidores: meta.size ?? meta.participants?.length ?? null, papel }
  }

  // Link de Canal
  const codCanal = codigoCanalDoLink(alvo)
  if (codCanal) {
    const meta = await sock.newsletterMetadata('invite', codCanal)
    if (!meta?.id) throw new Error('Canal não encontrado')
    const bruto = meta.name || meta.thread_metadata?.name || ''
    const nome = typeof bruto === 'string' ? bruto : (bruto.text || '')
    const segs = meta.subscribers ?? meta.thread_metadata?.subscribers_count ?? null
    const papel = meta.viewer_metadata?.role || null
    log(`canal "${nome}": papel deste número = ${papel ?? '?'}`)
    return { tipo: 'canal', jid: meta.id, nome, seguidores: segs != null ? Number(segs) : null, papel }
  }

  // Link de Grupo
  const codGrupo = codigoGrupoDoLink(alvo)
  if (codGrupo) {
    let meta = await sock.groupGetInviteInfo(codGrupo)
    if (!meta?.id) throw new Error('Grupo não encontrado')
    let papel = papelNoGrupo(meta)
    // Se ainda não participa do grupo, tenta entrar pelo link de convite
    if (papel === 'NON_MEMBER') {
      try {
        await sock.groupAcceptInvite(codGrupo)
        meta = await sock.groupMetadata(meta.id)
        papel = papelNoGrupo(meta)
      } catch (e) {
        log('aviso ao entrar no grupo:', e?.message || e)
      }
    }
    log(`grupo "${meta.subject}": papel deste número = ${papel}`)
    return { tipo: 'grupo', jid: meta.id, nome: meta.subject || '', seguidores: meta.size ?? meta.participants?.length ?? null, papel }
  }

  throw new Error('Link inválido (use https://whatsapp.com/channel/... ou https://chat.whatsapp.com/...)')
}

function lerCorpo(req) {
  return new Promise((ok) => {
    let dados = ''
    req.on('data', (c) => { dados += c })
    req.on('end', () => { try { ok(dados ? JSON.parse(dados) : {}) } catch { ok({}) } })
  })
}

function responder(res, codigo, obj) {
  res.writeHead(codigo, { 'Content-Type': 'application/json; charset=utf-8' })
  res.end(JSON.stringify(obj))
}

const servidor = http.createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && req.url === '/status') {
      return responder(res, 200, { estado, conectado: estado === 'conectado', numero, qr: qrDataUrl })
    }
    if (req.method === 'GET' && req.url === '/grupos') {
      if (estado !== 'conectado') {
        return responder(res, 409, { erro: 'WhatsApp não conectado — leia o QR code no painel' })
      }
      const mapa = await sock.groupFetchAllParticipating()
      const grupos = Object.values(mapa || {}).map((g) => ({
        jid: g.id,
        nome: g.subject || g.id,
        participantes: g.size ?? g.participants?.length ?? null,
        papel: papelNoGrupo(g),
      })).sort((a, b) => a.nome.localeCompare(b.nome))
      return responder(res, 200, { grupos })
    }
    if (req.method !== 'POST') return responder(res, 404, { erro: 'rota desconhecida' })
    const corpo = await lerCorpo(req)

    if (req.url === '/sair') {
      if (sock) await sock.logout().catch(() => {})
      return responder(res, 200, { ok: true })
    }
    if (estado !== 'conectado') {
      return responder(res, 409, { erro: 'WhatsApp não conectado — leia o QR code no painel' })
    }
    if (req.url === '/canal/resolver' || req.url === '/destino/resolver') {
      try {
        const info = await resolverDestino(corpo.link)
        return responder(res, 200, info)
      } catch (e) {
        return responder(res, 400, { erro: e.message })
      }
    }
    if (req.url === '/enviar') {
      const { jid, texto, imagem_url: imagem } = corpo
      if (!jid || (!String(jid).endsWith('@newsletter') && !String(jid).endsWith('@g.us'))) {
        return responder(res, 400, { erro: 'Destino precisa ser um canal (...@newsletter) ou grupo (...@g.us)' })
      }
      let r = await enviarConfirmado(jid, texto || '', imagem || null).catch((e) => ({ erro: e.message }))
      if (r.erro && imagem) {
        log('post com foto recusado (', r.erro, ') — tentando só o texto')
        const r2 = await enviarConfirmado(jid, texto || '', null).catch((e) => ({ erro: e.message }))
        if (!r2.erro) return responder(res, 200, { ok: true, id: r2.id, sem_foto: true })
        r = r2
      }
      if (r.erro) return responder(res, 502, { erro: `O WhatsApp recusou o post: ${r.erro}` })
      return responder(res, 200, { ok: true, id: r.id })
    }
    return responder(res, 404, { erro: 'rota desconhecida' })
  } catch (e) {
    log('erro:', e.message)
    return responder(res, 500, { erro: e.message })
  }
})

servidor.listen(PORTA, '127.0.0.1', () => log(`ouvindo em http://127.0.0.1:${PORTA}`))
conectar().catch((e) => { log('falha ao iniciar:', e.message); estado = 'desconectado' })
