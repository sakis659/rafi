/*
  vite.config.js: παίρνει τον κώδικα του φακέλου src/ και γράφει τα έτοιμα αρχεία στο ../assets/.

  Τα έτοιμα αρχεία μπαίνουν στο GitHub. Έτσι το build.py και το Cloudflare δεν χρειάζονται
  Node.js. Το Vite τρέχει μόνο όταν αλλάζει η εμφάνιση.
*/
import { defineConfig } from 'vite'

export default defineConfig({
  base: './', // τα αρχεία βρίσκουν το ένα το άλλο στον ίδιο φάκελο
  publicDir: false,
  build: {
    outDir: '../assets',
    emptyOutDir: true, // σβήνει τα παλιά πριν γράψει τα νέα
    rolldownOptions: {
      input: ['src/main.js', 'src/theme.js', 'src/style.css', 'src/odigos.css', 'src/katigoria.css'],
      output: {
        // Σταθερά ονόματα, για να τα ξέρει το build.py.
        entryFileNames: '[name].js',
        chunkFileNames: '[name].js',
        assetFileNames: '[name][extname]',
      },
    },
  },
})
