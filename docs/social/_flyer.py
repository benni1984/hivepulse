"""Builds the A5 French flyer's HTML with the QR code inlined. Then run _flyer.mjs with the
same variant.

    python docs/social/_flyer.py [variant]   variant: hornets (default) | community | moves

Each variant differs only in the picture inside the phone mockup; everything else is one text.
"""
import io, sys, qrcode, qrcode.image.svg
from pathlib import Path

ARG = sys.argv[1] if len(sys.argv) > 1 else "hornets"
#: "<variant>-a4" puts two of the same A5 flyer side by side on one A4 landscape sheet, with a
#: cut line down the middle -- one sheet, one cut, two flyers.
A4 = ARG.endswith("-a4")
VARIANT = ARG[:-3] if A4 else ARG
STEM = "flyer-testphase-fr" if VARIANT == "hornets" else f"flyer-testphase-fr-{VARIANT}"
if A4:
    STEM += "-a4"

URL = "https://hivepulse.multihead.de/fr/beta"
img = qrcode.make(URL, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=0,
                  error_correction=qrcode.constants.ERROR_CORRECT_M)
buf = io.BytesIO(); img.save(buf)
qr = buf.getvalue().decode()
qr = qr[qr.index("<svg"):]
import base64
SHOT = base64.b64encode(Path(__file__).with_name(f"_shot-map-{VARIANT}.png").read_bytes()).decode()

HEX = ('<svg width="40" height="40" viewBox="0 0 44 44"><polygon points="22,2 39.12,12 39.12,32 22,42 4.88,32 4.88,12" fill="#f59e0b"/>'
       '<polygon points="22,11 26.76,13.75 26.76,19.25 22,22 17.24,19.25 17.24,13.75" fill="rgba(255,255,255,.2)" stroke="#fff" stroke-width="1.2" stroke-linejoin="round"/>'
       '<polygon points="17.24,19.25 22,22 22,27.5 17.24,30.25 12.48,27.5 12.48,22" fill="rgba(255,255,255,.2)" stroke="#fff" stroke-width="1.2" stroke-linejoin="round"/>'
       '<polygon points="26.76,19.25 31.52,22 31.52,27.5 26.76,30.25 22,27.5 22,22" fill="rgba(255,255,255,.2)" stroke="#fff" stroke-width="1.2" stroke-linejoin="round"/></svg>')

PAGE = "297mm 210mm" if A4 else "148mm 210mm"
CARD_OPEN = '<div class="card">'
CARD_CLOSE = "</div>"

html = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>HivePulse, phase de test</title>
<style>
@import url("https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700;800&display=swap");
@page {{ size: {PAGE}; margin: 0 }}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{margin:0;display:flex;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.card{{width:148mm;height:210mm;flex:none;font-family:"DM Sans","Segoe UI",sans-serif;color:#1c1917;background:#fafaf9;position:relative;overflow:hidden}}
.cut{{position:absolute;top:0;bottom:0;left:148mm;width:0;border-left:.2mm dashed #a8a29e;z-index:9}}
.top{{background:#0f2d1c;color:#fafaf9;padding:6mm 10mm 5mm}}
.brand{{display:flex;align-items:center;gap:3mm;font-size:5.4mm;font-weight:700}}
.brand b{{color:#f59e0b}}
.brand small{{margin-left:auto;font-size:2.7mm;font-weight:500;color:#d6d3d1}}
h1{{font-size:8mm;line-height:1.05;font-weight:800;letter-spacing:-.25mm;margin-top:3mm}}
h1 em{{font-style:normal;color:#f59e0b}}
.lead{{font-size:3.1mm;line-height:1.35;color:#e7e5e4;margin-top:2mm}}
.new{{margin-top:2.2mm;background:#f59e0b;color:#1c1917;border-radius:1.8mm;padding:1.5mm 3mm;font-size:2.75mm;line-height:1.3;font-weight:500}}
.new b{{font-weight:800}}
.new i{{font-style:normal;display:inline-block;background:#1c1917;color:#f59e0b;border-radius:1mm;padding:.3mm 1.4mm;font-size:2.3mm;font-weight:800;letter-spacing:.3mm;text-transform:uppercase;margin-right:1.6mm}}
.body{{padding:3.2mm 10mm 0}}
h2{{font-size:3.1mm;letter-spacing:.35mm;text-transform:uppercase;color:#d97706;font-weight:800;margin-bottom:2.4mm}}
.feat{{display:flex;gap:4mm;align-items:flex-start}}
.feat ul{{flex:1}}
.phone{{flex:none;width:35.5mm;border:1.2mm solid #1c1917;border-radius:4.5mm;overflow:hidden;background:#1c1917;box-shadow:0 1mm 3mm rgba(0,0,0,.25);margin-top:-1mm}}
.phone img{{display:block;width:100%;height:auto}}
.phone+small{{display:none}}
ul{{list-style:none;display:grid;grid-template-columns:1fr;gap:0.85mm}}
li{{font-size:2.78mm;line-height:1.2;padding-left:4.2mm;position:relative}}
li:before{{content:"";position:absolute;left:0;top:1.2mm;width:2mm;height:2mm;background:#f59e0b;clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)}}
li b{{font-weight:700}}
.steps{{margin-top:2.8mm;display:flex;gap:4mm;align-items:stretch}}
.how{{flex:1}}
ol{{list-style:none;counter-reset:s}}
ol li{{counter-increment:s;padding-left:7mm;margin-bottom:1.2mm;font-size:3mm;line-height:1.28}}
ol li:before{{content:counter(s);clip-path:none;width:5mm;height:5mm;top:-.2mm;background:#f59e0b;color:#fff;border-radius:50%;font-weight:800;font-size:3mm;display:flex;align-items:center;justify-content:center}}
.qr{{width:34mm;flex:none;background:#fff;border:.3mm solid #e7e5e4;border-radius:3mm;padding:3mm;text-align:center}}
.qr svg{{width:100%;height:auto;display:block}}
.qr p{{font-size:1.85mm;font-weight:700;margin-top:1.8mm;line-height:1.25;white-space:nowrap;text-align:center}}
.qr span{{display:block;font-size:2.3mm;color:#78716c;font-weight:500;margin-top:.6mm}}
.ask{{margin-top:2.2mm;background:#fef3c7;border-radius:2.5mm;padding:2.2mm 4mm;font-size:2.7mm;line-height:1.28}}
.ask b{{color:#92400e}}
.foot{{position:absolute;left:0;right:0;bottom:0;background:#0f2d1c;color:#d6d3d1;font-size:2.8mm;padding:4mm 10mm;display:flex;justify-content:space-between;gap:4mm;line-height:1.3}}
.foot b{{color:#f59e0b}}
</style>
<body>
{CARD_OPEN}<div class="top">
  <div class="brand">{HEX}<span>Hive<b>Pulse</b></span><small>iPhone · Android · web</small></div>
  <h1>Testez HivePulse<br><em>avant tout le monde</em></h1>
  <p class="lead">Le carnet de ruches libre et gratuit : on scanne le QR code de la ruche, on note la visite, même sans réseau au rucher. Nous cherchons des apiculteurs pour la phase de test.</p>
  <p class="new"><i>Nouveau</i><b>Facturation électronique</b> : vos factures de miel au format <b>Factur-X</b>, avec les mentions obligatoires françaises — prêt pour l’obligation de 2026/2027. Gratuit, guide inclus.</p>
</div>
<div class="body">
  <h2>Ce que fait l’application</h2>
  <div class="feat"><ul>
    <li><b>Scan du QR code</b> : la ruche s’ouvre ; planches à imprimer en PDF.</li>
    <li><b>Visites</b> : couvain, varroa, humeur, reine, notes. Gros boutons pour les gants.</li>
    <li><b>Sans réseau</b> : tout est envoyé au retour du signal.</li>
    <li><b>Traitements et rappels</b> : planifiés, jamais oubliés.</li>
    <li><b>Année apicole</b> : quoi faire et quand, selon votre lieu.</li>
    <li><b>Statistiques</b> par ruche et par rucher, export des données.</li>
    <li><b>Factures et avoirs</b> : PDF Factur-X et XML à déposer sur votre plateforme agréée.</li>
    <li><b>Déplacer des ruches</b> : historique et carte des trajets.</li>
    <li><b>Partager un rucher</b> avec un autre apiculteur (supporter).</li>
    <li><b>Frelon asiatique</b> : pièges, captures, carte commune.</li>
    <li><b>Communauté</b> et 5 langues (fr, de, en, es, pl).</li>
  </ul>
  <div class="phone"><img src="data:image/png;base64,{SHOT}" alt=""></div></div>

  <div class="steps">
    <div class="how">
      <h2>Participer au test, en 3 étapes</h2>
      <ol>
        <li><b>Rejoignez le groupe de testeurs</b> avec le compte Google de votre téléphone (scannez le QR code). Accès immédiat.</li>
        <li><b>Ouvrez le lien du test</b> (même page), touchez « Devenir testeur » et installez l’application. Quelques minutes après avoir rejoint le groupe.</li>
        <li><b>Restez 14 jours</b> et ouvrez l’app tous les deux ou trois jours.</li>
      </ol>
    </div>
    <div class="qr">{qr}<p>hivepulse.multihead.de/fr/beta<span>Scannez, tout y est</span></p></div>
  </div>

  <div class="ask"><b>Pourquoi 14 jours ?</b> Google exige 12 testeurs pendant 14 jours d’affilée avant de publier. Quitter plus tôt remet le compteur à zéro pour tous. iPhone : TestFlight, même page.</div>
</div>
<div class="foot">
  <span><b>Gratuit</b> jusqu’à 10 ruches, sans publicité. Vos ruchers restent privés.</span>
  <span>Une question ? <b>hivepulse@multihead.de</b></span>
</div>
{CARD_CLOSE}</body></html>"""
if A4:
    start = html.index('<div class="card">')
    end = html.index("</body></html>")
    card = html[start:end]
    html = html[:start] + card + card + '<div class="cut"></div>' + html[end:]

Path(__file__).with_name(STEM + ".html").write_text(html, encoding="utf-8")
print("ok", STEM)
