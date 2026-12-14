/*
  stage.js: στήνει τη σκηνή (τοίχο, ράφια, φώτα, κάμερα) και την κινεί.

  Η main.js τη χειρίζεται με λίγες εντολές:
  - setStep(αριθμός): πού βρισκόμαστε στο σκρολάρισμα. 0 = όλα τα ράφια, 1-3 = ένα ράφι.
    Το 1.5 σημαίνει στη μέση της διαδρομής από το 1 στο 2.
  - highlight(όνομα): ποιο προϊόν να ξεχωρίσει.
  - open(όνομα): το προϊόν έρχεται μπροστά και ανοίγει ο οδηγός του.
  - reset(): το προϊόν ξαναμπαίνει στο ράφι.

  Για να μην ξοδεύει μπαταρία, ζωγραφίζει μόνο όταν κάτι κινείται.
  Σε αδύναμη κάρτα γραφικών ζωγραφίζει πιο πρόχειρα όσο κινείται η εικόνα, και
  καθαρά μόλις σταματήσει (δες setQuality).
*/
import {
  AdditiveBlending,
  CircleGeometry,
  DirectionalLight,
  Group,
  HemisphereLight,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  MeshStandardMaterial,
  NeutralToneMapping,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  PMREMGenerator,
  Raycaster,
  Scene,
  Vector2,
  WebGLRenderer,
} from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { amberGlass, bottle, cream, duck, serum, sunscreen, towels } from './products.js'
import { glow, paperLabel, wallBoards, wood } from './textures.js'

const GAP = 2.9 // απόσταση από ράφι σε ράφι
// Πόσα σημεία ζωγραφίζουμε το πολύ, για να μη βαραίνει σε μεγάλες οθόνες:
const MAX_PIXELS = 8_000_000 // κανονικά
const MOVING_PIXELS = 1_400_000 // σε αδύναμη κάρτα, όσο κινείται η εικόνα
const FOV = 28 // πόσο ανοιχτός είναι ο φακός, σε μοίρες

// Τι κοιτά η κάμερα σε κάθε βήμα: κέντρο y, και πόσο πλάτος (w) και ύψος (h) πρέπει να χωρέσει.
const SHOTS = [
  { y: 0.65, w: 5.5, h: 8.9 },
  { y: GAP + 0.85, w: 4.1, h: 3 },
  { y: 0.85, w: 4.1, h: 3 },
  { y: -GAP + 0.75, w: 4.1, h: 3 },
]
// Σε όρθια οθόνη, στην αρχή δείχνουμε τα δύο πάνω ράφια για να μη βγαίνουν μικρά.
const PORTRAIT_FIRST = { y: 2.05, w: 5.1, h: 6 }
// Σε κοντό κινητό χωράει μόνο το πρώτο ράφι, αλλιώς το κουμπί πέφτει πάνω στα προϊόντα.
const SHORT_FIRST = { y: GAP + 0.85, w: 5.1, h: 3 }

