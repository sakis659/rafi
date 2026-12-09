# Ράφι

Οδηγοί περιποίησης από βοηθό φαρμακείου (ελληνικά, έτοιμο για περισσότερες γλώσσες). Στατικό site, φιλοξενείται δωρεάν στο Cloudflare Pages.

- `content.json`: όλα τα κείμενα, οι κατηγορίες, οι οδηγοί και οι σημαίες `public` / `affiliate_enabled`
- `build.py`: όλος ο σχεδιασμός· φτιάχνει την αρχική, `/<slug>/`, `/kategoria/<slug>/`, `404.html`, `sitemap.xml`, `robots.txt`, `feed.xml`
- `AGENT.md`: οδηγίες για τον εβδομαδιαίο agent
- `tools/make_og.py`: φτιάχνει την εικόνα κοινοποίησης `og.png` (μόνο αν αλλάξει το όνομα· θέλει Pillow)

Για αλλαγές: διορθώνεις το `content.json` και τρέχεις `python3 build.py`. Μετά commit σε branch και Pull Request. **Ποτέ push στο main.**

Cloudflare Pages: χωρίς build command, output directory `/` (τα HTML είναι ήδη στο repo).

Γραμματοσειρά: [Commissioner](https://fonts.google.com/specimen/Commissioner) (SIL Open Font License), από Google Fonts.
