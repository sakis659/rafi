/*
  main.js: συνδέει τη σελίδα με το 3D ράφι.

  1. Υπολογίζει σε ποιο βήμα είμαστε, από το πόσο έχει σκρολάρει ο επισκέπτης.
  2. Φορτώνει το 3D αφού εμφανιστεί η σελίδα, για να ανοίγει γρήγορα.
*/

import './theme.js' // το κουμπί για φωτεινό/σκοτεινό θέμα

/* ----- 1. Σκρολάρισμα ----- */
const HEADER = 64 // το ύψος του μενού, ίδιο με το style.css
const steps = [...document.querySelectorAll('.step')]
const panels = steps.map((step) => step.querySelector('.panel'))
const backdrop = document.querySelector('.backdrop')
let stage = null // γεμίζει όταν φορτώσει το 3D

// Κρατά έναν αριθμό ανάμεσα στο 0 και στο 1.
const clamp = (value) => Math.min(1, Math.max(0, value))
// Κάνει μια ευθεία διαδρομή 0 έως 1 να ξεκινά και να σταματά απαλά.
const smooth = (t) => t * t * (3 - 2 * t)

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches

function onScroll() {
  const view = backdrop.clientHeight
  const boxes = steps.map((step) => step.getBoundingClientRect())

  // Πόσο έχει προχωρήσει η αλλαγή προς κάθε βήμα: 0 = δεν άρχισε, 1 = τελείωσε.
  // Το πρώτο βήμα είναι πάντα 1, γιατί η σελίδα ξεκινά από αυτό.
  const arrived = boxes.map((box, index) => {
    if (index === 0) return 1
    // Πόσο σκρολάρισμα κρατά η αλλαγή. Το ορίζει το --change στο style.css.
    const change = boxes[index - 1].bottom - box.top - view
    return clamp((HEADER - box.top) / change)
  })

  panels.forEach((panel, index) => {
    // Πρώτα σβήνει το παλιό κείμενο (10% έως 42%) και αμέσως μετά ανάβει το νέο (42% έως 72%).
    // Δεν φαίνονται ποτέ μαζί, αλλά ούτε μένει άδειος ο τοίχος.
    const fadeIn = index === 0 ? 1 : clamp((arrived[index] - 0.42) / 0.3)
    const fadeOut = 1 - clamp(((arrived[index + 1] ?? 0) - 0.1) / 0.32)
    const visible = Math.min(fadeIn, fadeOut)
    panel.style.opacity = visible
    // Μια μικρή κίνηση προς τα πάνω, για να δένει με το ράφι που ανεβαίνει.
    panel.style.transform = calm ? '' : `translateY(${(1 - fadeIn) * 18 - (1 - fadeOut) * 18}px)`
    panel.classList.toggle('away', visible < 0.5)
  })

  // Η θέση της κάμερας: 0 = όλα τα ράφια, 1 = πρώτος οδηγός, 2 = δεύτερος, 3 = τρίτος.
  const position = arrived.slice(1).reduce((sum, value) => sum + smooth(value), 0)

  // Από τον δεύτερο οδηγό και μετά υπάρχουν ράφια από πάνω, που στο κινητό πέφτουν πίσω
  // από το κείμενο. Ανεβάζουμε τη σκιά που τα κρύβει (δες .backdrop::after στο style.css),
  // και είναι πλήρης πριν ανάψει το νέο κείμενο.
  backdrop.style.setProperty('--shade', clamp((position - 1) * 2.6))

  // ?. σημαίνει: κάλεσέ το μόνο αν υπάρχει.
  stage?.setStep(position)
}

// Με το πλήκτρο Tab μπορεί κανείς να φτάσει σε κουμπί που είναι ακόμα σβηστό.
// Τότε πηγαίνουμε τη σελίδα στο ράφι του, για να το δει.
steps.forEach((step, index) =>
  step.addEventListener('focusin', () => {
    if (!panels[index].classList.contains('away')) return
    // Ο browser κάνει κι αυτός ένα δικό του μικρό σκρολάρισμα. Περιμένουμε να ξεκινήσει
    // εκείνο πρώτα, ώστε να ισχύσει τελικά το δικό μας.
    setTimeout(() => step.scrollIntoView(), 50)
  }),
)

addEventListener('scroll', onScroll, { passive: true })
addEventListener('resize', onScroll)
onScroll()

/* ----- 2. Το 3D ----- */
async function start() {
  try {
    // import(): κατεβάζει το αρχείο μόνο τώρα, όχι μαζί με την υπόλοιπη σελίδα.
    const [{ createStage }, { loadFont }] = await Promise.all([
      import('./skini/stage.js'),
      import('./skini/textures.js'),
    ])
    await loadFont()

    const linkOf = (name) => document.querySelector(`[data-product="${name}"] .button`)
    const canvas = backdrop.querySelector('canvas')
    stage = createStage(canvas, {
      still: matchMedia('(prefers-reduced-motion: reduce)').matches,
      onOpen: (name) => location.assign(linkOf(name).href),
      onHover: (found) => {
        canvas.style.cursor = found ? 'pointer' : ''
      },
    })

    // Όταν το ποντίκι ή το Tab πάει στο κουμπί, ξεχωρίζει και το προϊόν στο ράφι.
    for (const step of steps.filter((item) => item.dataset.product)) {
      const name = step.dataset.product
      const link = linkOf(name)
      for (const type of ['pointerenter', 'focus']) link.addEventListener(type, () => stage.highlight(name))
      for (const type of ['pointerleave', 'blur']) link.addEventListener(type, () => stage.highlight(null))
      link.addEventListener('click', (event) => {
        // Με Ctrl, Shift ή Alt αφήνουμε τον browser να κάνει ό,τι ξέρει, π.χ. νέα καρτέλα.
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
        event.preventDefault()
        stage.open(name)
      })
    }

    // Όταν ο επισκέπτης γυρίζει πίσω από έναν οδηγό, το προϊόν ξαναμπαίνει στο ράφι.
    addEventListener('pageshow', () => stage.reset())
    onScroll()
    backdrop.classList.add('ready')
  } catch (error) {
    // Χωρίς 3D μένει η στατική εικόνα, και όλα τα κείμενα και τα links δουλεύουν.
    console.warn('Το 3D ράφι δεν φόρτωσε:', error)
  }
}

start()
