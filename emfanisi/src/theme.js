/*
  theme.js: το κουμπί για φωτεινό/σκοτεινό θέμα.
  Είναι σε δικό του αρχείο, γιατί το χρησιμοποιούν και η αρχική και οι οδηγοί.
*/
const root = document.documentElement
document.querySelector('.theme').addEventListener('click', () => {
  // ?? σημαίνει: αν δεν υπάρχει τιμή αριστερά, πάρε τη δεξιά.
  const now = root.dataset.theme ?? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
  root.dataset.theme = now === 'dark' ? 'light' : 'dark'
  try {
    localStorage.setItem('theme', root.dataset.theme)
  } catch {
    // Σε ιδιωτική περιήγηση ίσως δεν επιτρέπεται αποθήκευση. Το θέμα αλλάζει έτσι κι αλλιώς.
  }
})
