<script setup lang="ts">
import { computed, ref, watch } from "vue"
import { useRoute } from "vue-router"
import { RULES_STORAGE_PREFIX } from "@/utils/gameRules"

const route = useRoute()
const email = "esteb.garnil@gmail.com"
const emailLink = `mailto:${email}`
const version = "23 décembre 2026"
const progressPrefix = "social-questions:progress:v1:"
const confirmation = ref(false)
const feedback = ref("")

const title = computed(() => {
  switch (route.name) {
    case "legal-notice": return "Mentions légales"
    case "terms": return "Conditions générales d’utilisation"
    case "privacy": return "Politique de confidentialité"
    case "contact": return "Contact"
    default: return "Informations légales"
  }
})

watch(() => route.name, () => {
  confirmation.value = false
  feedback.value = ""
})

function resetProgress() {
  try {
    const keys = Object.keys(window.localStorage)
      .filter((key) => key.startsWith(progressPrefix) || key.startsWith(RULES_STORAGE_PREFIX))
    keys.forEach((key) => window.localStorage.removeItem(key))
    feedback.value = "La progression de tes parties et les introductions déjà consultées ont été effacées sur ce navigateur."
  } catch {
    feedback.value = "Impossible d’accéder au stockage local. Tu peux effacer les données du site depuis les paramètres de ton navigateur."
  } finally {
    confirmation.value = false
  }
}
</script>

