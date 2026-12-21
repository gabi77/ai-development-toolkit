# Confidentialité IA et contrôle des données — phase 1

[English](privacy-security.md)

Cette protection relève de la défense en profondeur. Ce n'est **ni un sandbox
d'exécution, ni une garantie de non-rétention, ni une certification DLP**.
Le runtime protège uniquement ses propres appels automatisés aux fournisseurs et la sortie de son hook SessionStart facultatif. Les sessions
Claude Code/Codex ouvertes directement, les MCP, hooks natifs, recherches, extensions de
navigateur et autres clients **ne sont pas interceptés**. Le hook SessionStart du toolkit n'injecte aucune note sans politique Claude autorisée et contrôle réussi. Utiliser le toolkit sur une
machine de confiance : un agent pouvant modifier son runtime ou sa politique peut
contourner le contrôle. Ne pas monter le projet original, le dossier personnel ou les
identifiants dans l'environnement de l'agent.

## Classification : refus par défaut

Depuis le projet installé (ou remplacer le préfixe par `python3 runtime/cli.py` dans le
dépôt source) :

```bash
python3 .ai-toolkit/runtime/cli.py privacy-policy
```

| Classification | Fournisseurs externes |
|---|---|
| Non classé / invalide | bloqués |
| public | liste explicitement autorisée uniquement |
| internal | liste explicitement autorisée après accord de l'organisation |
| confidential | bloqués |
| critical | bloqués |

Prévisualiser, vérifier puis appliquer une politique propre au projet :

```bash
python3 .ai-toolkit/runtime/cli.py privacy-policy --classification internal --allow-provider claude
python3 .ai-toolkit/runtime/cli.py privacy-policy --classification internal --allow-provider claude --apply
```

La politique est stockée dans `.ai-toolkit/state/privacy-policy.json`, ignoré par Git
dans le projet installé. Appliquer une nouvelle politique **remplace** la liste
précédente ; sans fournisseur, tous sont bloqués. L'aperçu ne modifie aucun fichier et
ne lance aucun appel externe. L'autorisation ne vaut pas accord pour partager n'importe
quelle donnée. Vérifier toujours le contenu et le destinataire avant exécution,
ainsi que les conditions de rétention, d'entraînement et de localisation des données.
Avant 6.7.0, Codex était bloqué par son adaptateur natif. La version 6.7.0 utilise l'API OpenAI contrôlée, pas le CLI Codex.

## Vérification des données avant envoi

```bash
python3 .ai-toolkit/runtime/cli.py privacy-check brief.md --provider claude
```

Le contrôle analyse un fichier texte UTF-8 désigné explicitement. L'adaptateur vérifie
ensuite le prompt réellement assemblé, y compris les diffs Git, contrats de rôle
et réponses précédentes. Les heuristiques réutilisent l'audit mémoire et détectent
notamment des identifiants, préfixes de tokens, JWT, adresses e-mail et références à
des accès distants. Tous les constats bloquent l'envoi ; aucune valeur détectée ni
extrait ne figure dans le rapport. Des faux positifs et faux négatifs restent possibles.
Retirer les références inutiles ou traiter localement ; ne pas contourner les règles.
Ce contrôle ne confirme pas la disponibilité, l'isolation ou la rétention du fournisseur.

La revue croisée exige désormais la confirmation de l'empreinte du diff :

```bash
python3 .ai-toolkit/runtime/cli.py review --base main --head HEAD
git diff --no-ext-diff --no-textconv main HEAD --
python3 .ai-toolkit/runtime/cli.py review --base main --head HEAD --execute --confirm-sha SHA_VERIFIE
```

Un SHA absent ou différent, une politique manquante ou invalide, un fournisseur non
autorisé ou un contenu détecté bloquent l'appel. Les chemins sensibles sont refusés,
y compris les fichiers supprimés ou renommés. Le rapport ne reproduit pas le patch.

## Copie de travail détachée et privée

Sélectionner explicitement chaque fichier, sans copier tout le dépôt :

```bash
python3 .ai-toolkit/runtime/cli.py privacy-snapshot --include src/Example.php --include tests/ExampleTest.php
```

Examiner chaque fichier et l'empreinte SHA-256 retournée par l'aperçu hors ligne.
Choisir un dossier privé hors du projet, dont tu es propriétaire (mode 0700) :

```bash
mkdir -m 700 "$HOME/ai-private-exports"
python3 .ai-toolkit/runtime/cli.py privacy-snapshot --include src/Example.php --include tests/ExampleTest.php --destination-parent "$HOME/ai-private-exports" --confirm-sha SHA_VERIFIE
```

La copie est créée dans un nouveau dossier privé aléatoire (fichiers 0600). Elle ne
contient pas l'historique Git, les dossiers cachés, les configurations des agents,
dépendances, mémoire, identifiants connus, exports SQL ni journaux. Les liens
symboliques, liens physiques, FIFO et données binaires sont refusés. Un seul fichier
bloqué empêche l'export complet. Toute modification après l'aperçu impose une nouvelle
validation. Limites : 200 fichiers, 512 Kio par fichier, 8 Mio au total. Les lectures
sécurisées par descripteurs requièrent POSIX (Linux/macOS) ; échec fermé sinon.
Aucun envoi, exécution, retour de modifications ou nettoyage automatique n'est réalisé.
Gérer localement la durée de conservation des copies.

