# Mini TiagDash – procédure de connexion WiFi

[← Retour au README](../README.md)

Version PDF à imprimer : [Mini_TiagDash_procedure_connexion_WiFi.pdf](Mini_TiagDash_procedure_connexion_WiFi.pdf)

## Avant de commencer

Le dash crée son propre réseau WiFi : pas besoin de box ni d'internet. Il faut juste le dash allumé (contact mis) et un téléphone ou un PC avec le WiFi.

| Info | Valeur par défaut |
| --- | --- |
| Réseau WiFi | `Mini-TiagDash` |
| Mot de passe | `tiagdash` (à changer, voir plus bas) |
| Adresse de la page de réglages | http://192.168.4.1 |
| Coupure automatique | 10 min sans téléphone connecté |

Le mot de passe réellement en place s'affiche toujours sur l'écran du dash quand le WiFi est actif.

## Se connecter, étape par étape

1. **Allume le WiFi du dash** : 5 clics rapides sur le bouton (ou sur le cercle gravé de la façade 1DIN).
2. **Lis l'écran « CONFIG WIFI »** : il affiche le réseau, le mot de passe, l'adresse, le nombre de téléphones connectés (« Tel ») et les minutes restantes (« Fin »).
    - Un clic fait défiler les pages du dash ; l'écran WiFi revient après la dernière page.
3. **Connecte le téléphone** : Réglages → WiFi → `Mini-TiagDash`, puis tape le mot de passe affiché.
    - Si le téléphone dit « pas d'accès internet » ou propose de se déconnecter, choisis **rester connecté**.
4. **Ouvre le navigateur** (Chrome, Safari, Firefox…) et tape **http://192.168.4.1** dans la barre d'adresse.
    - Aucune page ne s'ouvre toute seule à la connexion : c'est voulu.
    - Tape bien `http://` et pas `https://`.
5. **La page de réglages s'affiche** : Calculateur, Pages, Alarmes, Bandeau LED, Réglages, Signaux CAN. Le compteur « Tel » de l'écran passe à 1.

## Enregistrer et se déconnecter

Utilise **« Enregistrer et couper le WiFi »** en bas de la page : les réglages sont appliqués, sauvegardés, et le WiFi se coupe une seconde plus tard. Le message « WiFi coupé » s'affiche, tu peux fermer la page.

| Façon de couper | Réglages enregistrés ? |
| --- | --- |
| Bouton « Enregistrer et couper le WiFi » | Oui |
| Bouton « Enregistrer », puis 5 clics sur le dash | Oui |
| 5 clics sur le dash sans enregistrer | Non, les modifications sont perdues |
| Coupure automatique (10 min sans téléphone) | Seulement ce qui a déjà été enregistré |

## Changer le mot de passe WiFi

Change le mot de passe d'usine dès la première connexion : tout le monde peut le lire dans le guide.

1. Connecte-toi comme ci-dessus.
2. Section **Réglages** → champ **« Mot de passe WiFi »** : 8 à 23 caractères, sans accents.
3. Au même endroit, **« Coupure WiFi auto (min) »** règle le délai de coupure, de 1 à 60 minutes.
4. Clique **« Enregistrer et couper le WiFi »**.
5. À la prochaine connexion, utilise le nouveau mot de passe : il s'affiche sur l'écran « CONFIG WIFI ».

Le choix d'un calculateur (section Calculateur) ne touche ni au mot de passe ni à la luminosité.

## Dépannage

| Problème | Solution |
| --- | --- |
| L'écran « CONFIG WIFI » n'apparaît pas | Refais les 5 clics plus vite et d'un seul enchaînement. Si le WiFi était déjà actif, 5 clics l'ont coupé : recommence. |
| Le réseau `Mini-TiagDash` n'est pas dans la liste | Rapproche le téléphone du dash : la puissance WiFi est volontairement basse. Rafraîchis la liste. |
| « Mot de passe incorrect » | Recopie celui affiché sur l'écran du dash, majuscules comprises. |
| Le téléphone se déconnecte tout seul | Il cherche internet : désactive les données mobiles le temps du réglage, ou choisis « rester connecté ». |
| La page ne charge pas | Vérifie que tu es bien sur `Mini-TiagDash`, et tape `http://192.168.4.1` (pas `https`). |
| Le WiFi s'est coupé pendant les réglages | Délai de coupure atteint : refais 5 clics et reconnecte-toi. Ce qui n'était pas enregistré est perdu. |
| Le mot de passe a été oublié | Refais 5 clics : il est affiché sur l'écran du dash. |
