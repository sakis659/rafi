/*
  products.js: τα αντικείμενα που στέκονται στα ράφια.

  Κάθε συνάρτηση επιστρέφει ένα Group, δηλαδή μια ομάδα από σχήματα που
  κινούνται μαζί. Το κάτω μέρος κάθε αντικειμένου είναι στο y = 0, ώστε να
  κάθεται σωστά πάνω στο ράφι.

  LatheGeometry = "τόρνος": δίνεις το περίγραμμα της μισής πλευράς [ακτίνα, ύψος]
  και το περιστρέφει γύρω γύρω. Έτσι γίνονται τα μπουκάλια και τα βαζάκια.
*/
import {
  BufferGeometry,
  CylinderGeometry,
  Float32BufferAttribute,
  Group,
  LatheGeometry,
  MathUtils,
  Mesh,
  MeshPhysicalMaterial,
  MeshStandardMaterial,
  SphereGeometry,
  SplineCurve,
  Vector2,
} from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { paperLabel, tubePrint } from './textures.js'

// Μικρή βοηθητική: σχήμα + υλικό = αντικείμενο στο ύψος y, με σκιές.
function part(geometry, material, y = 0) {
  const mesh = new Mesh(geometry, material)
  mesh.position.y = y
  mesh.castShadow = true
  mesh.receiveShadow = true
  return mesh
}

// Περίγραμμα από σημεία. Με smooth ενώνονται με καμπύλη αντί για ευθείες.
function turned(points, smooth = false) {
  let outline = points.map(([radius, height]) => new Vector2(radius, height))
  if (smooth) outline = new SplineCurve(outline).getPoints(40)
  return new LatheGeometry(outline, 64)
}

const black = new MeshStandardMaterial({ color: '#191715', roughness: 0.45 })

/*
  Κεχριμπαρένιο γυαλί: ημιδιάφανο υλικό με γυαλιστερή επιφάνεια (clearcoat).
  Υπάρχει και "αληθινό" γυαλί (transmission), αλλά ζωγραφίζει τη σκηνή δύο φορές
  και σε απλή κάρτα γραφικών κολλούσε η κίνηση.
*/
export function amberGlass() {
  return new MeshPhysicalMaterial({
    color: '#8f3f07',
    roughness: 0.08,
    transparent: true,
    opacity: 0.8,
    clearcoat: 1,
  })
}

const liquid = new MeshStandardMaterial({ color: '#421502', roughness: 0.3 })

// Μπουκάλι σε όποια ακτίνα και ύψος θέλουμε, με υγρό μέσα και μαύρο καπάκι.
export function bottle(glass, radius, height) {
  const group = new Group()
  const neck = radius * 0.42
  // Το υγρό γεμίζει το μπουκάλι κάτι παραπάνω από τη μέση και φαίνεται μέσα από το γυαλί.
  const fill = part(new CylinderGeometry(radius * 0.9, radius * 0.86, height * 0.5, 48), liquid, height * 0.29)
  fill.castShadow = false
  group.add(
    fill,
    part(
      turned([
        [0, 0],
        [radius * 0.9, 0],
        [radius, radius * 0.1],
        [radius, height * 0.7],
        [radius * 0.94, height * 0.77],
        [radius * 0.72, height * 0.84],
        [neck * 1.12, height * 0.89],
        [neck, height * 0.92],
        [neck, height],
      ]),
      glass,
    ),
    part(new CylinderGeometry(neck * 1.22, neck * 1.22, height * 0.14, 40), black, height * 1.02),
  )
  return group
}

// Ο ορός νιασιναμίδης (B3): μπουκαλάκι με σταγονόμετρο.
export function serum(glass) {
  const group = new Group()
  const radius = 0.47
  const body = bottle(glass, radius, 1.4)

  // Το σταγονόμετρο: η λαστιχένια φούσκα πάνω από το καπάκι.
  const bulb = part(
    turned(
      [
        [0.15, 0],
        [0.16, 0.12],
        [0.13, 0.3],
        [0.12, 0.42],
        [0.06, 0.5],
        [0, 0.51],
      ],
      true,
    ),
    new MeshStandardMaterial({ color: '#23201d', roughness: 0.75 }),
    1.5,
  )

  // Η ετικέτα είναι κομμάτι κυλίνδρου, ελάχιστα πιο έξω από το γυαλί.
  // Οι δύο τελευταίοι αριθμοί: από ποια γωνία ξεκινά και πόσο τυλίγεται.
  const label = part(
    new CylinderGeometry(radius + 0.006, radius + 0.006, 0.6, 48, 1, true, -1.05, 2.1),
    new MeshStandardMaterial({ map: paperLabel(1024, 640, 'B3', 270, 'νιασιναμίδη', 116), roughness: 0.8 }),
    0.5,
  )
  label.castShadow = false
  group.add(body, bulb, label)
  return group
}

