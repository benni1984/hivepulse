import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InvoicingContentFr({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  void Screenshot;
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Ce qu’est l’espace factures</h2>
        <p>Sous <strong>Tableau de bord → Factures</strong>, vous établissez des factures et des avoirs pour le magasin, le marché, le restaurant ou la coopérative à qui vous vendez, et vous les téléchargez au format <strong>Factur-X</strong> : un PDF lisible qui contient la facture électronique (XML EN 16931). Le PDF est toujours en français.</p>
        <p>Il n’existe que sur le site, volontairement : une facture se fait au bureau, pas devant la ruche. Les apps n’ont pas d’écran de facturation. Pour l’instant, il vaut pour la France uniquement et ne constitue pas un conseil fiscal ou juridique.</p>
        <p><strong>HivePulse produit le fichier, il ne l’envoie pas.</strong> Ce n’est pas une plateforme agréée de facturation électronique. Vous déposez le PDF sur votre propre plateforme ou vous le remettez à votre comptable. L’entrée <strong>Facture électronique</strong> du menu explique ce qui change en France et ce qu’il faut regarder chez une plateforme.</p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">À régler une fois</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Remplir l’onglet Entreprise</strong>
              <p>Le nom, l’adresse et le SIRET sont requis avant la première facture ; le numéro de TVA, les coordonnées bancaires, un logo et les couleurs sont facultatifs. Si vous ne facturez pas de TVA (franchise en base), cochez la case : tous les prix sont pris tels quels. Vous choisissez aussi ici la numérotation : préfixe, reprise chaque année ou suite continue, nombre de chiffres et, si vous avez déjà émis des factures ailleurs, le premier numéro. Dès qu’une facture existe pour l’année, le format reste jusqu’à l’année suivante. Modifier ces informations plus tard ne change jamais les factures déjà établies.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Ajouter des clients</strong>
              <p>Sous <strong>Clients</strong>, gardez les magasins et coopératives que vous facturez souvent. Vous pouvez aussi saisir un client directement dans la facture et cocher la case pour l’enregistrer.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Ajouter des produits</strong>
              <p>Sous <strong>Produits</strong>, enregistrez ce que vous vendez, par exemple du miel par taille de pot, de la cire, des essaims ou de la pollinisation, avec l’unité, le taux de TVA et le prix. Saisissez le prix HT ou TTC, l’autre est calculé.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Établir une facture</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Choisir Nouvelle facture</strong>
              <p>Choisissez un client enregistré ou appuyez sur <strong>Nouveau client</strong> pour le saisir, puis indiquez les dates. La date de livraison est par défaut celle de la facture, l’échéance suit votre délai de paiement.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Ajouter les lignes</strong>
              <p>Vos produits enregistrés sont listés : saisissez une quantité pour chacun de ceux que vous vendez. Pour le reste, appuyez sur <strong>Saisir un nouveau produit</strong> et saisissez la ligne avec quantité, unité, taux de TVA et prix. La TVA est calculée par taux sur la somme des lignes, pour que les totaux ne dérivent pas d’un centime. Vous saisissez vous-même le taux ; il doit être accepté par les règles françaises de facturation électronique. Une ligne à 0 % demande le motif de l’exonération. Les numéros suivent les dates : une facture ne peut pas être datée avant la dernière, ni dans le futur.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Vérifier l’aperçu, puis créer</strong>
              <p>L’aperçu montre vos informations et se met à jour pendant la saisie. Une fois créée, la facture reçoit le numéro suivant de l’année, par exemple FA-2026-0001.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>La télécharger</strong>
              <p>Ouvrez la facture et téléchargez le PDF (Factur-X) ou le XML seul.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Corriger une erreur</h2>
        <p>Une facture émise <strong>n’est jamais modifiée ni supprimée</strong>, et une seule suite de numéros sert aux factures et aux avoirs ensemble. Une erreur se corrige par un avoir, numéroté AV-… .</p>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Ouvrir la facture</strong>
              <p>Sur la page de la facture, sous Avoir, indiquez le motif.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Choisir ce qui est repris</strong>
              <p>Sélectionnez les lignes et les quantités. Un avoir ne peut jamais reprendre plus que ce qui reste de la facture.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Créer l’avoir</strong>
              <p>Établissez ensuite, si besoin, une nouvelle facture correcte.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Garder une copie</h2>
        <p>HivePulse n’est pas une archive certifiée, et la durée légale de conservation (en général dix ans en France) vous incombe. En bas de l’onglet Factures, vous téléchargez <strong>tout en ZIP</strong> : chaque facture et chaque avoir en PDF Factur-X et en XML, plus un fichier qui permet de tout restaurer, même dans un autre compte. L’import n’ajoute que ce qui manque.</p>
        <p>Supprimer votre compte supprime aussi les factures ; l’app vous demande d’abord de les sauvegarder.</p>
      </section>
    </>
  );
}