<template>
  <div class="container df-legal-page">
    <RouterLink class="df-legal-back" :to="{ name: 'home' }">← Retour aux jeux</RouterLink>
    <h1>{{ title }}</h1>

    <article v-if="route.name === 'legal-notice'" class="df-legal-paper">
      <p class="df-legal-date">Version du {{ version }}</p>
      <section>
        <h2>Éditeur du site</h2>
        <p>Dancefloor (dancefloor.cc) est un projet personnel, non professionnel, édité par Esteban Garnil, également responsable de la publication.</p>
        <p>Contact : <a :href="emailLink">{{ email }}</a>.</p>
      </section>
      <section>
        <h2>Hébergement</h2>
        <p>SAS PulseHeberg<br />
          9 boulevard de Strasbourg, 83000 Toulon, France<br />
          RCS Toulon 824 070 619<br />
          Téléphone : <a href="tel:+33422141360">+33 4 22 14 13 60</a><br />
          Site : <a href="https://pulseheberg.com/company/legal-notice" target="_blank" rel="noopener noreferrer">pulseheberg.com</a>.
        </p>
        <p>Le nom de domaine est enregistré auprès de Namecheap.</p>
      </section>
      <section>
        <h2>Propriété intellectuelle</h2>
        <p>Les éléments originaux de Dancefloor sont soumis aux droits de leurs auteurs. Les ressources et composants tiers restent soumis à leurs propres licences. Les utilisateurs conservent les droits qu’ils détiennent sur leurs contributions.</p>
      </section>
      <section>
        <h2>Contact, signalement et droit de réponse</h2>
        <p>Les demandes de correction, de retrait de contenu ou de droit de réponse peuvent être adressées à <a :href="emailLink">{{ email }}</a>, ou au fournisseur d’hébergement lorsque la loi le prévoit.</p>
        <p>Consulte aussi les <RouterLink :to="{ name: 'terms' }">CGU</RouterLink> et la
          <RouterLink :to="{ name: 'privacy' }">politique de confidentialité</RouterLink>.</p>
      </section>
    </article>

    <article v-else-if="route.name === 'terms'" class="df-legal-paper">
      <p class="df-legal-date">Version du {{ version }}</p>
      <section>
        <h2>1. Objet et accès</h2>
        <p>Dancefloor est un service gratuit et non professionnel de jeux de questions destiné exclusivement aux personnes âgées de 18 ans ou plus. Certaines listes abordent des sujets intimes ou réservés aux adultes.</p>
        <p>Les listes publiques peuvent être jouées sans compte. Un compte permet notamment de créer et modifier des listes, de collaborer et de suivre des listes ou des profils. Il est interdit de tenter de contourner les permissions de consultation ou de modification d’une liste.</p>
      </section>
      <section>
        <h2>2. Compte utilisateur</h2>
        <p>L’utilisateur s’engage à utiliser une adresse électronique valide et à protéger ses identifiants. Il peut utiliser un pseudonyme ; le nom affiché est visible publiquement. L’accès à un compte peut être suspendu en cas d’utilisation abusive ou de risque pour la sécurité.</p>
        <p>Le compte peut être supprimé depuis Mon espace, après confirmation du mot de passe. Une demande complémentaire d’effacement peut être adressée à l’éditeur selon les modalités de la <RouterLink :to="{ name: 'privacy' }">politique de confidentialité</RouterLink>.</p>
      </section>
      <section>
        <h2>3. Participation libre</h2>
        <p>Les questions sont proposées à des fins de divertissement. Chacun peut passer une question, interrompre une partie et refuser de partager des informations personnelles. Il convient de respecter le consentement, les limites et la vie privée des autres joueurs. Dancefloor ne demande pas de consommer de l’alcool ni de réaliser des actes dangereux.</p>
      </section>
      <section>
        <h2>4. Contributions et visibilité</h2>
        <p>L’utilisateur reste titulaire des droits qu’il détient sur ses contenus. Il accorde à l’éditeur une autorisation gratuite, non exclusive, limitée au fonctionnement de Dancefloor, pour stocker, reproduire techniquement et afficher ses contributions selon la visibilité choisie, tant qu’elles sont mises à disposition sur le service. Les collaborateurs autorisés peuvent intervenir sur la liste selon les droits accordés.</p>
        <p>Une liste publique est accessible à tous, y compris sans compte, et peut être copiée par des tiers. Une liste privée est réservée aux personnes autorisées, sous réserve des interventions nécessaires à l’administration, à la sécurité et au respect de la loi.</p>
      </section>
      <section>
        <h2>5. Règles de publication</h2>
        <p>Il est interdit de publier des contenus illicites, menaçants, discriminatoires, diffamatoires, portant atteinte aux droits d’autrui, destinés à harceler ou à usurper une identité, ou invitant à des actes non consentis. Ne publie pas de données personnelles ou sensibles permettant d’identifier autrui sans fondement légitime. Les contenus impliquant l’exploitation sexuelle de mineurs sont interdits.</p>
        <p>Il est également interdit de perturber le service, d’accéder sans autorisation aux comptes ou données d’autrui, ou de contourner ses mécanismes de sécurité.</p>
      </section>
      <section>
        <h2>6. Signalement et modération</h2>
        <p>Tout utilisateur, avec ou sans compte, peut signaler un contenu à <a :href="emailLink">{{ email }}</a>. Indique si possible le lien de la liste, la question concernée et le motif du signalement. N’envoie pas de copies de contenus manifestement illégaux.</p>
        <p>L’éditeur examine les signalements et peut, lorsque cela est justifié, rendre un contenu inaccessible, le retirer ou suspendre un compte. Une décision affectant un utilisateur peut lui être expliquée et il peut la contester auprès de l’éditeur via la même adresse, sous réserve des restrictions légales.</p>
      </section>
      <section>
        <h2>7. Disponibilité et responsabilité</h2>
        <p>Le service peut être interrompu ou modifié pour des raisons de maintenance, de sécurité ou de fonctionnement. Les questions et leurs réponses peuvent comporter des erreurs. L’éditeur ne garantit pas une disponibilité continue ni une exactitude absolue. Rien dans ces conditions ne limite les responsabilités ou droits auxquels la loi interdit de déroger.</p>
      </section>
      <section>
        <h2>8. Évolution et droit applicable</h2>
        <p>Les présentes conditions peuvent être actualisées pour refléter les évolutions du service et de la réglementation. La version en vigueur est accessible sur cette page. Les modifications importantes seront portées à la connaissance des utilisateurs concernés de manière appropriée. Les conditions sont soumises au droit français, sans préjudice des règles impératives applicables.</p>
        <p>Pour les données personnelles, consulte la <RouterLink :to="{ name: 'privacy' }">politique de confidentialité</RouterLink>. Pour contacter l’éditeur, utilise la <RouterLink :to="{ name: 'contact' }">page Contact</RouterLink>.</p>
      </section>
    </article>

    <article v-else-if="route.name === 'privacy'" class="df-legal-paper">
      <p class="df-legal-date">Version du {{ version }}</p>
      <section>
        <h2>1. Responsable du traitement</h2>
        <p>Esteban Garnil, éditeur de Dancefloor, est responsable du traitement des données personnelles du service. Tu peux lui écrire à <a :href="emailLink">{{ email }}</a>.</p>
      </section>
      <section>
        <h2>2. Données et finalités</h2>
        <p>Le jeu sans compte ne nécessite ni adresse e-mail ni pseudonyme. Le serveur reçoit néanmoins des informations techniques nécessaires à la communication et à sa sécurité, telles que l’adresse IP, les requêtes et leur date.</p>
        <p>Les comptes enregistrent l’adresse e-mail, le nom affiché, un mot de passe haché, les informations de compte et les contributions, relations et données de progression éventuellement associées au compte. Pour créer un compte, les identifiants demandés sont nécessaires ; certaines autres données dépendent des fonctionnalités utilisées.</p>
        <p>Les réponses données oralement pendant une partie ne sont pas collectées par Dancefloor. Les questions parcourues peuvent être mémorisées sur le navigateur. Les utilisateurs ne doivent pas publier d’informations sensibles concernant une personne identifiable.</p>
        <p>La fourniture du service et l’exécution des fonctionnalités demandées reposent sur l’article 6, paragraphe 1, point b du RGPD lorsque applicable ; la sécurité, la prévention des abus et la modération reposent sur l’intérêt légitime de protéger le service et ses utilisateurs (point f). Les traitements nécessaires à une obligation légale relèvent du point c.</p>
      </section>
      <section>
        <h2>3. Destinataires et visibilité</h2>
        <p>Les données sont accessibles à l’éditeur et aux prestataires techniques dans la mesure nécessaire à leurs missions. Elles peuvent être communiquées aux autorités compétentes lorsqu’une obligation légale le prévoit.</p>
        <p>Les noms affichés, statistiques publiques de profil et listes rendues publiques peuvent être vus sans compte. Les collaborateurs autorisés ont accès aux listes partagées. L’adresse e-mail du compte et le mot de passe haché ne sont pas affichés sur le profil public.</p>
        <p>Dancefloor est gratuit, ne vend pas les données personnelles et ne les utilise pas pour de la publicité ciblée.</p>
      </section>
      <section>
        <h2>4. Hébergement et transferts</h2>
        <p>Le serveur de Dancefloor est hébergé en France par SAS PulseHeberg. Ses conditions VPS prévoient que les sauvegardes réalisées par le fournisseur, le cas échéant, sont stockées en Allemagne. Consulte l’<a href="https://pulseheberg.com/contracts/dpa-vps" target="_blank" rel="noopener noreferrer">accord de traitement des données du fournisseur</a>.</p>
        <p>Les demandes envoyées par e-mail transitent par le service Gmail de Google, dont le traitement peut intervenir dans différents pays, y compris hors de l’Espace économique européen. Google décrit les mécanismes de transfert qu’il utilise sur sa <a href="https://policies.google.com/privacy/frameworks?hl=fr" target="_blank" rel="noopener noreferrer">page consacrée aux transferts internationaux</a>. Pour obtenir davantage d’informations sur les garanties pertinentes, contacte l’éditeur.</p>
      </section>
      <section>
        <h2>5. Conservation des données</h2>
        <ul>
          <li>Les données du compte sont conservées pour fournir le service. Lors de la suppression du compte, le compte et ses relations sont supprimés de la base active, ainsi que ses listes privées et les listes déjà retirées. Les listes publiques actives et les questions conservées restent disponibles sans attribution au compte supprimé. Un contenu restant peut toutefois comporter des informations identifiantes ; tu peux demander son retrait. Les copies de sauvegarde et journaux sont soumis à leurs propres durées de conservation.</li>
          <li>Les jetons d’accès sont valides 15 minutes ; les jetons de renouvellement sont valides 7 jours et peuvent être renouvelés lors de l’utilisation du service. Ces durées de validité ne sont pas des durées de purge des données en base.</li>
          <li>Les journaux techniques sont conservés selon les besoins de sécurité et d’exploitation et la rotation configurée sur le serveur. Les données nécessaires à un incident, à une obligation légale ou à une contestation peuvent faire l’objet d’une conservation adaptée.</li>
          <li>Les échanges de contact sont conservés le temps nécessaire au traitement de la demande puis, si nécessaire, à la gestion d’un différend ou au respect des obligations applicables.</li>
          <li>Les données enregistrées dans le navigateur peuvent persister jusqu’à leur effacement, notamment lors de la déconnexion pour les jetons ou lors de la réinitialisation de la progression.</li>
        </ul>
      </section>
      <section>
        <h2>6. Cookies et stockage local</h2>
        <p>Les jetons d’authentification nécessaires à la connexion sont enregistrés dans le stockage local du navigateur (localStorage). L’administration Django peut utiliser des cookies de session et de protection contre les requêtes frauduleuses.</p>
        <p>Le jeu mémorise localement les identifiants des cartes déjà affichées pour éviter de les reproposer lors des parties suivantes, ainsi qu’un indicateur par liste lorsque tu as validé son introduction. Ce stockage n’enregistre pas tes réponses. Tu peux supprimer ces informations à tout moment. Cela ne supprime pas ton compte ni les données conservées sur le serveur.</p>
        <div class="df-storage-actions">
          <button v-if="!confirmation" type="button" class="button button-ghost" @click="confirmation = true">Effacer ma progression locale</button>
          <template v-else>
            <p>Effacer la progression de toutes tes listes sur ce navigateur ?</p>
            <div class="df-storage-confirm">
              <button type="button" class="button button-ghost" @click="confirmation = false">Annuler</button>
              <button type="button" class="button button-primary" @click="resetProgress">Effacer</button>
            </div>
          </template>
          <p v-if="feedback" role="status">{{ feedback }}</p>
        </div>
        <p>Les paramètres du navigateur permettent aussi de supprimer les données du site. Certaines fonctionnalités, notamment la connexion et la reprise de progression, peuvent alors être affectées.</p>
      </section>
      <section>
        <h2>7. Tes droits</h2>
        <p>Selon les conditions prévues par le RGPD, tu peux demander l’accès à tes données, leur rectification, leur effacement, leur limitation ou leur portabilité et t’opposer aux traitements fondés sur l’intérêt légitime. Si un traitement repose sur le consentement, tu peux le retirer à tout moment. Le service ne prévoit pas de décision automatisée produisant des effets juridiques ou similaires.</p>
        <p>Dans Mon espace, tu peux télécharger un export JSON de tes données de compte et demander la suppression de celui-ci. Pour les données non incluses dans cet export (notamment les fichiers images et données techniques), ou pour exercer d’autres droits, écris à <a :href="emailLink">{{ email }}</a> en précisant ta demande. Si nécessaire, des éléments proportionnés pourront être demandés pour vérifier ton identité. Une réponse est apportée dans un délai d’un mois, prolongeable dans les conditions prévues par le RGPD.</p>
        <p>Tu peux adresser une réclamation à la <a href="https://www.cnil.fr/fr/plaintes" target="_blank" rel="noopener noreferrer">CNIL</a>.</p>
      </section>
      <section>
        <h2>8. Sécurité</h2>
        <p>Les échanges utilisent HTTPS ; les mots de passe sont hachés et des contrôles d’accès protègent les fonctionnalités réservées. Aucune mesure ne peut garantir une sécurité absolue. En cas de problème, contacte l’éditeur.</p>
      </section>
    </article>

    <article v-else-if="route.name === 'contact'" class="df-legal-paper">
      <section>
        <h2>Contacter Dancefloor</h2>
        <p>Une question, un problème technique, une demande relative à tes données personnelles ou un signalement de contenu ? Écris à :</p>
        <p><a :href="emailLink">{{ email }}</a></p>
        <a class="button button-primary df-contact-button" :href="emailLink">Envoyer un e-mail</a>
      </section>
      <section>
        <h2>Signaler une liste ou une question</h2>
        <p>Précise le lien de la liste, le contenu concerné et le motif de ton signalement. N’envoie pas de mots de passe, de données personnelles inutiles ou de copies de contenus manifestement illégaux.</p>
        <p><RouterLink :to="{ name: 'privacy' }">Consulter tes droits sur tes données</RouterLink></p>
      </section>
    </article>
  </div>