export function createStage(canvas, { still, onOpen, onHover }) {
  // pointer: coarse = οθόνη αφής, δηλαδή κινητό ή tablet.
  const phone = matchMedia('(pointer: coarse)').matches

  // Ο renderer ζωγραφίζει τη σκηνή πάνω στον καμβά, με τη βοήθεια της κάρτας γραφικών.
  const renderer = new WebGLRenderer({ canvas, antialias: true })
  renderer.toneMapping = NeutralToneMapping
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = PCFShadowMap
  renderer.shadowMap.autoUpdate = false // οι σκιές ξαναγίνονται μόνο όταν κουνηθεί προϊόν

  const scene = new Scene()
  const camera = new PerspectiveCamera(FOV, 1, 0.1, 80)

  // Ένα αόρατο φωτεινό δωμάτιο γύρω μας. Αυτό καθρεφτίζεται πάνω στο γυαλί.
  const pmrem = new PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.03).texture
  scene.environmentIntensity = 0.5
  pmrem.dispose()

  /* ----- Φώτα ----- */
  scene.add(new HemisphereLight('#fff1dc', '#3a3222', 1))
  const sun = new DirectionalLight('#fff0d8', 2.4) // το κύριο φως, που κάνει και τις σκιές
  sun.position.set(-5, 6.5, 10)
  sun.castShadow = true
  sun.shadow.mapSize.set(phone ? 1024 : 2048, phone ? 1024 : 2048)
  Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 7, bottom: -6, near: 1, far: 26 })
  sun.shadow.normalBias = 0.03
  sun.shadow.radius = 5
  scene.add(sun)

  /* ----- Τοίχος ----- */
  const boards = wallBoards()
  boards.repeat.set(64, 1)
  const wall = new Mesh(
    new PlaneGeometry(44, 34),
    // Lambert = ματ υλικό, το πιο ελαφρύ. Ο τοίχος πιάνει όλη την οθόνη, άρα μετράει πολύ.
    new MeshLambertMaterial({ color: '#2d5446', bumpMap: boards, bumpScale: 3 }),
  )
  wall.position.z = -0.78
  wall.receiveShadow = true
  scene.add(wall)

  /* ----- Ράφια ----- */
  const woodMaterial = new MeshLambertMaterial({ map: wood() })
  const glowMap = glow()
  const glass = amberGlass()
  const products = {} // τα τρία προϊόντα που ανοίγουν οδηγό

  // Στήνει ένα ράφι: σανίδα, ταμπελάκι και λάμψη στον τοίχο.
  function shelf(y, name, glowColor, glowSize, glowHeight = 0.95) {
    const group = new Group()
    group.position.y = y
    const board = new Mesh(new RoundedBoxGeometry(5, 0.17, 1.5, 4, 0.025), woodMaterial)
    board.position.y = -0.085
    board.castShadow = board.receiveShadow = true

    const tag = new Mesh(
      new PlaneGeometry(1.12, 0.3),
      new MeshStandardMaterial({ map: paperLabel(896, 240, name, 122), roughness: 0.8 }),
    )
    tag.position.set(0, -0.17, 0.765)

    // AdditiveBlending: το χρώμα προστίθεται σε ό,τι είναι από πίσω, όπως το φως.
    const halo = new Mesh(
      new PlaneGeometry(glowSize, glowSize),
      new MeshBasicMaterial({
        map: glowMap,
        color: glowColor,
        transparent: true,
        blending: AdditiveBlending,
        depthWrite: false,
      }),
    )
    halo.position.set(0, glowHeight, -0.76)
    group.add(board, tag, halo)
    scene.add(group)
    return group
  }

  // Βάζει ένα αντικείμενο πάνω σε ράφι.
  function place(group, object, x, z, turn = 0) {
    object.position.set(x, 0, z)
    object.rotation.y = turn
    group.add(object)
    return object
  }

  // Δηλώνει ότι ένα αντικείμενο ανοίγει οδηγό, και θυμάται τη θέση του.
  function product(name, object) {
    object.userData = { name, home: object.position.clone(), turn: object.rotation.y, lift: 0 }
    products[name] = object
  }

  const top = shelf(GAP, 'Ήλιος', '#ffae42', 3.6)
  // Ο ήλιος: ένας φωτεινός δίσκος πάνω στον τοίχο, πίσω από το αντηλιακό.
  const disc = new Mesh(new CircleGeometry(0.98, 72), new MeshBasicMaterial({ color: '#ffb938', toneMapped: false }))
  disc.position.set(0, 1.12, -0.74)
  top.add(disc)
  product('sun', place(top, sunscreen(), 0, 0.15, 0.12))
  place(top, bottle(glass, 0.3, 0.95), -1.55, 0)
  place(top, bottle(glass, 0.24, 0.7), -0.98, 0.25)
  place(top, bottle(glass, 0.36, 1.2), 1.5, -0.05)

  const middle = shelf(0, 'Συστατικά', '#ff9a3c', 4.2)
  product('b3', place(middle, serum(glass), 0, 0.2, -0.1))
  place(middle, bottle(glass, 0.38, 1.5), -1.75, -0.1)
  place(middle, bottle(glass, 0.3, 1.1), -1.02, 0.02)
  place(middle, bottle(glass, 0.34, 1.25), 1.0, -0.12)
  place(middle, bottle(glass, 0.26, 0.82), 1.66, 0.12)

  const bottom = shelf(-GAP, 'Μωρό', '#b8765a', 4.4, 0.6)
  product('baby', place(bottom, cream(), 0.1, 0.1, -0.08))
  place(bottom, towels(), -1.5, -0.05, 0.12)
  place(bottom, duck(), 1.5, 0.2, 0.5)

  /* ----- Κατάσταση: τι ισχύει αυτή τη στιγμή ----- */
  let width = 1
  let height = 1
  let targetStep = 0 // πού θέλουμε να πάμε
  let step = 0 // πού είμαστε τώρα (πλησιάζει ομαλά τον στόχο)
  let hovered = null // προϊόν κάτω από το ποντίκι
  let linked = null // προϊόν που το κουμπί του είναι ενεργό
  let opening = null // προϊόν που ανοίγει τώρα
  let frameId = 0
  let last = 0
  let weak = false // αδύναμη κάρτα γραφικών; το μετράμε στο τέλος
  let full = true // ζωγραφίζουμε τώρα σε πλήρη ανάλυση;
  const pointer = new Vector2() // ποντίκι, από -1 έως 1
  const sway = new Vector2() // η ομαλή εκδοχή του, για την κάμερα
  const raycaster = new Raycaster()

  // Όρθια οθόνη: κείμενο πάνω και ράφι κάτω. Ίδιος κανόνας με το @media του style.css.
  const isPortrait = () => innerWidth <= 800 || innerWidth <= innerHeight

  // Σε ποια απόσταση πρέπει να είναι η κάμερα για να χωρέσει το κάδρο.
  function framing(index) {
    const portrait = isPortrait()
    const first = height < 660 ? SHORT_FIRST : PORTRAIT_FIRST
    const shot = index === 0 && portrait ? first : SHOTS[index]
    const spaceX = portrait ? 0.94 : 0.54 // τι μέρος της οθόνης πιάνει το ράφι
    const spaceY = portrait ? 0.54 : 0.94
    const perUnit = 2 * Math.tan(MathUtils.degToRad(FOV / 2))
    const distance = Math.max(shot.h / spaceY / perUnit, shot.w / spaceX / (perUnit * (width / height)))
    return { y: shot.y, distance }
  }

  function moveCamera() {
    const from = Math.floor(step)
    const to = Math.min(from + 1, SHOTS.length - 1)
    const a = framing(from)
    const b = framing(to)
    const t = step - from
    const y = MathUtils.lerp(a.y, b.y, t)
    // Στη μέση της διαδρομής από ράφι σε ράφι κάνουμε λίγο πίσω, σαν να μετακινείται κάποιος.
    const back = from > 0 ? Math.sin(t * Math.PI) * 0.8 : 0
    camera.position.set(sway.x * 0.55, y + 0.35 + sway.y * 0.25, MathUtils.lerp(a.distance, b.distance, t) + back)
    camera.lookAt(0, y, 0)
  }

  // Ανάλυση της εικόνας: πλήρης (true) ή χαμηλή (false).
  function setQuality(sharp) {
    full = sharp
    // Πόσα σημεία ζωγραφίζουμε για κάθε pixel. Σε υπολογιστή πάντα 2, ακόμα και σε απλή οθόνη:
    // ο browser τα μικραίνει μετά, και έτσι τα γράμματα στις ετικέτες βγαίνουν καθαρά.
    const wanted = phone ? Math.min(devicePixelRatio, 2.5) : 2
    const fit = (pixels) => Math.sqrt(pixels / (width * height))
    renderer.setPixelRatio(full ? Math.min(wanted, fit(MAX_PIXELS)) : Math.min(1, fit(MOVING_PIXELS)))
    renderer.setSize(width, height, false)
  }

  function resize() {
    width = canvas.clientWidth
    height = canvas.clientHeight
    if (!width || !height) return
    setQuality(full)
    camera.aspect = width / height
    // Μετακινούμε την εικόνα: δεξιά σε πλατιά οθόνη, κάτω σε όρθια, για να μένει χώρος στο κείμενο.
    const portrait = isPortrait()
    camera.setViewOffset(width, height, portrait ? 0 : -width * 0.22, portrait ? -height * 0.21 : 0, width, height)
    wake()
  }

  // Ένα καρέ. Επιστρέφει true αν κάτι κινείται ακόμα.
  function update(delta) {
    let moving = false
    let fast = false // κινείται κάτι αρκετά γρήγορα, ώστε να μη φαίνεται η χαμηλή ανάλυση;
    // Πλησιάζει ομαλά έναν στόχο. Με λιγότερη κίνηση πηγαίνει κατευθείαν.
    const ease = (value, goal, speed) => {
      const next = still ? goal : MathUtils.damp(value, goal, speed, delta)
      if (Math.abs(next - goal) < 0.0008) return goal
      moving = true
      if (Math.abs(next - goal) > 0.03) fast = true
      return next
    }

    step = ease(step, targetStep, 7)
    // Σε αδύναμη κάρτα η κάμερα δεν ακολουθεί το ποντίκι, για να μη ζωγραφίζουμε συνέχεια.
    const follow = !still && !weak
    sway.x = ease(sway.x, follow ? pointer.x : 0, 4)
    sway.y = ease(sway.y, follow ? pointer.y : 0, 4)
    moveCamera()

    for (const object of Object.values(products)) {
      const data = object.userData
      const before = data.lift
      const active = object === hovered || object === linked
      data.lift = ease(data.lift, opening === object ? 2 : active ? 1 : 0, opening ? 9 : 8)
      if (data.lift !== before) renderer.shadowMap.needsUpdate = true
      const raised = Math.min(data.lift, 1)
      const forward = Math.max(data.lift - 1, 0) // από 0 έως 1 μόνο όταν ανοίγει
      object.position.set(
        data.home.x,
        data.home.y + raised * 0.12 + forward * 0.1,
        data.home.z + raised * 0.15 + forward * 2.6,
      )
      // Στρίβει προς το ποντίκι όσο είναι σηκωμένο.
      object.rotation.y = data.turn + raised * (0.22 + sway.x * 0.35) - forward * 0.35
    }
    const sharp = !(weak && fast)
    if (sharp !== full) setQuality(sharp)
    renderer.render(scene, camera)
    return moving
  }

  function frame(now) {
    frameId = 0
    const delta = Math.min(Math.max(now - last, 0) / 1000, 1 / 15)
    last = now
    if (update(delta)) frameId = requestAnimationFrame(frame)
  }

  // Ξυπνά το ζωγράφισμα, αν δεν τρέχει ήδη.
  function wake() {
    if (frameId) return
    last = performance.now()
    frameId = requestAnimationFrame(frame)
  }

  /* ----- Ποντίκι και δάχτυλο ----- */

  // Ρίχνει μια νοητή ακτίνα από την κάμερα και βρίσκει ποιο προϊόν χτυπά.
  function productAt(event) {
    const box = canvas.getBoundingClientRect()
    const spot = new Vector2(
      ((event.clientX - box.left) / box.width) * 2 - 1,
      -((event.clientY - box.top) / box.height) * 2 + 1,
    )
    raycaster.setFromCamera(spot, camera)
    const hit = raycaster.intersectObjects(Object.values(products), true)[0]
    let object = hit?.object
    while (object && !object.userData.name) object = object.parent
    return object ?? null
  }

  addEventListener('pointermove', (event) => {
    if (event.pointerType !== 'mouse') return
    pointer.set((event.clientX / innerWidth) * 2 - 1, -(event.clientY / innerHeight) * 2 + 1)
    const found = event.target === canvas ? productAt(event) : null
    if (found !== hovered) {
      hovered = found
      onHover(found)
    }
    // Αν η σκηνή δεν φαίνεται, δεν έχει νόημα να ζωγραφίζουμε.
    if (canvas.getBoundingClientRect().bottom > 0) wake()
  })

  canvas.addEventListener('click', (event) => {
    const found = productAt(event)
    if (found) open(found.userData.name)
  })

  // Φέρνει το προϊόν μπροστά, το αφήνει μια στιγμή να διαβαστεί η ετικέτα, και μετά ειδοποιεί τη main.js να ανοίξει τον οδηγό.
  function open(name) {
    if (opening) return
    opening = products[name]
    wake()
    setTimeout(() => onOpen(name), still ? 0 : 1100)
  }

  // Αν αλλάξει το μέγεθος του καμβά (π.χ. γύρισε το κινητό), ξαναϋπολογίζουμε.
  new ResizeObserver(resize).observe(canvas)
  resize()
  renderer.shadowMap.needsUpdate = true
  update(0)

  // Χρονομετρούμε ένα καρέ. Το readPixels αναγκάζει την κάρτα γραφικών να το τελειώσει.
  // Πάνω από 20 χιλιοστά του δευτερολέπτου σημαίνει λιγότερα από 50 καρέ το δευτερόλεπτο.
  const gl = renderer.getContext()
  const pixel = new Uint8Array(4)
  const finish = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel)
  finish() // το πρώτο καρέ είναι πάντα αργό, γιατί ετοιμάζονται τα υλικά
  const start = performance.now()
  renderer.render(scene, camera)
  finish()
  weak = performance.now() - start > 20

  return {
    open,
    setStep(value) {
      targetStep = still ? Math.round(value) : value
      wake()
    },
    highlight(name) {
      linked = products[name] ?? null
      wake()
    },
    reset() {
      opening = null
      wake()
    },
  }
}
