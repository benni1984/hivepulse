import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InspectionsContent({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Qu'est-ce qu'une visite ?</h2>
        <p>
          Une visite est une visite unique à une ruche. Chaque fois que vous ouvrez une ruche, vous enregistrez
          vos observations sous forme de fiche de visite : indicateurs de santé, données de population, statut de la reine,
          et tout traitement ou alimentation effectué. Au fil du temps, ces fiches dressent un tableau de
          la santé de la colonie que les graphiques et analyses de tendances peuvent révéler.
        </p>
        <Screenshot src="/docs/screenshots/android-inspection-form.png" caption="Formulaire de visite ouvert sur une ruche, montrant toutes les sections" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Enregistrer une visite</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Ouvrir la ruche</strong>
              <p>Naviguez vers l'écran de détail de la ruche — via la liste des ruchers ou en scannant le QR code sur la ruche.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Appuyer sur Nouvelle visite</strong>
              <p>Le formulaire de visite s'ouvre. La date est par défaut aujourd'hui mais peut être modifiée (pour les visites passées).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Remplir vos observations</strong>
              <p>Seule la date est obligatoire. Tous les autres champs sont optionnels — notez ce que vous avez vérifié et laissez le reste.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Enregistrer</strong>
              <p>La visite est ajoutée à l'historique de la ruche et contribue immédiatement aux graphiques de tendances.</p>
            </div>
          </li>
        </ol>
        <Screenshot src="/docs/screenshots/android-inspection-form-bottom.png" caption="Le bas de la visite — poids, notes et le bouton Enregistrer" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Regarder en arrière en saisissant</h2>
        <p>
          Les deux applications (iPhone et Android) vous montrent la ruche avant que vous ne commenciez. Sous les détails de la ruche se trouve la carte <strong>Dernière visite</strong> : la date, si vous avez vu la reine, et les notes que vous avez écrites. Touchez-la pour lire toute la visite.
        </p>
        <p>
          Quand vous commencez une nouvelle visite, le formulaire a deux pages : <strong>Cette visite</strong> et <strong>Visites précédentes</strong>. Glissez sur le côté, ou touchez le nom en haut, pour passer de l’une à l’autre. Les visites précédentes montrent les notes et ce que vous avez saisi, pour comparer pendant que la ruche est ouverte. Glissez en retour pour reprendre là où vous en étiez.
        </p>
        <p>
          Le site web montre le même historique dans la liste des visites de la ruche.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Sans connexion</h2>
        <p>
          Les deux applications (iPhone et Android) enregistrent les visites sans réseau. La visite est d’abord enregistrée sur le téléphone et marquée <strong>En attente d’envoi</strong> dans la liste ; elle est envoyée dès que la connexion revient. Rien n’est perdu si vous sortez de la couverture en pleine visite. Si le serveur n’accepte pas une de ces visites, par exemple parce que le rucher n’est plus partagé avec vous, la liste des ruchers l’indique : vous pouvez la consulter, la renvoyer ou la supprimer. Les visites existantes peuvent aussi être modifiées et supprimées sans réseau. Si quelqu’un d’autre a modifié la même visite entre-temps, les champs différents sont réunis et les deux textes des notes sont conservés ; si vous avez changé le même champ, la liste des ruchers l’indique et vous décidez quelle valeur compte. Une visite encore en attente d’envoi peut aussi être ouverte, modifiée et supprimée.
        </p>
        <p>
          Les deux applications affichent aussi sans réseau ce qu’elles ont déjà : ruchers, ruches, visites, traitements prévus, historique des déplacements, champs personnalisés, accueil et ruches scannées. La copie sur le téléphone est mise à jour dès qu’il y a une connexion ; la ligne au-dessus de la liste des ruchers indique de quand elle date. Prévoir ou cocher un traitement, déplacer des ruches et modifier un rucher ou une ruche demandent toujours une connexion, tout comme les statistiques et l’année apicole. Si votre session expire, les applications restent ouvertes : vous continuez à consulter et à saisir, et la liste des ruchers propose de vous reconnecter. Vos saisies sont alors envoyées.
        </p>
        <p>
          Le site web a besoin d’une connexion.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Tous les champs de visite expliqués</h2>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, marginBottom: 12, color: 'var(--text-primary)' }}>Santé de la colonie</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Infestation varroa</div>
            <div className="help-stat-card-desc">
              Le niveau d'infestation de la colonie par Varroa destructor, choisi parmi Aucune, Faible, Moyenne ou Élevée. Évaluez-le à partir d'un lavage d'échantillon (sucre glace ou alcool sur ~100 abeilles) ou d'un lange. C'est l'indicateur de santé le plus important — une forte charge d'acariens réduit la durée de vie des ouvrières, affaiblit la colonie et transmet des virus.
            </div>
            <span className="help-stat-card-good">Bien : Aucune ou Faible (0–2 acariens pour 100)</span>{' '}
            <span className="help-stat-card-warn">Agir : Moyenne ou Élevée (3+ acariens pour 100)</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Humeur de la colonie</div>
            <div className="help-stat-card-desc">
              Comment les abeilles se sont comportées pendant la visite.
              <br /><strong>Calme</strong> — les abeilles étaient douces, se déplaçaient lentement, peu de piqûres.<br />
              <strong>Nerveuse</strong> — les abeilles étaient agitées, difficiles à travailler.<br />
              <strong>Agressive</strong> — les abeilles attaquaient activement, piqûres multiples.
            </div>
            <span className="help-stat-card-good">Objectif : surtout Calme</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Reine vue</div>
            <div className="help-stat-card-desc">
              Cochez ceci si vous avez visuellement confirmé la présence de la reine pendant la visite.
              Si vous voyez des œufs frais mais pas la reine elle-même, laissez décoché — les œufs ne sont qu'une preuve indirecte.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Couleur de la reine</div>
            <div className="help-stat-card-desc">
              Le codage couleur international SICAMM par année. Blanc (années se terminant par 1/6), Jaune (2/7),
              Rouge (3/8), Vert (4/9), Bleu (5/0). Vous aide à suivre l'âge de la reine.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Cellules d'essaimage vues</div>
            <div className="help-stat-card-desc">
              Cochez ceci si vous avez aperçu des cellules royales construites pour l'essaimage. C'est un avertissement précoce
              que la colonie peut essaimer dans les jours à venir.
            </div>
            <span className="help-stat-card-warn">Action requise si coché</span>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Population</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Cadres de couvain</div>
            <div className="help-stat-card-desc">
              Nombre de cadres contenant du couvain (œufs, larves ou cellules operculées). Cela mesure le potentiel de croissance de la colonie.
              Une colonie forte et saine en pleine saison remplit typiquement 7–9 cadres dans une Langstroth standard.
            </div>
            <div className="help-stat-card-desc">Dans les applications, vous touchez directement le chiffre — de 0 à 10 sous forme de grands boutons, adaptés aux mains gantées. Un second appui sur le chiffre choisi l'efface.</div>
            <span className="help-stat-card-good">Bon (printemps/été) : 6–9 cadres</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Cadres de miel</div>
            <div className="help-stat-card-desc">
              Nombre de cadres contenant du miel stocké. Important pour surveiller les réserves hivernales.
              Une colonie a besoin d'environ 15–20 kg de miel pour survivre à un hiver froid.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Force de la population</div>
            <div className="help-stat-card-desc">
              Votre impression générale de la force de la colonie : Faible, Moyenne ou Forte. Utile quand vous voulez suivre la population relative sans compter les cadres un par un.
            </div>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Poids &amp; traitement</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Poids (kg)</div>
            <div className="help-stat-card-desc">
              Poids total de la ruche depuis une balance. Suivre le poids au fil du temps montre les flux de nectar et
              la consommation des réserves hivernales sans ouvrir la ruche.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Traitement appliqué</div>
            <div className="help-stat-card-desc">
              Champ texte libre pour noter tout traitement varroa, antibiotique ou autre médicament utilisé.
              Tenir des registres de traitement est une obligation légale dans de nombreux pays.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Alimentation effectuée</div>
            <div className="help-stat-card-desc">
              Case à cocher pour enregistrer que vous avez nourri la colonie. Utilisez le champ Notes pour préciser le type et la quantité.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Type d'alimentation</div>
            <div className="help-stat-card-desc">
              Ce que vous avez donné : sirop de sucre, candi, substitut de pollen, etc.
            </div>
          </div>
        </div>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Conseils</h2>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Évaluez l'infestation varroa toujours de la même manière (même méthode d'échantillonnage, mêmes seuils) pour que le graphique de tendances soit comparable entre les visites.</p>
        </div>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Même une visite partielle (juste l'humeur et les cadres de couvain) est précieuse. Des enregistrements partiels cohérents valent mieux que des enregistrements parfaits qui n'arrivent qu'une fois par an.</p>
        </div>
      </section>
    </>
  );
}