/*
  Το σωληνάριο του αντηλιακού. Κάτω είναι στρογγυλό και πάνω πλακέ, και τέτοιο
  έτοιμο σχήμα δεν υπάρχει. Το χτίζουμε μόνοι μας, δαχτυλίδι δαχτυλίδι:
  κάθε δαχτυλίδι είναι μια έλλειψη, όλο και πιο πλατιά και πιο λεπτή.
*/
function tubeGeometry(height) {
  const around = 72
  const rings = 40
  const positions = []
  const uvs = []
  const faces = []

  for (let ring = 0; ring <= rings; ring++) {
    const v = ring / rings // 0 = κάτω, 1 = πάνω
    const flat = MathUtils.smoothstep(v, 0, 0.94)
    const shoulder = MathUtils.lerp(0.82, 1, MathUtils.smoothstep(v, 0, 0.05))
    const halfWidth = MathUtils.lerp(0.46, 0.58, v) * shoulder
    const halfDepth = MathUtils.lerp(0.44, 0.022, flat) * shoulder
    for (let i = 0; i <= around; i++) {
      const u = i / around
      const angle = u * Math.PI * 2
      positions.push(-Math.cos(angle) * halfWidth, v * height, Math.sin(angle) * halfDepth)
      uvs.push(u, v) // ποιο σημείο της ζωγραφιάς πέφτει εδώ
    }
  }

  // Ενώνουμε τα σημεία ανά τρία. Κάθε τετραγωνάκι είναι δύο τρίγωνα.
  for (let ring = 0; ring < rings; ring++) {
    for (let i = 0; i < around; i++) {
      const a = ring * (around + 1) + i
      const b = a + around + 1
      faces.push(a, a + 1, b, b, a + 1, b + 1)
    }
  }

  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3))
  geometry.setAttribute('uv', new Float32BufferAttribute(uvs, 2))
  geometry.setIndex(faces)
  geometry.computeVertexNormals() // προς τα πού κοιτά κάθε σημείο, για να φωτίζεται σωστά
  return geometry
}

export function sunscreen() {
  const group = new Group()
  group.add(
    part(
      new CylinderGeometry(0.385, 0.4, 0.3, 64),
      new MeshPhysicalMaterial({ color: '#f28c28', roughness: 0.35, clearcoat: 0.4 }),
      0.15,
    ),
    // Σχεδόν ματ υλικό, γιατί η γυαλάδα έσβηνε γράμματα από το τύπωμα.
    part(tubeGeometry(1.6), new MeshStandardMaterial({ map: tubePrint(), roughness: 0.6 }), 0.3),
  )
  return group
}

// Το βαζάκι με την κρέμα φραγμού.
export function cream() {
  const group = new Group()
  const label = part(
    new CylinderGeometry(0.766, 0.766, 0.42, 64, 1, true, -0.95, 1.9),
    new MeshStandardMaterial({
      map: paperLabel(1400, 400, 'Κρέμα φραγμού', 138, 'οξείδιο ψευδαργύρου', 88),
      roughness: 0.8,
    }),
    0.3,
  )
  label.castShadow = false
  group.add(
    part(
      turned([
        [0, 0],
        [0.7, 0],
        [0.76, 0.05],
        [0.76, 0.6],
        [0, 0.6],
      ]),
      new MeshPhysicalMaterial({ color: '#eef3f5', roughness: 0.3, clearcoat: 0.5 }),
    ),
    part(
      turned([
        [0, 0],
        [0.8, 0],
        [0.82, 0.03],
        [0.82, 0.2],
        [0.78, 0.25],
        [0, 0.26],
      ]),
      new MeshPhysicalMaterial({ color: '#79b8dc', roughness: 0.32, clearcoat: 0.6 }),
      0.58,
    ),
    label,
  )
  return group
}

// Το παπάκι του μπάνιου: σφαίρες που τις τεντώνουμε με το scale.
export function duck() {
  const group = new Group()
  const yellow = new MeshPhysicalMaterial({ color: '#ffc928', roughness: 0.32, clearcoat: 0.5 })
  const ball = new SphereGeometry(1, 40, 28)

  const body = part(ball, yellow, 0.24)
  body.scale.set(0.38, 0.26, 0.29)
  const tail = part(ball, yellow, 0.39)
  tail.scale.set(0.14, 0.09, 0.12)
  tail.position.x = 0.32
  tail.rotation.z = 0.7
  const head = part(ball, yellow, 0.6)
  head.scale.setScalar(0.21)
  head.position.x = -0.17
  const beak = part(ball, new MeshStandardMaterial({ color: '#ee6f1d', roughness: 0.45 }), 0.57)
  beak.scale.set(0.13, 0.04, 0.09)
  beak.position.x = -0.39
  group.add(body, tail, head, beak)

  // Δύο μάτια, ένα σε κάθε πλευρά του κεφαλιού.
  for (const side of [-1, 1]) {
    const eye = part(ball, black)
    eye.scale.setScalar(0.03)
    eye.position.set(-0.29, 0.66, side * 0.145)
    group.add(eye)
  }
  return group
}

// Στοίβα από διπλωμένες πετσέτες.
export function towels() {
  const group = new Group()
  const colors = ['#f3efe6', '#e9b7b2', '#f3efe6']
  colors.forEach((color, index) => {
    const towel = part(
      new RoundedBoxGeometry(1.15, 0.22, 0.8, 6, 0.1),
      new MeshStandardMaterial({ color, roughness: 1 }),
      0.11 + index * 0.215,
    )
    towel.rotation.y = (index - 1) * 0.05 // λίγο στραβά, για να φαίνονται αληθινές
    group.add(towel)
  })
  return group
}