Pour obtenir un vrai cloisonnement, utiliser une VM dédiée ou un conteneur rootless
durci, avec uniquement l'export vérifié, sans socket Docker de l'hôte ni identifiants
cloud. Couper le réseau pour les travaux locaux ; ne pas utiliser de modèle distant
pour les données confidentielles/critiques. Pour le cloud, limiter les destinations
hors du processus agent et contrôler le corps des requêtes dans une passerelle API
de confiance, si le client le permet. Une liste d'hôtes autorisés ne filtre pas le
contenu des prompts sous TLS. Ce cloisonnement, le routage local, la passerelle et les
tests réseau adversariaux relèvent des phases suivantes, pas de cette première brique.

## Exécution isolée hors ligne (6.5.0)

`privacy-sandbox --include src/Example.php --image sha256:IMAGE_ID --command /bin/cat /workspace/src/Example.php` prévisualise la sélection détachée. Ajouter `--confirm-sha EMPREINTE` **avant** `--command` pour exécuter. L'image locale doit être approuvée et installée séparément ; aucun téléchargement ni installation automatique. Linux uniquement, opérateur non root, socket Docker rootless privé et limites cgroup v2. Le conteneur est inspecté avant démarrage : racine et copie en lecture seule, réseau désactivé, capacités retirées, limites de ressources et montages exacts. L'UID 0 du conteneur rootless correspond à l'opérateur non privilégié ; ne jamais utiliser Docker rootful. Seul /tmp est temporairement accessible en écriture. Sortie bornée et non fiable ; aucun patch réappliqué automatiquement. Les clients cloud ne fonctionnent pas dans ce runner hors ligne. Une VM renforce le cloisonnement. Validation réelle Docker nécessaire sur le poste cible.

## Transport sortant (6.6.0)

`privacy-network` affiche hors ligne la politique de destinations fixes. Le sandbox conserve son réseau désactivé. Le transport côté hôte refuse les URL arbitraires, les adresses DNS non publiques, redirections, proxys d'environnement et répétitions de POST ; il connecte une IP validée en vérifiant TLS pour le nom du fournisseur. Seuls Anthropic Messages et OpenAI Responses sont prévus. La politique de confidentialité filtre le corps. Limites de taille et délais socket ; la résolution DNS système n'est pas soumise à un délai global strict. Ce transport n'est pas un pare-feu machine et n'écoute aucun port. La phase suivante fournit la passerelle API explicite et restreinte ; le trafic des clients natifs n'est pas intercepté.

## Passerelle API textuelle (6.7.0)

Définir un identifiant de modèle vérifié avec `privacy-api-config --provider claude --model ID_CLAUDE --apply` ou `--provider codex --model ID_OPENAI --apply` (ici codex désigne l'API OpenAI Responses, non le CLI Codex). Fournir la clé API correspondante dans l'environnement de l'opérateur, jamais dans le projet ou le conteneur. `privacy-api brief.md --provider claude` prévisualise la requête ; ajouter `--confirm-sha EMPREINTE` après validation. Les adaptateurs automatisés empruntent exclusivement cette passerelle : aucun fallback CLI natif, authentification via dossier personnel, outil, MCP, pièce jointe, URL arbitraire ou streaming. Modèle et politique doivent être explicitement autorisés ; absence de configuration ou clé bloque l'appel. OpenAI envoie store=false, ce qui ne garantit pas contractuellement le Zero Data Retention. Facturation et rétention API distinctes des abonnements. Les réponses restent non fiables et ne sont jamais exécutées.

## Modèles locaux (6.8.0)

`privacy-local brief.md --image sha256:IMAGE_ID --model /chemin/model.gguf --model-sha SHA_MODELE` prévisualise une inférence locale hors ligne. Ajouter `--confirm-sha SHA_REQUETE` après revue du modèle, du prompt et des ressources. L'opérateur fournit une image déjà installée et approuvée avec llama.cpp et son exécutable `llama-cli` (par défaut /app/llama-cli, modifier avec --executable), ainsi qu'un modèle GGUF lui appartenant. Aucun téléchargement automatique. SHA-256 complet du modèle vérifié avant exécution. Adapter limites CPU/RAM au modèle. Seuls le prompt sélectionné et le fichier modèle sont montés en lecture seule. Pas de réseau ni d'identifiants hôtes, aucun fallback cloud. Les contenus confidentiels peuvent être analysés localement sur choix explicite ; les chemins protégés restent refusés. L'image, le modèle et le runtime doivent être approuvés ; valider une inférence réelle sur le poste cible. La sortie reste locale et non fiable.

## Surveillance et tests adversariaux (6.9.0)

`privacy-audit` synthétise les 500 derniers événements contenant exclusivement action, fournisseur, classification, décision et heure. Aucun prompt, réponse, valeur détectée, nom de fichier, URL ou clé API n'est conservé. L'aperçu reste en lecture seule ; l'audit doit réussir avant un appel fournisseur ou une exécution isolée. L'absence de preuve de fin après un envoi ne signifie pas absence de transmission. Ce journal local n'est ni inviolable ni une surveillance exhaustive du poste.

Sur un hôte Linux **Docker rootless** maîtrisé par l'opérateur, avec une image Python approuvée déjà présente, activer explicitement le test réel :

```bash
TOOLKIT_REAL_PRIVACY_DOCKER=1 TOOLKIT_PRIVACY_IMAGE=sha256:IMAGE_ID python3 -m unittest discover -s tests -p test_privacy_docker_integration.py -v
```

Le test synthétique contrôle la sélection des fichiers, le refus d'écriture, l'absence du socket hôte, le réseau limité à loopback et le refus d'une connexion sur un réseau de test. Il ne prouve pas l'absence de faille d'évasion de conteneur. Cloisonner séparément les sessions natives via l'OS ou une VM dédiée : aucun relais générique des CLI cloud interactifs n'est fourni. Aucun appel réel aux modèles cloud ou locaux dans la CI standard.
