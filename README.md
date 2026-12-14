# Ράφι

Οδηγοί περιποίησης από βοηθό φαρμακείου, στα ελληνικά. Στατικό site: έτοιμες σελίδες HTML, χωρίς βάση δεδομένων.
Φιλοξενείται δωρεάν στο Cloudflare Pages: <https://rafi-82r.pages.dev>

## Πώς το βλέπεις στον υπολογιστή σου

Θέλει μόνο Python. Μέσα στον φάκελο του site:

```
python build.py
python -m http.server 8000
```

Μετά άνοιξε το <http://localhost:8000>. Σταματά με Ctrl+C.

## Πώς κάνεις μια αλλαγή

| Τι θέλεις να αλλάξεις | Πού | Μετά τρέχεις |
| --- | --- | --- |
| Κείμενα, οδηγούς, κατηγορίες | `content.json` | `python build.py` |
| Τη δομή μιας σελίδας | `build.py` | `python build.py` |
| Χρώματα, μεγέθη, κίνηση, 3D | `emfanisi/src/` | `npm run build` μέσα στο `emfanisi` |

Την πρώτη φορά, πριν από το `npm run build`, τρέξε μία φορά `npm install` μέσα στον φάκελο `emfanisi`. Θέλει Node.js.

Κάθε αλλαγή πάει σε δικό της branch και γίνεται Pull Request. **Ποτέ push στο main**, γιατί ό,τι μπαίνει εκεί δημοσιεύεται αμέσως.
Μην αλλάζεις με το χέρι τα HTML ή τον φάκελο `assets`: ξαναγράφονται αυτόματα.

## Με ποια σειρά διαβάζεις τον κώδικα

1. `content.json`: τα κείμενα. Δες πρώτα έναν οδηγό, στο `guides`.
2. `build.py`: πώς τα κείμενα γίνονται σελίδες. Έχει επτά αριθμημένα μέρη.
3. `niasinamidi/index.html`: το αποτέλεσμα. Βρες μέσα του τα κείμενα που είδες στο `content.json`.
4. `emfanisi/src/style.css`: τα χρώματα και η κοινή εμφάνιση.
5. `emfanisi/src/odigos.css` και `katigoria.css`: ό,τι έχουν παραπάνω οι οδηγοί και οι κατηγορίες.
6. `emfanisi/src/theme.js`: το κουμπί για φωτεινό και σκοτεινό θέμα. Το πιο μικρό, καλή αρχή για JavaScript.
7. `emfanisi/src/main.js`: τι γίνεται στην αρχική όταν σκρολάρεις.
8. `emfanisi/src/skini/`: το 3D ράφι. Πρώτα `textures.js` (ετικέτες), μετά `products.js` (προϊόντα), τελευταίο `stage.js` (φώτα, κάμερα, κίνηση).

## Τι είναι το κάθε αρχείο

| Αρχείο ή φάκελος | Τι είναι |
| --- | --- |
| `content.json` | Όλα τα κείμενα, οι οδηγοί, οι κατηγορίες και οι διακόπτες `public` και `affiliate_enabled`. |
| `build.py` | Φτιάχνει όλες τις σελίδες. |
| `AGENT.md` | Οδηγίες για τον εβδομαδιαίο agent που γράφει πρόχειρα. |
| `emfanisi/` | Ο κώδικας της εμφάνισης, με σχόλια. Αυτόν διαβάζεις και αλλάζεις. |
| `assets/` | Η ίδια εμφάνιση, έτοιμη και συμπιεσμένη για τον browser. Βγαίνει από το `emfanisi`. |
| `rafia/` | Οι εικόνες των ραφιών. `<κατηγορία>.webp` η ουδέτερη, `<οδηγός>.webp` η ειδική. Όσες λένε `-kentro` έχουν το προϊόν στη μέση, για κινητό. |
| `index.html`, `404.html`, `cookies/`, `kategoria/` και ένας φάκελος για κάθε οδηγό | Οι έτοιμες σελίδες. Τις γράφει το `build.py`. |
| `_headers` | Ρυθμίσεις προστασίας για το Cloudflare. Το γράφει το `build.py`, που εξηγεί και τι κάνει η καθεμία. |
| `sitemap.xml`, `robots.txt`, `feed.xml` | Για τις μηχανές αναζήτησης και το RSS. |
| `og.png`, `tools/make_og.py` | Η εικόνα που φαίνεται όταν κάποιος στέλνει το link, και το πρόγραμμα που τη φτιάχνει (θέλει Pillow). |
| `googleabe9a32802cca23a.html` | Απόδειξη στη Google ότι το site είναι δικό μας. Δεν σβήνεται. |

Ρύθμιση στο Cloudflare Pages: χωρίς build command, output directory `/`.

## Τι χρησιμοποιεί από άλλους

- [Three.js](https://threejs.org) για το 3D (άδεια MIT, © three.js authors)
- [Commissioner](https://fonts.google.com/specimen/Commissioner), η γραμματοσειρά (SIL Open Font License). Φορτώνει από το δικό μας site, όχι από τη Google.

Τα πλήρη κείμενα των αδειών είναι στο `emfanisi/ADEIES.txt`.