</template>

<style scoped>
.df-legal-page {
  max-width: 850px;
  padding-top: var(--space-8);
  padding-bottom: var(--space-6);
}
.df-legal-back {
  display: inline-flex;
  align-items: center;
  min-height: var(--touch-target-small);
  color: var(--color-ink);
  font-weight: 800;
  margin-bottom: var(--space-3);
}
.df-legal-page h1 {
  font-size: var(--text-page);
  line-height: 1.12;
  overflow-wrap: anywhere;
  margin-bottom: var(--space-6);
}
.df-legal-paper {
  border: var(--border-static);
  border-radius: var(--radius-md);
  box-shadow: none;
  background: var(--color-surface);
  padding: clamp(16px, 4vw, 32px);
  display: grid;
  gap: var(--space-6);
  color: var(--color-ink);
  line-height: 1.65;
  overflow-wrap: anywhere;
}
.df-legal-paper section + section {
  border-top: 1px solid var(--color-divider);
  padding-top: var(--space-6);
}
.df-legal-paper h2 {
  font-size: var(--text-section);
  margin: 0 0 var(--space-3);
  line-height: 1.25;
}
.df-legal-paper p {
  margin: 0 0 var(--space-3);
}
.df-legal-paper p:last-child {
  margin-bottom: 0;
}
.df-legal-paper ul {
  padding-left: 1.25rem;
  margin: 0;
}
.df-legal-paper li + li {
  margin-top: var(--space-2);
}
.df-legal-paper a:not(.button) {
  color: var(--color-blue-dark);
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.df-legal-date {
  color: var(--color-muted);
  font-size: .88rem;
}
.df-storage-actions {
  padding: var(--space-4);
  border: var(--border-static);
  border-radius: var(--radius-md);
  background: var(--color-surface-soft);
  margin-bottom: var(--space-3);
}
.df-storage-confirm {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
.df-storage-actions button,
.df-contact-button {
  white-space: normal;
  max-width: 100%;
}
.df-storage-actions [role="status"] {
  margin-top: var(--space-3);
}
@media (max-width: 600px) {
  .df-legal-page {
    padding-top: var(--space-6);
  }
  .df-storage-confirm button {
    flex: 1 1 100%;
  }
}
</style>

