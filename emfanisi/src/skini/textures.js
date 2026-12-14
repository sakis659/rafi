/*
  textures.js: οι "ζωγραφιές" που κολλάμε πάνω στα 3D αντικείμενα.

  Δεν κατεβάζουμε εικόνες. Ζωγραφίζουμε με κώδικα πάνω σε έναν κρυφό καμβά
  και τον δίνουμε στο Three.js σαν αυτοκόλλητο (texture).
*/
import { CanvasTexture, RepeatWrapping, SRGBColorSpace } from 'three'

const FONT = '"Commissioner Variable", sans-serif'

// Περιμένει να φορτώσει η γραμματοσειρά. Αλλιώς οι ετικέτες θα έβγαιναν με άλλη.
export function loadFont() {
  const sample = 'Ήλιος SPF 50 νιασιναμίδη'
  return Promise.all([document.fonts.load(`800 60px ${FONT}`, sample), document.fonts.load(`500 60px ${FONT}`, sample)])
}

// Φτιάχνει έναν καμβά, καλεί τη draw για να ζωγραφίσει, και τον επιστρέφει ως texture.
function paint(width, height, draw) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  draw(canvas.getContext('2d'), width, height)
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace // για να βγαίνουν σωστά τα χρώματα
  texture.anisotropy = 16 // για να μένει καθαρό το κείμενο όταν φαίνεται λοξά
  return texture
}

// Γράφει κεντραρισμένο κείμενο.
function write(ctx, text, x, y, size, color, weight = 800) {
  ctx.font = `${weight} ${size}px ${FONT}`
  ctx.fillStyle = color
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(text, x, y)
}

// Χάρτινη ετικέτα: μία μεγάλη γραμμή και, αν δοθεί, μία μικρή από κάτω.
export function paperLabel(width, height, big, bigSize, small = '', smallSize = 0) {
  return paint(width, height, (ctx, w, h) => {
    ctx.fillStyle = '#fffdf8'
    ctx.fillRect(0, 0, w, h)
    // Λεπτό πλαίσιο, όπως στις παλιές ετικέτες φαρμακείου.
    ctx.strokeStyle = '#b4600f'
    ctx.lineWidth = 6
    ctx.strokeRect(20, 20, w - 40, h - 40)
    write(ctx, big, w / 2, h * (small ? 0.42 : 0.52), bigSize, '#17221d')
    if (small) write(ctx, small, w / 2, h * 0.73, smallSize, '#3a3229', 600)
  })
}

// Το τύπωμα του αντηλιακού. Τυλίγεται γύρω από όλο το σωληνάριο, και το μπροστινό
// μέρος πέφτει στο ένα τέταρτο του πλάτους (x = w / 4).
export function tubePrint() {
  return paint(2048, 1024, (ctx, w, h) => {
    ctx.fillStyle = '#fffaf0'
    ctx.fillRect(0, 0, w, h)
    ctx.fillStyle = '#f28c28'
    ctx.fillRect(0, h * 0.88, w, h * 0.12)

    const x = w / 4
    ctx.fillStyle = '#f7b032'
    ctx.beginPath()
    ctx.arc(x, h * 0.32, 88, 0, Math.PI * 2)
    ctx.fill()

    // Οι 12 ακτίνες: στρίβουμε τον καμβά λίγο κάθε φορά και τραβάμε την ίδια γραμμή.
    ctx.strokeStyle = '#f7b032'
    ctx.lineWidth = 18
    ctx.lineCap = 'round'
    for (let i = 0; i < 12; i++) {
      ctx.save()
      ctx.translate(x, h * 0.32)
      ctx.rotate((i * Math.PI) / 6)
      ctx.beginPath()
      ctx.moveTo(0, -116)
      ctx.lineTo(0, -142)
      ctx.stroke()
      ctx.restore()
    }

    write(ctx, 'SPF 50', x, h * 0.57, 124, '#17221d')
    write(ctx, 'λιπαρό δέρμα', x, h * 0.675, 68, '#3a3229', 650)

    // Το "UVA" σε κύκλο, που εξηγεί ο οδηγός.
    ctx.strokeStyle = '#17221d'
    ctx.lineWidth = 6
    ctx.beginPath()
    ctx.arc(x, h * 0.785, 40, 0, Math.PI * 2)
    ctx.stroke()
    write(ctx, 'UVA', x, h * 0.788, 31, '#17221d')
  })
}

// Ξύλο: πολλές λεπτές κυματιστές γραμμές σε διαφορετικές αποχρώσεις.
export function wood() {
  const texture = paint(1024, 256, (ctx, w, h) => {
    ctx.fillStyle = '#b28460'
    ctx.fillRect(0, 0, w, h)
    for (let i = 0; i < 130; i++) {
      const y = Math.random() * h
      ctx.strokeStyle = Math.random() > 0.5 ? 'rgb(80 40 12 / 0.16)' : 'rgb(235 180 120 / 0.14)'
      ctx.lineWidth = 0.6 + Math.random() * 2.4
      ctx.beginPath()
      ctx.moveTo(0, y)
      ctx.bezierCurveTo(w * 0.3, y + Math.random() * 14 - 7, w * 0.7, y + Math.random() * 14 - 7, w, y)
      ctx.stroke()
    }
  })
  texture.wrapS = texture.wrapT = RepeatWrapping
  return texture
}

// Οι κάθετες σανίδες του τοίχου. Είναι ασπρόμαυρη εικόνα ύψους: το σκούρο φαίνεται βαθύ.
export function wallBoards() {
  const texture = paint(128, 8, (ctx, w, h) => {
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, w, h)
    const groove = ctx.createLinearGradient(0, 0, 14, 0)
    groove.addColorStop(0, '#fff')
    groove.addColorStop(0.5, '#000')
    groove.addColorStop(1, '#fff')
    ctx.fillStyle = groove
    ctx.fillRect(0, 0, 14, h)
  })
  texture.wrapS = texture.wrapT = RepeatWrapping
  return texture
}

// Απαλή λάμψη: δυνατή στο κέντρο, σβήνει προς τις άκρες.
export function glow() {
  return paint(256, 256, (ctx, w) => {
    const light = ctx.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2)
    light.addColorStop(0, 'rgb(255 255 255 / 1)')
    light.addColorStop(0.45, 'rgb(255 255 255 / 0.32)')
    light.addColorStop(1, 'rgb(255 255 255 / 0)')
    ctx.fillStyle = light
    ctx.fillRect(0, 0, w, w)
  })
}
