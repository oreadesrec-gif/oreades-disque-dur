# Catalogue de disques durs

Un petit logiciel pour savoir ce qu'il y a sur chacun de vos disques durs, même
lorsqu'ils sont débranchés. Fonctionne sous Windows et sous Mac.

- Chaque disque branché est détecté ; un clic l'ajoute au catalogue.
- Pour chaque dossier : nom, dernière modification, taille, nombre de fichiers.
- Recherche par nom sur tous les disques : le résultat indique sur quel disque
  et dans quel dossier se trouve l'élément.
- Quand un disque est rebranché, il est reconnu (même si sa lettre de lecteur a
  changé) et le bouton « Mettre à jour » actualise son contenu.

- Le bouton « Étiquette QR » imprime une étiquette à coller sur le disque : la
  scanner avec un téléphone affiche le nom du disque et ses dossiers principaux
  avec leur taille, sans connexion et sans ordinateur.

## Lancer le logiciel

Le plus simple : sur GitHub, ouvrez l'onglet **Actions** du dépôt, cliquez sur
l'exécution la plus récente et téléchargez en bas de page le fichier
correspondant à votre ordinateur. Décompressez-le et double-cliquez sur
`CatalogueDisques`. Aucune installation n'est nécessaire. Le logiciel n'étant
pas signé, Windows et macOS affichent un avertissement à la première ouverture
(Windows : « Informations complémentaires » puis « Exécuter quand même » ;
Mac : clic droit sur l'application puis « Ouvrir »).

Autre possibilité, depuis le code source :

Avec Python 3.8 ou plus récent (<https://www.python.org/downloads/>), sans rien
d'autre à installer :

- **Windows** : double-cliquez sur `Lancer (Windows).bat`
- **Mac** : double-cliquez sur `Lancer (Mac).command`

L'interface s'ouvre dans le navigateur. Rien n'est envoyé sur Internet : le
logiciel ne répond qu'à votre propre ordinateur. Le bouton « Quitter le
logiciel » l'arrête.

## Bon à savoir

- **Reconnaissance des disques** : à la première analyse, un petit fichier caché
  `.catalogue-disque-id` est déposé à la racine du disque. C'est ce qui permet
  de le reconnaître. Si le disque est en lecture seule (par exemple un disque
  NTFS branché sur un Mac), le logiciel se rabat sur le numéro de série du
  volume.
- **Date d'un dossier** : c'est la date du fichier le plus récent qu'il
  contient, sous-dossiers compris.
- **Où est le catalogue** : sur l'ordinateur, pas sur les disques —
  `%APPDATA%\CatalogueDisques` sous Windows,
  `~/Library/Application Support/CatalogueDisques` sous Mac. Chaque ordinateur a
  donc son propre catalogue.
- Les corbeilles et dossiers système des disques sont ignorés.
